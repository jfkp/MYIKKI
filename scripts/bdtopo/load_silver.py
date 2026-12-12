from __future__ import annotations

import argparse
import hashlib
import json
import logging
import sqlite3
import sys
import uuid
from pathlib import Path
from typing import Any, Iterator
import re
from psycopg import sql

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.common.config_loader import load_yaml
from scripts.common.database import get_connection
from scripts.common.paths import BDTOPO_ACQUISITION_CONFIG, BDTOPO_INGESTION_CONFIG
from scripts.common import metadata

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger("bdtopo.load_silver")


def load_configuration() -> dict[str, Any]:
    return load_yaml(BDTOPO_INGESTION_CONFIG)


def get_layer_config(config: dict[str, Any], layer_name: str) -> dict[str, Any]:
    try:
        layer = config["dataset"]["layers"][layer_name]
        silver = config["storage"]["silver"]
        table = silver["tables"][layer_name]
    except (KeyError, TypeError) as exc:
        raise ValueError(f"Couche ou table Silver non configurée : {layer_name}") from exc
    columns = table.get("columns")
    if not isinstance(columns, dict) or not columns:
        raise ValueError(f"Contrat de colonnes Silver absent pour {layer_name}")
    return {"layer": layer, "table": table, "silver": silver}


def calculate_file_metadata(path: Path) -> tuple[str, int]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size


def validate_bronze_file(dataset: dict[str, Any]) -> Path:
    path = Path(dataset.get("content_path") or dataset.get("storage_path") or "")
    if not path.is_file():
        raise FileNotFoundError(f"Objet Bronze introuvable : {path}")
    sha256, size = calculate_file_metadata(path)
    if sha256 != dataset.get("sha256"):
        raise ValueError(f"SHA-256 Bronze incorrect : {sha256} != {dataset.get('sha256')}")
    expected_size = dataset.get("file_size_bytes")
    if expected_size is not None and size != int(expected_size):
        raise ValueError(f"Taille Bronze incorrecte : {size} != {expected_size}")
    logger.info("Intégrité Bronze validée : %s (%s octets)", sha256, size)
    return path


def resolve_geopackage_path(
    acquisition_id: uuid.UUID,
    department: str,
    bronze_archive: Path,
    config: dict[str, Any],
) -> Path:
    """Retrouve le GeoPackage indiqué par le manifeste de l'acquisition.

    L'acquisition BD TOPO extrait un GeoPackage par département. On réutilise
    ce chemin au lieu de réextraire l'archive pour chaque couche.
    """
    acquisition_config = load_yaml(BDTOPO_ACQUISITION_CONFIG)
    acquisition_storage = acquisition_config["storage"]
    bronze_dir = Path(acquisition_storage["bronze_dir"])
    if not bronze_dir.is_absolute():
        bronze_dir = PROJECT_ROOT / bronze_dir
    manifest_path = bronze_dir / "acquisitions" / str(acquisition_id) / "manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(
            f"Manifeste d'acquisition introuvable : {manifest_path}. "
            "Le loader attend le manifeste produit par scripts.bdtopo.acquire."
        )
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    department_result = manifest.get("departments", {}).get(department)
    if not isinstance(department_result, dict):
        raise ValueError(f"Département {department} absent du manifeste {manifest_path}")
    if department_result.get("status") != "SUCCESS":
        raise ValueError(
            f"Acquisition du département {department} non SUCCESS : "
            f"{department_result.get('status')}"
        )
    archive_info = department_result.get("archive", {})
    manifest_sha = archive_info.get("sha256")
    if manifest_sha and manifest_sha != calculate_file_metadata(bronze_archive)[0]:
        raise ValueError("Le SHA-256 de l'archive ne correspond pas au manifeste départemental.")
    gpkg_info = department_result.get("geopackage", {})
    raw_path = gpkg_info.get("path")
    if not raw_path:
        raise ValueError(f"Chemin GeoPackage absent du manifeste pour le département {department}.")
    gpkg_path = Path(raw_path)
    if not gpkg_path.is_absolute():
        gpkg_path = PROJECT_ROOT / gpkg_path
    if not gpkg_path.is_file():
        raise FileNotFoundError(
            f"GeoPackage extrait introuvable : {gpkg_path}. "
            "Le loader ne réextrait pas silencieusement l'archive."
        )
    return gpkg_path



