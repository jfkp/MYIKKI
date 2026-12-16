from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import logging
import os
import re
import sys
import uuid

from contextlib import contextmanager
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Iterator

import ijson

# Compatibilité avec :
#   python -m scripts.cadastre.load_silver
PROJECT_ROOT = Path(__file__).resolve().parents[2]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.common.config_bundle import ConfigBundle, load_config_bundle
from scripts.common.database import get_connection
from scripts.common import metadata
from scripts.common.scope import resolve_department_codes, expand_scope_to_department_units
from scripts.ingestion.writers import PostgresWriter
from scripts.ingestion.engine import UnitLoadResult, UnitStatus
from scripts.ingestion.readers.geopackage_reader import GeoPackageReader, inspect_wkb


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger("silver-loader")


def get_stale_execution_timeout_seconds() -> int:
    """Retourne le délai avant expiration d'une exécution sans heartbeat."""
    raw_value = os.getenv(
        "SILVER_STALE_EXECUTION_TIMEOUT_SECONDS",
        str(metadata.DEFAULT_STALE_EXECUTION_TIMEOUT_SECONDS),
    )
    try:
        value = int(raw_value)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            "SILVER_STALE_EXECUTION_TIMEOUT_SECONDS doit être un entier positif."
        ) from exc
    if value <= 0:
        raise ValueError(
            "SILVER_STALE_EXECUTION_TIMEOUT_SECONDS doit être strictement positif."
        )
    return value

GEOMETRY_TYPE_RE = re.compile(
    r"^\s*geometry\s*\(\s*([^,]+)\s*,\s*(\d+)\s*\)\s*$",
    re.IGNORECASE,
)


# ============================================================
# CONFIGURATION BUNDLE V2
# ============================================================

def load_configuration(domain: str = "cadastre") -> ConfigBundle:
    """Charge les contrats V2 du domaine demandé."""
    if not domain or not domain.strip():
        raise ValueError("Le domaine de configuration est obligatoire.")
    return load_config_bundle(domain.strip())


