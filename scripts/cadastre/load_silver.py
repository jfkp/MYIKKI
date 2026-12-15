from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import logging
import re
import sys
import uuid

from contextlib import contextmanager
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any, Iterator

import ijson
from psycopg import sql

# Compatibilité avec :
#   python -m scripts.cadastre.load_silver
PROJECT_ROOT = Path(__file__).resolve().parents[2]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.common.config_bundle import ConfigBundle, load_config_bundle
from scripts.common.database import get_connection
from scripts.common import metadata


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger("cadastre-silver-loader")

GEOMETRY_TYPE_RE = re.compile(
    r"^\s*geometry\s*\(\s*([^,]+)\s*,\s*(\d+)\s*\)\s*$",
    re.IGNORECASE,
)


# ============================================================
# CONFIGURATION BUNDLE V2
# ============================================================

def load_configuration() -> ConfigBundle:
    """Charge et valide ensemble les contrats Dataset, Acquisition et Ingestion."""
    bundle = load_config_bundle("cadastre")

    if bundle.domain != "cadastre":
        raise ValueError(
            f"Domaine de configuration inattendu : {bundle.domain!r}"
        )

    if bundle.dataset_id != "cadastre_etalab":
        raise ValueError(
            f"Dataset inattendu pour le loader Cadastre : {bundle.dataset_id!r}"
        )

    return bundle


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

    if reader.get("adapter") != "geojson":
        raise ValueError(
            f"Reader non supporté pour Cadastre : {reader.get('adapter')!r}."
        )
    if reader.get("streaming") is not True:
        raise ValueError("Le reader GeoJSON doit fonctionner en streaming.")
    if reader.get("preserve_source_geometry") is not True:
        raise ValueError(
            "Silver doit conserver les géométries sources sans transformation."
        )
    if reader.get("repair_geometry") is not False:
        raise ValueError(
            "La réparation géométrique est interdite dans Silver."
        )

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
    if isinstance(source_srid, bool) or not isinstance(source_srid, int) or source_srid <= 0:
        raise ValueError("ingestion.silver.reader.source_srid doit être un entier positif.")

    crs = dataset_layer.get("geometry", {}).get("crs")
    crs_match = re.fullmatch(r"EPSG:(\d+)", str(crs or ""), flags=re.IGNORECASE)
    if crs_match is None:
        raise ValueError(
            f"CRS source non pris en charge pour {layer_name!r} : {crs!r}."
        )
    dataset_srid = int(crs_match.group(1))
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

    silver_srid = int(geometry_type_match.group(2))
    if silver_srid != source_srid:
        raise ValueError(
            f"Incohérence de SRID entre la colonne Silver ({silver_srid}) "
            f"et le reader ({source_srid}) pour {layer_name!r}."
        )

    compression = str(file_config.get("compression") or "none").lower()
    if compression not in {"gzip", "none", ""}:
        raise ValueError(
            f"Compression source non supportée pour {layer_name!r} : {compression!r}."
        )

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
        "geometry_column": geometry_column_name,
        "geometry_sql_type": geometry_type_match.group(1).strip(),
    }


def validate_loading_strategy(bundle: ConfigBundle) -> None:
    """Le loader conserve les versions Silver : il n'exécute que la stratégie append."""
    strategy = bundle.ingestion.loading.get("strategy")
    if strategy != "append":
        raise ValueError(
            "Stratégie Silver incompatible : ingestion.yaml doit déclarer "
            f"loading.strategy: append (valeur actuelle : {strategy!r}). "
            "Le loader n'effectue ni TRUNCATE ni remplacement de snapshot."
        )