def load_acquisition_manifest(acquisition_id: uuid.UUID) -> dict[str, Any]:
    """Charge le manifeste d'acquisition BD TOPO associé à l'identifiant."""
    acquisition_config = load_yaml(BDTOPO_ACQUISITION_CONFIG)
    bronze_dir = Path(acquisition_config["storage"]["bronze_dir"])
    if not bronze_dir.is_absolute():
        bronze_dir = PROJECT_ROOT / bronze_dir
    manifest_path = bronze_dir / "acquisitions" / str(acquisition_id) / "manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Manifeste d'acquisition introuvable : {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(manifest.get("departments"), dict) or not manifest["departments"]:
        raise ValueError(f"Le manifeste ne contient aucun département : {manifest_path}")
    return manifest


def resolve_departments(
    acquisition_id: uuid.UUID,
    department: str | None = None,
    departments: list[str] | None = None,
    national: bool = False,
) -> list[str]:
    """Résout le périmètre à partir des départements réellement acquis."""
    manifest = load_acquisition_manifest(acquisition_id)
    available = manifest["departments"]

    if national:
        selected = sorted(available)
    elif departments:
        selected = [str(code).strip().upper() for code in departments]
    elif department:
        selected = [str(department).strip().upper()]
    else:
        raise ValueError("Préciser --department, --departments ou --national.")

    if len(selected) != len(set(selected)):
        raise ValueError(f"Départements dupliqués dans le périmètre : {selected}")
    missing = [code for code in selected if code not in available]
    if missing:
        raise ValueError(
            f"Départements absents du manifeste de l'acquisition {acquisition_id} : {missing}. "
            f"Départements disponibles : {sorted(available)}"
        )
    not_success = {
        code: available[code].get("status")
        for code in selected
        if available[code].get("status") != "SUCCESS"
    }
    if not_success:
        raise ValueError(
            "Chargement annulé : certains départements sélectionnés ne sont pas en SUCCESS "
            f"dans le manifeste : {not_success}"
        )
    return selected


def quote_sqlite_identifier(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def gpkg_wkb(geometry_blob: bytes | None, row_number: int) -> bytes | None:
    """Retire l'en-tête GeoPackage et retourne le WKB ISO/EWKB pour PostGIS."""
    if geometry_blob is None:
        return None
    if len(geometry_blob) < 8 or geometry_blob[:2] != b"GP":
        raise ValueError(f"En-tête de géométrie GeoPackage invalide à la ligne {row_number}.")
    flags = geometry_blob[3]
    envelope_code = (flags >> 1) & 0x07
    envelope_sizes = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}
    if envelope_code not in envelope_sizes:
        raise ValueError(
            f"Indicateur d'enveloppe GeoPackage inconnu ({envelope_code}) à la ligne {row_number}."
        )
    offset = 8 + envelope_sizes[envelope_code]
    if len(geometry_blob) <= offset:
        raise ValueError(f"WKB absent dans la géométrie GeoPackage à la ligne {row_number}.")
    return geometry_blob[offset:]


def convert_attribute(value: Any, column_name: str, column_config: dict[str, Any], row_number: int) -> Any:
    if value is None:
        if not column_config.get("nullable", True):
            raise ValueError(f"NULL interdit : ligne {row_number}, colonne {column_name}")
        return None
    target_type = str(column_config.get("type", "")).upper()
    if target_type == "BOOLEAN":
        if isinstance(value, bool):
            return value
        if value in (0, 1):
            return bool(value)
        raise ValueError(f"Booléen SQLite invalide ligne {row_number}, colonne {column_name}: {value!r}")
    if target_type in {"INTEGER", "BIGINT", "SMALLINT"}:
        number = int(value)
        if isinstance(value, float) and not value.is_integer():
            raise ValueError(f"Entier invalide ligne {row_number}, colonne {column_name}: {value!r}")
        return number
    if target_type in {"REAL", "DOUBLE PRECISION", "NUMERIC", "DECIMAL"}:
        return value
    # TEXT, VARCHAR, DATE, TIMESTAMP : conserver la représentation SQLite.
    # Psycopg/PostgreSQL convertit les chaînes ISO vers les types temporels.
    return value