def get_layer_config(
    bundle: ConfigBundle,
    layer_name: str,
) -> dict[str, Any]:
    """Construit la configuration d'exécution d'une couche à partir des contrats V2."""
    if layer_name not in bundle.selected_layers:
        raise ValueError(
            f"La couche {layer_name!r} n'est pas sélectionnée dans acquisition.yaml."
        )

    try:
        dataset_layer = bundle.dataset.get_layer(layer_name)
        file_config = bundle.dataset.get_layer_file(layer_name)
        silver_table = bundle.ingestion.get_silver_table(layer_name)
    except (KeyError, ValueError, TypeError) as exc:
        raise ValueError(
            f"Configuration Dataset/Silver incomplète pour la couche {layer_name!r}."
        ) from exc

    if silver_table.get("source_layer", layer_name) != layer_name:
        raise ValueError(
            f"La table Silver {layer_name!r} référence une couche source différente : "
            f"{silver_table.get('source_layer')!r}."
        )

    if not isinstance(silver_table.get("columns"), dict):
        raise ValueError(
            f"ingestion.silver.tables.{layer_name}.columns doit être un mapping."
        )

    ingestion = bundle.ingestion
    silver = ingestion.silver
    reader = silver.get("reader", {})
    target = ingestion.target

    reader_adapter = str(reader.get("adapter", "")).strip().lower()
    if reader_adapter not in {"geojson", "geopackage"}:
        raise ValueError(f"Reader non supporté : {reader_adapter!r}.")
    if reader.get("streaming") is not True:
        raise ValueError(f"Le reader {reader_adapter} doit fonctionner en streaming.")
    dataset_raw = bundle.dataset.to_dict()
    dataset_root = dataset_raw.get("dataset", dataset_raw)
    source_model = dataset_root.get("source_model", {})
    geometry_policy = source_model.get("geometry_policy", {})
    preserve_geometry = reader.get("preserve_source_geometry")
    if preserve_geometry is None:
        preserve_geometry = (
            geometry_policy.get("preserve_source_crs") is True
            and geometry_policy.get("preserve_z") is True
            and geometry_policy.get("preserve_m") is True
        ) or "preserve_source_geometry_without_reprojection_or_repair" in str(
            geometry_policy.get("silver", "")
        )
    repair_geometry = reader.get("repair_geometry", geometry_policy.get("repair_geometry"))
    if preserve_geometry is not True:
        raise ValueError("Silver doit conserver les géométries sources sans transformation.")
    if repair_geometry is not False:
        raise ValueError("La réparation géométrique est interdite dans Silver.")

    batch_size = silver.get("batch_size")
    if isinstance(batch_size, bool) or not isinstance(batch_size, int) or batch_size <= 0:
        raise ValueError("ingestion.silver.batch_size doit être un entier positif.")

    silver_schema = target.get("silver_schema")
    table_name = silver_table.get("table")
    if not isinstance(silver_schema, str) or not silver_schema.strip():
        raise ValueError("target.silver_schema est absent ou invalide.")
    if not isinstance(table_name, str) or not table_name.strip():
        raise ValueError(
            f"Nom de table absent pour ingestion.silver.tables.{layer_name}."
        )

    source_srid = reader.get("source_srid")
    crs = dataset_layer.get("geometry", {}).get("crs")
    crs_match = re.fullmatch(r"EPSG:(\d+)", str(crs or ""), flags=re.IGNORECASE)
    if crs_match is None:
        raise ValueError(
            f"CRS source non pris en charge pour {layer_name!r} : {crs!r}."
        )
    dataset_srid = int(crs_match.group(1))
    if source_srid is None:
        source_srid = dataset_srid
    if isinstance(source_srid, bool) or not isinstance(source_srid, int) or source_srid <= 0:
        raise ValueError("SRID source absent ou invalide.")
    if dataset_srid != source_srid:
        raise ValueError(
            f"Incohérence de SRID pour {layer_name!r} : "
            f"Dataset={dataset_srid}, Ingestion={source_srid}."
        )

    geometry_column_configs = [
        (name, definition)
        for name, definition in silver_table["columns"].items()
        if definition.get("source") == "geometry"
    ]
    if len(geometry_column_configs) != 1:
        raise ValueError(
            f"La table Silver {layer_name!r} doit déclarer exactement "
            "une colonne source='geometry'."
        )

    geometry_column_name, geometry_column_config = geometry_column_configs[0]
    geometry_type_match = GEOMETRY_TYPE_RE.fullmatch(
        str(geometry_column_config.get("type", ""))
    )
    if geometry_type_match is None:
        raise ValueError(
            f"Type SQL géométrique invalide pour "
            f"{layer_name}.{geometry_column_name} : "
            f"{geometry_column_config.get('type')!r}."
        )

    silver_geometry_type = geometry_type_match.group(1).strip().upper()
    silver_srid = int(geometry_type_match.group(2))
    if silver_srid != source_srid:
        raise ValueError(
            f"Incohérence de SRID entre la colonne Silver ({silver_srid}) "
            f"et le reader ({source_srid}) pour {layer_name!r}."
        )
    dataset_geometry = dataset_layer.get("geometry", {})
    expected_base_type = normalize_expected_geometry_types(dataset_geometry.get("type"))[0].upper()
    sql_base_type = silver_geometry_type.removesuffix("ZM").removesuffix("Z").removesuffix("M")
    if sql_base_type not in {expected_base_type, "GEOMETRY"}:
        raise ValueError(
            f"Type géométrique SQL incohérent pour {layer_name!r}: "
            f"{silver_geometry_type!r} vs {expected_base_type!r}."
        )
    sql_has_z = silver_geometry_type.endswith(("Z", "ZM"))
    sql_has_m = silver_geometry_type.endswith(("M", "ZM"))
    if dataset_geometry.get("has_z") is not None and sql_has_z != bool(dataset_geometry["has_z"]):
        raise ValueError(f"Dimension Z de la colonne Silver incohérente pour {layer_name!r}.")
    if dataset_geometry.get("has_m") is not None and sql_has_m != bool(dataset_geometry["has_m"]):
        raise ValueError(f"Dimension M de la colonne Silver incohérente pour {layer_name!r}.")

    compression = str(file_config.get("compression") or "none").lower()
    supported_compressions = {"none", ""} if reader_adapter == "geopackage" else {"gzip", "none", ""}
    if compression not in supported_compressions:
        raise ValueError(
            f"Compression source non supportée pour {layer_name!r} : {compression!r}."
        )
    source_format = str(file_config.get("format") or "").lower()
    if reader_adapter == "geopackage" and source_format not in {"gpkg", "geopackage"}:
        raise ValueError(f"Le reader GeoPackage exige un format gpkg, reçu {source_format!r}.")
    if reader_adapter == "geojson" and source_format not in {"geojson", "json"}:
        raise ValueError(f"Le reader GeoJSON exige un format GeoJSON, reçu {source_format!r}.")

    return {
        "layer_name": layer_name,
        "dataset_layer": dataset_layer,
        "file": file_config,
        "table": silver_table,
        "schema": silver_schema,
        "table_name": table_name,
        "columns": silver_table["columns"],
        "batch_size": batch_size,
        "source_srid": source_srid,
        "compression": compression or "none",
        "reader_adapter": reader_adapter,
        "source_geometry_column": reader.get("geometry_column", "geometrie"),
        "source_fid_column": dataset_root.get("identifiers", {}).get("technical_identifier", "fid"),
        "geometry_encoding": "wkb" if reader_adapter == "geopackage" else "geojson",
        "geometry_nullable": bool(geometry_column_config.get("nullable", True)),
        "geometry_column": geometry_column_name,
        "geometry_sql_type": geometry_type_match.group(1).strip(),
    }