def validate_scope(bundle: ConfigBundle, department_code: str) -> None:
    scope = bundle.acquisition.scope
    scope_type = scope.get("type")
    scope_codes = scope.get("codes", [])

    if scope_type != "department":
        raise ValueError(
            f"Type de périmètre Acquisition inattendu : {scope_type!r}."
        )
    if department_code not in [str(code) for code in scope_codes]:
        raise ValueError(
            f"Département {department_code!r} absent de acquisition.selection.scope.codes "
            f"({scope_codes!r})."
        )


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
    department_code: str,
    bundle: ConfigBundle,
    layer_config: dict[str, Any],
) -> None:
    expected = {
        "acquisition_id": acquisition_id,
        "resource_name": layer_name,
        "country_code": "FR",
        "scope_type": "department",
        "scope_code": department_code,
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
    if actual_format != expected_format:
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
        current = current.get(part)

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
        raise ValueError(
            f"Valeur NULL interdite : ligne {row_number}, colonne {column_name}."
        )

    column_type = str(column_config["type"]).upper().strip()

    if column_type.startswith("VARCHAR"):
        result = str(value)
        length_match = re.search(r"\((\d+)\)", column_type)
        if length_match:
            max_length = int(length_match.group(1))
            if len(result) > max_length:
                raise ValueError(
                    f"Valeur trop longue : ligne {row_number}, colonne {column_name}, "
                    f"longueur {len(result)}, maximum {max_length}."
                )
        return result

    if column_type in {"INTEGER", "BIGINT", "SMALLINT"}:
        number = Decimal(str(value))
        if number != number.to_integral_value():
            raise ValueError(
                f"Entier invalide : ligne {row_number}, "
                f"colonne {column_name} : {value!r}."
            )
        return int(number)

    if column_type == "BOOLEAN":
        if isinstance(value, bool):
            return value
        raise ValueError(
            f"Booléen invalide : ligne {row_number}, "
            f"colonne {column_name} : {value!r}."
        )

    if column_type == "DATE":
        try:
            return date.fromisoformat(str(value))
        except ValueError as exc:
            raise ValueError(
                f"Date invalide : ligne {row_number}, "
                f"colonne {column_name} : {value!r}."
            ) from exc

    raise ValueError(
        f"Type SQL non géré : {column_type}, colonne {column_name}."
    )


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
    if is_empty_geometry(geometry):
        raise ValueError(
            f"Géométrie absente ou vide à la ligne {row_number}."
        )

    expected_types = normalize_expected_geometry_types(
        layer_config["dataset_layer"]["geometry"]["type"]
    )
    geometry_type = geometry.get("type")
    if geometry_type not in expected_types:
        raise ValueError(
            f"Type géométrique inattendu à la ligne {row_number} : "
            f"{geometry_type!r} (attendu : {', '.join(expected_types)})."
        )

    values: list[Any] = []

    for column_name, column_config in layer_config["columns"].items():
        # Colonnes générées par PostgreSQL.
        if column_config.get("generation") == "identity":
            continue
        if column_config.get("default") is not None:
            continue

        source = column_config.get("source")
        if source == "execution_id":
            value = execution_id
        elif source == "source_row_number":
            value = row_number
        elif source == "geometry":
            value = json.dumps(
                geometry,
                ensure_ascii=False,
                separators=(",", ":"),
                default=lambda obj: float(obj) if isinstance(obj, Decimal) else obj,
            )
        elif isinstance(source, str) and source:
            raw_value = get_source_value(feature, source)
            value = convert_value(
                raw_value,
                column_name,
                column_config,
                row_number,
            )
        else:
            raise ValueError(
                f"Source absente ou invalide pour la colonne {column_name!r}."
            )

        values.append(value)

    return tuple(values)


# ============================================================
# SQL CONSTRUCTION
# ============================================================

def build_insert_query(
    bundle: ConfigBundle,
    layer_name: str,
) -> tuple[sql.Composed, list[str]]:
    layer_config = get_layer_config(bundle, layer_name)
    columns_config = layer_config["columns"]

    insert_columns = [
        name
        for name, definition in columns_config.items()
        if definition.get("generation") != "identity"
        and definition.get("default") is None
    ]

    if not insert_columns:
        raise ValueError(f"Aucune colonne à insérer pour {layer_name!r}.")

    placeholders = []
    for column_name in insert_columns:
        definition = columns_config[column_name]
        if definition.get("source") == "geometry":
            placeholders.append(
                sql.SQL("ST_SetSRID(ST_GeomFromGeoJSON(%s), {})").format(
                    sql.Literal(layer_config["source_srid"])
                )
            )
        else:
            placeholders.append(sql.Placeholder())

    query = sql.SQL("INSERT INTO {}.{} ({}) VALUES ({})").format(
        sql.Identifier(layer_config["schema"]),
        sql.Identifier(layer_config["table_name"]),
        sql.SQL(", ").join(sql.Identifier(name) for name in insert_columns),
        sql.SQL(", ").join(placeholders),
    )

    return query, insert_columns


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

    query = None
    if not dry_run:
        query, _ = build_insert_query(bundle, layer_name)

    if stats is None:
        stats = {}

    records_read = 0
    records_loaded = 0
    empty_geometry_count = 0
    batch: list[tuple[Any, ...]] = []

    logger.info("Début de lecture GeoJSON : %s", path)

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
                cursor.executemany(query, batch)
                records_loaded += len(batch)
                stats["records_loaded"] = records_loaded
                batch.clear()

                if records_loaded and records_loaded % 10000 == 0:
                    logger.info("%s lignes chargées.", records_loaded)

        if batch and not dry_run:
            cursor.executemany(query, batch)
            records_loaded += len(batch)
            stats["records_loaded"] = records_loaded
            batch.clear()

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


# ============================================================
# LOAD ORCHESTRATION
# ============================================================

def load_dataset(
    acquisition_id: uuid.UUID,
    department_code: str,
    layer_name: str,
    dry_run: bool = False,
) -> int:
    bundle = load_configuration()
    validate_loading_strategy(bundle)
    validate_scope(bundle, department_code)

    # Validation anticipée de la déclaration Dataset/Silver.
    layer_config = get_layer_config(bundle, layer_name)

    # Lecture des métadonnées Bronze selon les dimensions mutualisées.
    dataset = metadata.get_acquired_dataset(
        acquisition_id,
        resource_name=layer_name,
        country_code="FR",
        scope_type="department",
        scope_code=department_code,
    )

    validate_acquired_dataset(
        dataset=dataset,
        acquisition_id=acquisition_id,
        layer_name=layer_name,
        department_code=department_code,
        bundle=bundle,
        layer_config=layer_config,
    )

    # Vérification du contenu physique Bronze (SHA-256 et taille).
    path = validate_bronze_file(dataset)

    dataset_version_id = dataset["dataset_version_id"]
    acquisition_dataset_id = dataset["acquisition_dataset_id"]

    logger.info("Dataset : %s", layer_name)
    logger.info("Département : %s", department_code)
    logger.info("Acquisition : %s", acquisition_id)
    logger.info("Association acquisition/dataset : %s", acquisition_dataset_id)
    logger.info("Version du dataset : %s", dataset_version_id)
    logger.info("Périmètre : FR / department / %s", department_code)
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
        records_read, _ = process_geojson(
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
        return 0

    # --------------------------------------------------------
    # RÉSERVATION ATOMIQUE DE LA VERSION
    # --------------------------------------------------------
    claim = metadata.claim_dataset_execution(dataset)

    if not claim["claimed"]:
        logger.info(
            "Chargement ignoré : dataset_version_id=%s, statut=%s.",
            dataset_version_id,
            claim["status"],
        )
        return 0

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
                records_read, records_loaded = process_geojson(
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
        return 0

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


# ============================================================
# CLI
# ============================================================

def main() -> int:
    parser = argparse.ArgumentParser(
        description="Chargement Cadastre Bronze vers Silver (contrats V2)."
    )
    parser.add_argument(
        "--acquisition-id",
        required=True,
        help="Identifiant UUID de l'acquisition Bronze.",
    )
    parser.add_argument(
        "--department",
        default="34",
        help="Code département (doit être déclaré dans acquisition.yaml).",
    )
    parser.add_argument(
        "--layer",
        default="parcelles",
        help="Couche à charger (parcelles, communes, sections, etc.).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Valide le fichier sans écrire dans PostgreSQL.",
    )

    args = parser.parse_args()

    try:
        acquisition_id = uuid.UUID(args.acquisition_id)
    except ValueError:
        parser.error("--acquisition-id doit être un UUID valide.")

    return load_dataset(
        acquisition_id=acquisition_id,
        department_code=str(args.department),
        layer_name=args.layer,
        dry_run=args.dry_run,
    )


if __name__ == "__main__":
    sys.exit(main())