def get_geometry_srid(geometry_config: dict) -> int:
    """
    Récupère le SRID depuis la propriété srid ou depuis le type PostGIS.
    """
    srid = geometry_config.get("srid")

    if srid is not None:
        return int(srid)

    geometry_type = geometry_config.get("type", "")

    match = re.search(
        r"geometry\s*\(\s*[^,]+\s*,\s*(\d+)\s*\)",
        geometry_type,
        re.IGNORECASE,
    )

    if match:
        return int(match.group(1))

    raise ValueError(
        f"SRID introuvable dans la configuration géométrique : "
        f"{geometry_config}"
    )

def build_insert_query(config: dict[str, Any], layer_name: str) -> tuple[sql.Composed, list[str]]:
    layer_cfg = get_layer_config(config, layer_name)
    schema = str(layer_cfg["silver"]["schema"])
    table = str(layer_cfg["table"]["table"])
    columns_cfg = layer_cfg["table"]["columns"]
    insert_columns = [
        name for name, definition in columns_cfg.items()
        if definition.get("generation") != "identity" and definition.get("default") is None
    ]
    placeholders = []
    for name in insert_columns:
        definition = columns_cfg[name]
        if definition.get("source") == "geometrie":
            srid = get_geometry_srid(layer_cfg["layer"]["geometry"])
            placeholders.append(sql.SQL("ST_GeomFromWKB(%s, {})").format(sql.Literal(srid)))
        else:
            placeholders.append(sql.Placeholder())
    query = sql.SQL("INSERT INTO {}.{} ({}) VALUES ({})").format(
        sql.Identifier(schema), sql.Identifier(table),
        sql.SQL(", ").join(sql.Identifier(name) for name in insert_columns),
        sql.SQL(", ").join(placeholders),
    )
    return query, insert_columns


def iter_gpkg_rows(
    gpkg_path: Path,
    layer_name: str,
    source_columns: list[str],
    batch_size: int,
) -> Iterator[list[tuple[Any, ...]]]:
    uri = f"file:{gpkg_path.as_posix()}?mode=ro"
    connection = sqlite3.connect(uri, uri=True)
    connection.row_factory = None
    try:
        table_info = connection.execute(
            f"PRAGMA table_info({quote_sqlite_identifier(layer_name)})"
        ).fetchall()
        if not table_info:
            available = [row[0] for row in connection.execute(
                "SELECT table_name FROM gpkg_contents ORDER BY table_name"
            ).fetchall()]
            raise ValueError(
                f"Couche {layer_name!r} absente du GeoPackage. Couches disponibles : {available}"
            )
        actual_columns = {row[1] for row in table_info}
        missing = sorted(set(source_columns) - actual_columns)
        if missing:
            raise ValueError(f"Colonnes source absentes de {layer_name} : {missing}")
        select_sql = (
            f"SELECT {', '.join(quote_sqlite_identifier(c) for c in source_columns)} "
            f"FROM {quote_sqlite_identifier(layer_name)} ORDER BY {quote_sqlite_identifier('fid')}"
        )
        cursor = connection.execute(select_sql)
        while True:
            rows = cursor.fetchmany(batch_size)
            if not rows:
                break
            yield rows
    finally:
        connection.close()