def validate_loading_strategy(bundle: ConfigBundle) -> None:
    """Le loader conserve les versions Silver : il n'exécute que la stratégie append."""
    silver_loading = bundle.ingestion.silver.get("loading", {})
    strategy = silver_loading.get("strategy", "append")
    if strategy != "append":
        raise ValueError(
            "Stratégie Silver incompatible : silver.loading.strategy doit valoir 'append'. "
            f"Valeur actuelle : {strategy!r}. La stratégie globale loading.strategy "
            "reste réservée au processus de construction/publication Gold."
        )


def resolve_scopes(
    bundle: ConfigBundle,
    requested_scope_codes: list[str] | None = None,
    acquisition_scope: dict[str, Any] | None = None,
) -> list[dict[str, str]]:
    """Résout les unités depuis le périmètre réellement persisté en Bronze."""
    configured = bundle.acquisition.scope
    configured_type = str(configured.get("type", "")).strip().lower()
    if configured_type not in {"department", "national"}:
        raise ValueError(
            f"Scope non pris en charge : {configured_type!r}. Valeurs : department, national."
        )
    configured_codes = resolve_department_codes(configured.get("codes"))

    if acquisition_scope is None:
        raise ValueError(
            "Le périmètre réel de l'acquisition doit être lu dans meta.acquisition "
            "avant de planifier l'ingestion."
        )
    actual_type = str(acquisition_scope.get("scope_type", "")).strip().lower()
    if actual_type not in {"department", "national"}:
        raise ValueError(f"Type de périmètre enregistré invalide : {actual_type!r}.")
    if actual_type == "national" and configured_type != "national":
        raise ValueError("L'acquisition est nationale mais le contrat chargé ne l'est pas.")
    actual_codes = resolve_department_codes(acquisition_scope.get("scope_codes"))
    outside_contract = sorted(set(actual_codes) - set(configured_codes))
    if outside_contract:
        raise ValueError(
            f"L'acquisition contient des départements absents du contrat : {outside_contract}."
        )
    codes = resolve_department_codes(actual_codes, requested_scope_codes)
    return expand_scope_to_department_units(codes)


# ============================================================
# BRONZE INTEGRITY
# ============================================================

def calculate_file_metadata(path: Path) -> tuple[str, int]:
    digest = hashlib.sha256()
    size = 0

    with path.open("rb") as file:
        while chunk := file.read(1024 * 1024):
            digest.update(chunk)
            size += len(chunk)

    return digest.hexdigest(), size


def validate_bronze_file(dataset: dict[str, Any]) -> Path:
    raw_path = dataset.get("content_path")
    if not raw_path:
        raise ValueError("Le chemin physique de l'objet Bronze est absent.")

    path = Path(raw_path)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    path = path.resolve()

    if not path.is_file():
        raise FileNotFoundError(f"Objet Bronze introuvable : {path}")

    actual_sha256, actual_size = calculate_file_metadata(path)

    if actual_sha256 != dataset.get("sha256"):
        raise ValueError(
            "SHA-256 incorrect : "
            f"{actual_sha256} != {dataset.get('sha256')}"
        )

    if actual_size != dataset.get("file_size_bytes"):
        raise ValueError(
            "Taille incorrecte : "
            f"{actual_size} != {dataset.get('file_size_bytes')}"
        )

    logger.info(
        "Intégrité Bronze validée : SHA-256=%s, taille=%s octets.",
        actual_sha256,
        actual_size,
    )
    return path


def validate_acquired_dataset(
    dataset: dict[str, Any],
    acquisition_id: uuid.UUID,
    layer_name: str,
    scope: dict[str, str],
    bundle: ConfigBundle,
    layer_config: dict[str, Any],
) -> None:
    expected = {
        "acquisition_id": acquisition_id,
        "resource_name": layer_name,
        "country_code": scope["country_code"],
        "scope_type": scope["scope_type"],
        "scope_code": scope["scope_code"],
        "source_name": bundle.dataset.provider["source_name"],
    }

    for field, expected_value in expected.items():
        actual_value = dataset.get(field)
        if actual_value != expected_value:
            raise ValueError(
                f"Incohérence des métadonnées Bronze pour {field} : "
                f"{actual_value!r} != {expected_value!r}."
            )

    expected_format = str(layer_config["file"].get("format", "")).lower()
    actual_format = str(dataset.get("file_format", "")).lower()
    format_aliases = {"geopackage": "gpkg", "gpkg": "gpkg", "geojson": "geojson", "json": "geojson"}
    if format_aliases.get(actual_format, actual_format) != format_aliases.get(expected_format, expected_format):
        raise ValueError(
            f"Format Bronze inattendu : {actual_format!r} != {expected_format!r}."
        )

    expected_compression = layer_config["compression"]
    actual_compression = str(dataset.get("compression") or "none").lower()
    if actual_compression != expected_compression:
        raise ValueError(
            f"Compression Bronze inattendue : {actual_compression!r} "
            f"!= {expected_compression!r}."
        )


# ============================================================
# SOURCE VALUE EXTRACTION
# ============================================================

def get_source_value(feature: dict[str, Any], source: str) -> Any:
    if source == "geometry":
        return feature.get("geometry")

    current: Any = feature
    for part in source.split("."):
        if not isinstance(current, dict):
            return None
        if part in current:
            current = current.get(part)
        elif isinstance(current, dict) and "properties" in current and part in current["properties"]:
            current = current["properties"].get(part)
        else:
            return None
    return current


# ============================================================
# VALUE CONVERSION
# ============================================================

def convert_value(
    value: Any,
    column_name: str,
    column_config: dict[str, Any],
    row_number: int,
) -> Any:
    if value is None:
        if column_config.get("nullable", True):
            return None
        raise ValueError(f"Valeur NULL interdite : ligne {row_number}, colonne {column_name}.")

    column_type = str(column_config["type"]).upper().strip()
    if column_type.startswith(("VARCHAR", "CHAR")) or column_type in {"TEXT", "UUID"}:
        result = str(value)
        length_match = re.search(r"\((\d+)\)", column_type)
        if length_match and len(result) > int(length_match.group(1)):
            raise ValueError(
                f"Valeur trop longue : ligne {row_number}, colonne {column_name}, "
                f"longueur {len(result)}, maximum {length_match.group(1)}."
            )
        return result

    if column_type in {"INTEGER", "BIGINT", "SMALLINT"}:
        number = Decimal(str(value))
        if number != number.to_integral_value():
            raise ValueError(f"Entier invalide : ligne {row_number}, colonne {column_name} : {value!r}.")
        return int(number)

    if column_type in {"REAL", "DOUBLE PRECISION", "NUMERIC", "DECIMAL"} or column_type.startswith(("NUMERIC(", "DECIMAL(")):
        return Decimal(str(value))

    if column_type == "BOOLEAN":
        if isinstance(value, bool):
            return value
        if value in (0, 1):
            return bool(value)
        raise ValueError(f"Booléen invalide : ligne {row_number}, colonne {column_name} : {value!r}.")

    if column_type == "DATE":
        if isinstance(value, date) and not isinstance(value, datetime):
            return value
        try:
            return date.fromisoformat(str(value)[:10])
        except ValueError as exc:
            raise ValueError(f"Date invalide : ligne {row_number}, colonne {column_name} : {value!r}.") from exc

    if column_type in {"TIMESTAMP", "TIMESTAMP WITHOUT TIME ZONE", "TIMESTAMPTZ", "TIMESTAMP WITH TIME ZONE"}:
        if isinstance(value, datetime):
            return value
        try:
            return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError(f"Timestamp invalide : ligne {row_number}, colonne {column_name} : {value!r}.") from exc

    raise ValueError(f"Type SQL non géré : {column_type}, colonne {column_name}.")


# ============================================================
# FEATURE CONVERSION
# ============================================================

def normalize_expected_geometry_types(value: Any) -> list[str]:
    if isinstance(value, str) and value.strip():
        return [value.strip()]

    if (
        isinstance(value, list)
        and value
        and all(isinstance(item, str) and item.strip() for item in value)
    ):
        return [item.strip() for item in value]

    raise ValueError(f"Déclaration geometry.type invalide : {value!r}.")


def is_empty_geometry(geometry: Any) -> bool:
    if not isinstance(geometry, dict):
        return True

    coordinates = geometry.get("coordinates")
    if not isinstance(coordinates, list) or not coordinates:
        return True

    return False