def process_geopackage_layer(
    gpkg_path: Path,
    config: dict[str, Any],
    layer_name: str,
    execution_id: uuid.UUID | None,
    cursor: Any = None,
    dry_run: bool = False,
) -> tuple[int, int]:
    layer_cfg = get_layer_config(config, layer_name)
    columns_cfg = layer_cfg["table"]["columns"]
    batch_size = int(layer_cfg["silver"].get("batch_size") or 1000)
    if batch_size <= 0:
        raise ValueError("storage.silver.batch_size doit être positif.")
    if not dry_run and (execution_id is None or cursor is None):
        raise ValueError("execution_id et curseur PostgreSQL obligatoires hors dry-run.")

    # Toutes les colonnes source sont sélectionnées une seule fois, en suivant
    # le mapping YAML. Les colonnes de contrôle sont générées par le loader.
    source_columns: list[str] = []
    for definition in columns_cfg.values():
        if definition.get("generation") == "identity" or definition.get("default") is not None:
            continue
        source = definition.get("source")
        if source in {"execution_id", "source_row_number"}:
            continue
        if source == "geometrie":
            source = str(config["source"].get("geometry_column", "geometrie"))
        if not source:
            raise ValueError(f"Mapping source absent dans le contrat de colonne : {definition}")
        if source not in source_columns:
            source_columns.append(source)

    # fid est requis pour la traçabilité source_fid même si son mapping est distinct.
    if "fid" not in source_columns:
        source_columns.insert(0, "fid")

    query = None
    insert_columns: list[str] = []
    if not dry_run:
        query, insert_columns = build_insert_query(config, layer_name)

    records_read = 0
    records_loaded = 0
    batch: list[tuple[Any, ...]] = []
    logger.info("Lecture GeoPackage : %s | couche=%s", gpkg_path, layer_name)

    for source_batch in iter_gpkg_rows(gpkg_path, layer_name, source_columns, batch_size):
        for raw_row in source_batch:
            records_read += 1
            row = dict(zip(source_columns, raw_row))
            values: list[Any] = []
            for target_column, definition in columns_cfg.items():
                if definition.get("generation") == "identity" or definition.get("default") is not None:
                    continue
                source = definition.get("source")
                if source == "execution_id":
                    value = execution_id
                elif source == "source_row_number":
                    value = records_read
                elif source == "geometrie":
                    raw_geometry = row.get(str(config["source"].get("geometry_column", "geometrie")))
                    value = gpkg_wkb(raw_geometry, records_read)
                else:
                    value = convert_attribute(row.get(source), target_column, definition, records_read)
                values.append(value)
            if not dry_run:
                batch.append(tuple(values))
                if len(batch) >= batch_size:
                    cursor.executemany(query, batch)
                    records_loaded += len(batch)
                    batch.clear()
                    if records_loaded and records_loaded % 10000 == 0:
                        logger.info("%s lignes chargées pour %s", records_loaded, layer_name)

    if batch and not dry_run:
        cursor.executemany(query, batch)
        records_loaded += len(batch)

    if dry_run:
        logger.info("DRY-RUN : %s lignes contrôlées pour %s ; aucune écriture.", records_read, layer_name)
    elif records_read != records_loaded:
        raise RuntimeError(f"Incohérence {layer_name}: {records_read} lues, {records_loaded} chargées.")
    else:
        logger.info("Couche %s chargée : %s lignes.", layer_name, records_loaded)
    return records_read, records_loaded