def convert_feature(
    feature: dict[str, Any],
    layer_config: dict[str, Any],
    execution_id: uuid.UUID,
    row_number: int,
) -> tuple[Any, ...]:
    geometry = feature.get("geometry")
    geometry_nullable = layer_config.get("geometry_nullable", True)

    if geometry is None:
        if not geometry_nullable:
            raise ValueError(f"Géométrie absente à la ligne {row_number}.")
    elif isinstance(geometry, (bytes, bytearray, memoryview)):
        info = inspect_wkb(bytes(geometry))
        expected_types = normalize_expected_geometry_types(
            layer_config["dataset_layer"]["geometry"]["type"]
        )
        if info["geometry_type"] not in expected_types:
            raise ValueError(
                f"Type WKB inattendu à la ligne {row_number}: {info['geometry_type']!r}; "
                f"attendu: {expected_types}."
            )
        actual_srid = feature.get("geometry_srid")
        if actual_srid is not None and int(actual_srid) != layer_config["source_srid"]:
            raise ValueError(
                f"SRID WKB inattendu à la ligne {row_number}: {actual_srid}, "
                f"attendu {layer_config['source_srid']}."
            )
        expected_has_z = layer_config["dataset_layer"].get("geometry", {}).get("has_z")
        expected_has_m = layer_config["dataset_layer"].get("geometry", {}).get("has_m")
        if expected_has_z is not None and bool(expected_has_z) != info["has_z"]:
            raise ValueError(f"Dimension Z incohérente à la ligne {row_number}.")
        if expected_has_m is not None and bool(expected_has_m) != info["has_m"]:
            raise ValueError(f"Dimension M incohérente à la ligne {row_number}.")
    elif isinstance(geometry, dict):
        if is_empty_geometry(geometry):
            if not geometry_nullable:
                raise ValueError(f"Géométrie vide à la ligne {row_number}.")
        else:
            expected_types = normalize_expected_geometry_types(
                layer_config["dataset_layer"]["geometry"]["type"]
            )
            if geometry.get("type") not in expected_types:
                raise ValueError(
                    f"Type géométrique inattendu à la ligne {row_number}: "
                    f"{geometry.get('type')!r} (attendu: {expected_types})."
                )
    else:
        raise ValueError(f"Représentation géométrique invalide à la ligne {row_number}.")

    values: list[Any] = []
    for column_name, column_config in layer_config["columns"].items():
        if column_config.get("generation") == "identity" or column_config.get("default") is not None:
            continue
        source = column_config.get("source")
        if source == "execution_id":
            value = execution_id
        elif source == "source_row_number":
            value = row_number
        elif source == "geometry":
            if geometry is None:
                value = None
            elif isinstance(geometry, (bytes, bytearray, memoryview)):
                value = bytes(geometry)
            else:
                value = json.dumps(
                    geometry, ensure_ascii=False, separators=(",", ":"),
                    default=lambda obj: float(obj) if isinstance(obj, Decimal) else obj,
                )
        elif isinstance(source, str) and source:
            raw_value = get_source_value(feature, source)
            value = convert_value(raw_value, column_name, column_config, row_number)
        else:
            raise ValueError(f"Source absente ou invalide pour la colonne {column_name!r}.")
        values.append(value)
    return tuple(values)


# ============================================================
# SQL CONSTRUCTION
# ============================================================

def build_insert_query(
    bundle: ConfigBundle,
    layer_name: str,
) -> tuple[Any, list[str]]:
    """Délègue la construction SQL au writer PostgreSQL."""
    layer_config = get_layer_config(bundle, layer_name)
    return PostgresWriter().build_insert_query(layer_config)


# ============================================================
# GEOJSON STREAMING
# ============================================================

@contextmanager
def open_source_file(path: Path, compression: str) -> Iterator[Any]:
    if compression == "gzip":
        with gzip.open(path, "rb") as source:
            yield source
    elif compression == "none":
        with path.open("rb") as source:
            yield source
    else:
        raise ValueError(f"Compression non supportée : {compression!r}.")


def process_geojson(
    path: Path,
    bundle: ConfigBundle,
    layer_name: str,
    execution_id: uuid.UUID | None,
    cursor: Any = None,
    dry_run: bool = False,
    stats: dict[str, int] | None = None,
) -> tuple[int, int]:
    layer_config = get_layer_config(bundle, layer_name)
    batch_size = layer_config["batch_size"]

    if not dry_run:
        if execution_id is None:
            raise ValueError("execution_id obligatoire hors DRY-RUN.")
        if cursor is None:
            raise ValueError("Un curseur PostgreSQL est obligatoire hors DRY-RUN.")

    writer = PostgresWriter()
    query = None
    if not dry_run:
        query, _ = writer.build_insert_query(layer_config)

    if stats is None:
        stats = {}

    records_read = 0
    records_loaded = 0
    empty_geometry_count = 0
    batch: list[tuple[Any, ...]] = []

    logger.info("Début de lecture GeoJSON : %s", path)
    if not dry_run:
        metadata.heartbeat_execution(execution_id)

    with open_source_file(path, layer_config["compression"]) as source:
        for feature in ijson.items(source, "features.item"):
            records_read += 1
            stats["records_read"] = records_read

            if not isinstance(feature, dict):
                raise ValueError(
                    f"Feature GeoJSON invalide à la ligne {records_read}."
                )

            if is_empty_geometry(feature.get("geometry")):
                empty_geometry_count += 1
                stats["empty_geometry_count"] = empty_geometry_count
                continue

            row = convert_feature(
                feature=feature,
                layer_config=layer_config,
                execution_id=execution_id,
                row_number=records_read,
            )

            if dry_run:
                continue

            batch.append(row)
            if len(batch) >= batch_size:
                records_loaded += writer.write_batch(cursor, query, batch)
                stats["records_loaded"] = records_loaded
                batch.clear()
                metadata.heartbeat_execution(execution_id)

                if records_loaded and records_loaded % 10000 == 0:
                    logger.info("%s lignes chargées.", records_loaded)

        if batch and not dry_run:
            records_loaded += writer.write_batch(cursor, query, batch)
            stats["records_loaded"] = records_loaded
            batch.clear()
            metadata.heartbeat_execution(execution_id)

    stats["records_read"] = records_read
    stats["records_loaded"] = records_loaded
    stats["empty_geometry_count"] = empty_geometry_count

    if empty_geometry_count:
        raise ValueError(
            f"{empty_geometry_count} géométrie(s) absente(s) ou vide(s) détectée(s) "
            f"dans {layer_name}. Politique Dataset : rejet et comptabilisation. "
            "Le chargement complet est annulé."
        )

    if dry_run:
        logger.info(
            "DRY-RUN : %s features contrôlées, aucune écriture.",
            records_read,
        )
    else:
        if records_read != records_loaded:
            raise RuntimeError(
                f"Incohérence : {records_read} features lues, "
                f"{records_loaded} lignes chargées."
            )
        logger.info("Chargement terminé : %s lignes.", records_loaded)

    return records_read, records_loaded