def load_dataset(
    acquisition_id: uuid.UUID,
    department_code: str,
    layer_name: str,
    dry_run: bool = False,
) -> int:
    config = load_configuration()
    get_layer_config(config, layer_name)
    department_code = str(department_code).strip().upper()
    dataset = metadata.get_acquired_dataset(
        acquisition_id,
        resource_name=layer_name,
        country_code=str(config.get("scope", {}).get("country_code", "FR")),
        scope_type="department",
        scope_code=department_code,
    )
    if dataset.get("resource_name") != layer_name:
        raise RuntimeError("La ressource retournée ne correspond pas à la couche demandée.")
    if dataset.get("scope_type") != "department" or dataset.get("scope_code") != department_code:
        raise RuntimeError("Le périmètre retourné ne correspond pas au département demandé.")
    if dataset.get("file_format") != "gpkg":
        raise ValueError(f"Format source inattendu : {dataset.get('file_format')!r} (gpkg attendu).")

    bronze_archive = validate_bronze_file(dataset)
    gpkg_path = resolve_geopackage_path(acquisition_id, department_code, bronze_archive, config)
    history = metadata.get_dataset_load_status(dataset["dataset_version_id"])
    logger.info(
        "Dataset=%s | département=%s | acquisition=%s | version=%s | historique=%s",
        layer_name, department_code, acquisition_id, dataset["dataset_version_id"], history["status"],
    )
    logger.info("Archive Bronze : %s", bronze_archive)
    logger.info("GeoPackage : %s", gpkg_path)

    if dry_run:
        records_read, _ = process_geopackage_layer(
            gpkg_path, config, layer_name, execution_id=None, dry_run=True
        )
        logger.info("DRY-RUN terminé : %s lignes contrôlées ; aucune écriture PostgreSQL.", records_read)
        return 0

    claim = metadata.claim_dataset_execution(dataset)
    if not claim["claimed"]:
        logger.info("Chargement ignoré : version=%s, statut=%s", dataset["dataset_version_id"], claim["status"])
        return 0
    execution_id = claim["execution_id"]
    if execution_id is None:
        raise RuntimeError("Réservation acquise sans execution_id.")

    records_read = 0
    records_loaded = 0
    try:
        with get_connection() as connection:
            with connection.cursor() as cursor:
                records_read, records_loaded = process_geopackage_layer(
                    gpkg_path, config, layer_name, execution_id, cursor, dry_run=False
                )
            metadata.complete_execution(execution_id, records_read, records_loaded, connection=connection)
        logger.info(
            "CHARGEMENT SILVER TERMINÉ | execution_id=%s | couche=%s | lus=%s | chargés=%s",
            execution_id, layer_name, records_read, records_loaded,
        )
        return 0
    except Exception as exc:
        logger.exception("Échec du chargement Silver %s/%s.", department_code, layer_name)
        try:
            metadata.fail_execution(execution_id, records_read, 0, str(exc)[:4000])
        except Exception:
            logger.exception("Impossible de clôturer l'exécution en FAILED.")
        return 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Chargement BD TOPO Bronze vers Silver")
    parser.add_argument("--acquisition-id", required=True, help="Identifiant de l'acquisition Bronze")
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--department", help="Un code département, par exemple 34")
    scope.add_argument(
        "--departments", nargs="+", help="Plusieurs codes départements, par exemple 34 30 31"
    )
    scope.add_argument(
        "--national", action="store_true",
        help="Tous les départements SUCCESS présents dans le manifeste d'acquisition"
    )
    parser.add_argument(
        "--layer", action="append", default=None,
        help=(
            "Couche BD TOPO à charger ; option répétable pour plusieurs couches. "
            "Si omise, toutes les couches déclarées dans ingestion.yaml sont sélectionnées."
        ),
    )
    parser.add_argument("--dry-run", action="store_true", help="Contrôle sans écriture PostgreSQL")
    args = parser.parse_args()

    try:
        acquisition_id = uuid.UUID(args.acquisition_id)
    except ValueError as exc:
        parser.error(f"--acquisition-id invalide : {exc}")

    try:
        selected_departments = resolve_departments(
            acquisition_id,
            department=args.department,
            departments=args.departments,
            national=args.national,
        )
        config = load_configuration()
        configured_layers = config.get("dataset", {}).get("layers", {})
        if not isinstance(configured_layers, dict) or not configured_layers:
            raise ValueError("Aucune couche BD TOPO n'est déclarée dans ingestion.yaml.")

        # Sans --layer, charger toutes les couches configurées (ex. les 56 couches).
        # Avec --layer, conserver le comportement de sélection explicite.
        requested_layers = args.layer if args.layer else list(configured_layers.keys())
        selected_layers = list(dict.fromkeys(requested_layers))
        for layer_name in selected_layers:
            get_layer_config(config, layer_name)
    except (ValueError, FileNotFoundError, KeyError) as exc:
        logger.error("Paramétrage du chargement invalide : %s", exc)
        return 2

    scope_label = "national" if args.national else (
        "multi-départements" if args.departments else "département"
    )
    layer_selection = "toutes les couches configurées" if not args.layer else "sélection explicite"
    logger.info(
        "Périmètre %s | départements=%s | nombre_couches=%s | sélection=%s | couches=%s | dry_run=%s",
        scope_label, selected_departments, len(selected_layers), layer_selection,
        selected_layers, args.dry_run,
    )

    failures: list[tuple[str, str, int]] = []
    successes = 0
    for department_code in selected_departments:
        for layer_name in selected_layers:
            logger.info("=" * 72)
            logger.info("Chargement demandé | département=%s | couche=%s", department_code, layer_name)
            try:
                result = load_dataset(
                    acquisition_id, department_code, layer_name, dry_run=args.dry_run
                )
            except Exception:
                logger.exception(
                    "Erreur de préparation | département=%s | couche=%s",
                    department_code, layer_name,
                )
                result = 1
            if result == 0:
                successes += 1
            else:
                failures.append((department_code, layer_name, result))

    logger.info(
        "BILAN | couples département/couche traités=%s | sans erreur=%s | en erreur=%s",
        successes + len(failures), successes, len(failures),
    )
    if failures:
        for department_code, layer_name, result in failures:
            logger.error("ÉCHEC | département=%s | couche=%s | code=%s", department_code, layer_name, result)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