def process_geopackage(
    path: Path,
    bundle: ConfigBundle,
    layer_name: str,
    execution_id: uuid.UUID | None,
    cursor: Any = None,
    dry_run: bool = False,
    stats: dict[str, int] | None = None,
) -> tuple[int, int]:
    layer_config = get_layer_config(bundle, layer_name)
    if layer_config["reader_adapter"] != "geopackage":
        raise ValueError(f"La couche {layer_name!r} n'est pas configurée pour GeoPackage.")
    if not dry_run and (execution_id is None or cursor is None):
        raise ValueError("execution_id et curseur PostgreSQL obligatoires hors DRY-RUN.")

    writer = PostgresWriter()
    query = None if dry_run else writer.build_insert_query(layer_config)[0]
    stats = stats if stats is not None else {}
    records_read = records_loaded = 0
    batch: list[tuple[Any, ...]] = []
    dataset_geometry = layer_config["dataset_layer"].get("geometry", {})
    expected_types = normalize_expected_geometry_types(dataset_geometry.get("type"))
    reader = GeoPackageReader(
        layer_name,
        expected_srid=layer_config["source_srid"],
        expected_geometry_types=expected_types,
        expected_has_z=dataset_geometry.get("has_z"),
        expected_has_m=dataset_geometry.get("has_m"),
        expected_geometry_column=layer_config["source_geometry_column"],
        expected_fid_column=layer_config["source_fid_column"],
    )
    logger.info("Début de lecture GeoPackage : fichier=%s, couche=%s", path, layer_name)
    if not dry_run:
        metadata.heartbeat_execution(execution_id)

    for feature in reader.read(path, compression=layer_config["compression"]):
        records_read += 1
        stats["records_read"] = records_read
        row = convert_feature(feature, layer_config, execution_id, records_read)
        if dry_run:
            continue
        batch.append(row)
        if len(batch) >= layer_config["batch_size"]:
            records_loaded += writer.write_batch(cursor, query, batch)
            stats["records_loaded"] = records_loaded
            batch.clear()
            metadata.heartbeat_execution(execution_id)

    if batch and not dry_run:
        records_loaded += writer.write_batch(cursor, query, batch)
        batch.clear()
        metadata.heartbeat_execution(execution_id)
    stats["records_read"] = records_read
    stats["records_loaded"] = records_loaded
    stats["empty_geometry_count"] = 0
    if not dry_run and records_read != records_loaded:
        raise RuntimeError(
            f"Incohérence GeoPackage : {records_read} features lues, "
            f"{records_loaded} lignes chargées."
        )
    logger.info(
        "%s GeoPackage terminé : %s features lues, %s lignes chargées.",
        "DRY-RUN" if dry_run else "Chargement", records_read, records_loaded,
    )
    return records_read, records_loaded


def process_source(
    path: Path,
    bundle: ConfigBundle,
    layer_name: str,
    execution_id: uuid.UUID | None,
    cursor: Any = None,
    dry_run: bool = False,
    stats: dict[str, int] | None = None,
) -> tuple[int, int]:
    adapter = get_layer_config(bundle, layer_name)["reader_adapter"]
    processor = process_geopackage if adapter == "geopackage" else process_geojson
    return processor(
        path=path, bundle=bundle, layer_name=layer_name,
        execution_id=execution_id, cursor=cursor, dry_run=dry_run, stats=stats,
    )


# ============================================================
# LOAD ORCHESTRATION
# ============================================================

def load_dataset(
    acquisition_id: uuid.UUID,
    scope: dict[str, str],
    layer_name: str,
    dry_run: bool = False,
    bundle: ConfigBundle | None = None,
) -> UnitLoadResult:
    bundle = bundle or load_configuration()
    validate_loading_strategy(bundle)

    # Validation anticipée de la déclaration Dataset/Silver.
    layer_config = get_layer_config(bundle, layer_name)

    # Lecture des métadonnées Bronze selon les dimensions mutualisées.
    dataset = metadata.get_acquired_dataset(
        acquisition_id,
        resource_name=layer_name,
        country_code=scope["country_code"],
        scope_type=scope["scope_type"],
        scope_code=scope["scope_code"],
    )

    validate_acquired_dataset(
        dataset=dataset,
        acquisition_id=acquisition_id,
        layer_name=layer_name,
        scope=scope,
        bundle=bundle,
        layer_config=layer_config,
    )

    # Vérification du contenu physique Bronze (SHA-256 et taille).
    path = validate_bronze_file(dataset)

    dataset_version_id = dataset["dataset_version_id"]
    acquisition_dataset_id = dataset["acquisition_dataset_id"]

    logger.info("Dataset : %s", layer_name)
    logger.info("Acquisition : %s", acquisition_id)
    logger.info("Association acquisition/dataset : %s", acquisition_dataset_id)
    logger.info("Version du dataset : %s", dataset_version_id)
    logger.info(
        "Périmètre : %s / %s / %s",
        scope["country_code"], scope["scope_type"], scope["scope_code"],
    )
    logger.info("Table cible : %s.%s", layer_config["schema"], layer_config["table_name"])
    logger.info("Fichier Bronze : %s", path)

    history = metadata.get_dataset_load_status(dataset_version_id)
    logger.info("Historique Silver : %s", history["status"])

    # --------------------------------------------------------
    # DRY-RUN : validation complète, aucune écriture en base
    # --------------------------------------------------------
    if dry_run:
        stats = {
            "records_read": 0,
            "records_loaded": 0,
            "empty_geometry_count": 0,
        }
        records_read, _ = process_source(
            path=path,
            bundle=bundle,
            layer_name=layer_name,
            execution_id=None,
            dry_run=True,
            stats=stats,
        )
        logger.info(
            "DRY-RUN terminé : %s features contrôlées ; "
            "historique Silver=%s ; aucune écriture effectuée.",
            records_read,
            history["status"],
        )
        return UnitLoadResult(
            status=UnitStatus.VALIDATED,
            records_read=records_read,
            records_loaded=0,
            detail="DRY-RUN : aucune écriture Silver.",
        )

    # --------------------------------------------------------
    # RÉSERVATION ATOMIQUE DE LA VERSION
    # --------------------------------------------------------
    claim = metadata.claim_dataset_execution(
        dataset,
        stale_after_seconds=get_stale_execution_timeout_seconds(),
    )

    if not claim["claimed"]:
        logger.info(
            "Chargement ignoré : dataset_version_id=%s, statut=%s.",
            dataset_version_id,
            claim["status"],
        )
        skipped_status = (
            UnitStatus.SKIPPED_ALREADY_LOADED
            if claim["status"] == "ALREADY_LOADED"
            else UnitStatus.SKIPPED_IN_PROGRESS
        )
        return UnitLoadResult(
            status=skipped_status,
            detail=f"Réservation refusée : {claim['status']}.",
        )

    execution_id = claim["execution_id"]
    if execution_id is None:
        raise RuntimeError(
            "La réservation a été déclarée acquise sans execution_id."
        )

    logger.info(
        "Dataset réservé : dataset_version_id=%s, execution_id=%s.",
        dataset_version_id,
        execution_id,
    )

    stats = {
        "records_read": 0,
        "records_loaded": 0,
        "empty_geometry_count": 0,
    }

    try:
        # Les insertions Silver et le statut SUCCESS sont atomiques.
        with get_connection() as connection:
            with connection.cursor() as cursor:
                records_read, records_loaded = process_source(
                    path=path,
                    bundle=bundle,
                    layer_name=layer_name,
                    execution_id=execution_id,
                    cursor=cursor,
                    dry_run=False,
                    stats=stats,
                )

                if records_read != records_loaded:
                    raise RuntimeError(
                        f"Incohérence : {records_read} lues, "
                        f"{records_loaded} chargées."
                    )

            # SUCCESS est enregistré dans la même transaction que les INSERT.
            metadata.complete_execution(
                execution_id,
                records_read,
                records_loaded,
                connection=connection,
            )

        logger.info("========================================")
        logger.info("CHARGEMENT SILVER TERMINÉ")
        logger.info("Execution ID : %s", execution_id)
        logger.info("Lignes lues : %s", records_read)
        logger.info("Lignes chargées : %s", records_loaded)
        logger.info("========================================")
        return UnitLoadResult(
            status=UnitStatus.LOADED,
            records_read=records_read,
            records_loaded=records_loaded,
        )

    except Exception as exc:
        logger.exception("Échec du chargement Silver.")

        # Les INSERT de cette exécution sont annulés par rollback.
        # Le compteur persisté doit donc rester à zéro.
        try:
            metadata.fail_execution(
                execution_id,
                stats.get("records_read", 0),
                0,
                str(exc),
            )
        except Exception:
            logger.exception("Impossible de clôturer l'exécution en FAILED.")

        return 1



def load_acquisition(
    acquisition_id: uuid.UUID,
    domain: str = "cadastre",
    requested_scope_codes: list[str] | None = None,
    layer_names: list[str] | None = None,
    dry_run: bool = False,
) -> int:
    """Prépare le plan d'ingestion puis délègue son exécution à l'Engine commun."""
    bundle = load_configuration(domain)
    validate_loading_strategy(bundle)
    acquisition_scope = metadata.get_acquisition_scope(acquisition_id)
    if acquisition_scope.get("source_name") != bundle.dataset.provider.get("source_name"):
        raise ValueError(
            "La source de l'acquisition ne correspond pas au DatasetContract : "
            f"{acquisition_scope.get('source_name')!r}."
        )
    if acquisition_scope.get("vintage") is not None and str(acquisition_scope["vintage"]) != bundle.acquisition.vintage:
        raise ValueError(
            "Le millésime de l'acquisition ne correspond pas au contrat chargé : "
            f"{acquisition_scope['vintage']!r} != {bundle.acquisition.vintage!r}."
        )
    if acquisition_scope.get("acquisition_status") not in {"SUCCESS", "PARTIAL"}:
        raise ValueError(
            "L'acquisition doit être clôturée en SUCCESS ou PARTIAL avant ingestion ; "
            f"statut actuel : {acquisition_scope.get('acquisition_status')!r}."
        )
    scopes = resolve_scopes(bundle, requested_scope_codes, acquisition_scope)
    if layer_names is None:
        if domain == "cadastre":
            layers = ["parcelles"]
        else:
            raise ValueError("Préciser --layer ou --all-layers pour ce domaine.")
    else:
        layers = layer_names

    unknown_layers = sorted(set(layers) - set(bundle.selected_layers))
    if unknown_layers:
        raise ValueError(
            f"Couches absentes de la sélection Acquisition : {unknown_layers}."
        )

    from scripts.ingestion.engine import SilverIngestionEngine

    engine = SilverIngestionEngine(
        unit_loader=load_dataset,
        logger=logger,
    )
    result = engine.run(
        acquisition_id=acquisition_id,
        scopes=scopes,
        resources=layers,
        dry_run=dry_run,
        bundle=bundle,
    )
    logger.info(
        "Bilan ingestion : total=%s, chargées=%s, déjà chargées=%s, "
        "en cours=%s, validées DRY-RUN=%s, échecs=%s",
        result.total_units,
        result.loaded_units,
        result.skipped_already_loaded_units,
        result.skipped_in_progress_units,
        result.validated_units,
        result.failed_units,
    )
    return 1 if result.failed_units else 0


# ============================================================
# CLI
# ============================================================

def main() -> int:
    parser = argparse.ArgumentParser(
        description="Chargement Silver piloté par les contrats V2 (par scope et ressource)."
    )
    parser.add_argument(
        "--acquisition-id", required=True,
        help="Identifiant UUID de l'acquisition Bronze.",
    )
    parser.add_argument(
        "--domain", default="cadastre",
        help="Domaine dont charger le ConfigBundle (défaut : cadastre).",
    )
    parser.add_argument(
        "--scope-code", action="append", dest="scope_codes",
        help="Code de périmètre à charger. Répéter pour plusieurs départements. "
             "Sans cette option, tous les codes du contrat sont traités.",
    )
    parser.add_argument(
        "--department", dest="legacy_department",
        help="Alias de compatibilité de --scope-code (un seul département).",
    )
    parser.add_argument(
        "--layer", action="append", dest="layers",
        help="Couche à charger. Répéter pour plusieurs couches. Défaut : parcelles.",
    )
    parser.add_argument(
        "--all-layers", action="store_true",
        help="Charge toutes les couches sélectionnées dans acquisition.yaml.",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Valide les fichiers sans écrire dans PostgreSQL.",
    )
    args = parser.parse_args()

    try:
        acquisition_id = uuid.UUID(args.acquisition_id)
    except ValueError:
        parser.error("--acquisition-id doit être un UUID valide.")

    requested_codes = list(args.scope_codes or [])
    if args.legacy_department:
        if requested_codes:
            parser.error("Ne pas mélanger --department et --scope-code.")
        requested_codes = [args.legacy_department]

    try:
        bundle = load_configuration(args.domain)
        if args.all_layers:
            layers = list(bundle.selected_layers)
        elif args.layers:
            layers = args.layers
        elif args.domain == "cadastre":
            layers = ["parcelles"]
        else:
            layers = None
        return load_acquisition(
            acquisition_id=acquisition_id,
            domain=args.domain,
            requested_scope_codes=requested_codes or None,
            layer_names=layers,
            dry_run=args.dry_run,
        )
    except Exception as exc:
        logger.exception("Échec de l'orchestration Silver : %s", exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
