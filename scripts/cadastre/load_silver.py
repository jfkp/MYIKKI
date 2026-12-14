
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import logging
import sys
import uuid

from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

import ijson
from psycopg import sql

# Compatibilité avec :
# python -m scripts.cadastre.load_silver
PROJECT_ROOT = Path(__file__).resolve().parents[2]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.common.ingestion_contract import (
    IngestionContract,
    load_ingestion_contract,
)
from scripts.common.database import get_connection
from scripts.common.paths import CADASTRE_INGESTION_CONFIG
from scripts.cadastre import metadata


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    stream=sys.stdout,
)

logger = logging.getLogger("cadastre-silver-loader")


# ==================================================
# CONFIGURATION
# ==================================================

def load_configuration() -> IngestionContract:
    """Charge le contrat Cadastre via l’adaptateur commun."""
    return load_ingestion_contract(CADASTRE_INGESTION_CONFIG)


def get_layer_config(
    config: IngestionContract,
    layer_name: str,
) -> dict[str, Any]:
    """Retourne les déclarations source et Silver d’une couche Cadastre."""
    try:
        layer = config.layers[layer_name]
        silver = config.silver
        table = config.silver_tables[layer_name]

    except (KeyError, TypeError) as exc:
        raise ValueError(
            f"Couche ou table Silver non configurée : {layer_name}"
        ) from exc

    if not isinstance(table.get("columns"), dict):
        raise ValueError(
            f"Configuration des colonnes absente pour {layer_name}"
        )

    return {
        "layer": layer,
        "table": table,
        "silver": silver,
    }


# ==================================================
# BRONZE INTEGRITY
# ==================================================

def calculate_file_metadata(
    path: Path,
) -> tuple[str, int]:

    digest = hashlib.sha256()
    size = 0

    with path.open("rb") as file:
        while chunk := file.read(1024 * 1024):
            digest.update(chunk)
            size += len(chunk)

    return digest.hexdigest(), size


def validate_bronze_file(
    dataset: dict[str, Any],
) -> Path:

    path = Path(dataset["content_path"])

    if not path.is_file():
        raise FileNotFoundError(
            f"Objet Bronze introuvable : {path}"
        )

    sha256, size = calculate_file_metadata(path)

    if sha256 != dataset["sha256"]:
        raise ValueError(
            "SHA-256 incorrect : "
            f"{sha256} != {dataset['sha256']}"
        )

    if size != dataset["file_size_bytes"]:
        raise ValueError(
            "Taille incorrecte : "
            f"{size} != {dataset['file_size_bytes']}"
        )

    logger.info("Intégrité de l'objet Bronze validée.")

    return path


# ==================================================
# SOURCE VALUE EXTRACTION
# ==================================================

def get_source_value(
    feature: dict[str, Any],
    source: str,
) -> Any:

    if source == "geometry":
        return feature.get("geometry")

    current: Any = feature

    for part in source.split("."):
        if not isinstance(current, dict):
            return None

        current = current.get(part)

    return current


# ==================================================
# VALUE CONVERSION
# ==================================================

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
            f"Valeur NULL interdite : "
            f"ligne {row_number}, colonne {column_name}"
        )

    column_type = column_config["type"].upper()

    if column_type.startswith("VARCHAR"):
        result = str(value)

        if "(" in column_type:
            max_length = int(
                column_type.split("(")[1].split(")")[0]
            )

            if len(result) > max_length:
                raise ValueError(
                    f"Valeur trop longue : ligne {row_number}, "
                    f"colonne {column_name}, longueur {len(result)}, "
                    f"maximum {max_length}"
                )

        return result

    if column_type == "INTEGER":
        number = Decimal(str(value))

        if number != number.to_integral_value():
            raise ValueError(
                f"Entier invalide : ligne {row_number}, "
                f"colonne {column_name} : {value}"
            )

        return int(number)

    if column_type == "BOOLEAN":
        if isinstance(value, bool):
            return value

        raise ValueError(
            f"Booléen invalide : ligne {row_number}, "
            f"colonne {column_name} : {value}"
        )

    if column_type == "DATE":
        try:
            return date.fromisoformat(str(value))
        except ValueError as exc:
            raise ValueError(
                f"Date invalide : ligne {row_number}, "
                f"colonne {column_name} : {value}"
            ) from exc

    raise ValueError(
        f"Type non géré : {column_type}, "
        f"colonne {column_name}"
    )


# ==================================================
# FEATURE CONVERSION
# ==================================================


def convert_feature(
    feature: dict[str, Any],
    columns: dict[str, Any],
    execution_id: uuid.UUID | None,
    row_number: int,
    expected_geometry_type: str | list[str],
) -> tuple[Any, ...]:

    geometry = feature.get("geometry")

    if not isinstance(geometry, dict):
        raise ValueError(
            f"Géométrie absente ou invalide à la ligne {row_number}"
        )

    geometry_type = geometry.get("type")

    # Un type unique ou une liste de types autorisés.
    if isinstance(expected_geometry_type, str):
        allowed_geometry_types = [expected_geometry_type]

    elif (
        isinstance(expected_geometry_type, list)
        and expected_geometry_type
        and all(
            isinstance(item, str) and item
            for item in expected_geometry_type
        )
    ):
        allowed_geometry_types = expected_geometry_type

    else:
        raise ValueError(
            "Configuration de géométrie invalide : "
            f"{expected_geometry_type!r}"
        )

    if geometry_type not in allowed_geometry_types:
        raise ValueError(
            f"Type géométrique inattendu à la ligne {row_number} : "
            f"{geometry_type!r} "
            f"(attendu : {', '.join(allowed_geometry_types)})"
        )

    if not isinstance(geometry.get("coordinates"), list):
        raise ValueError(
            f"Coordonnées absentes ou invalides à la ligne {row_number}"
        )

    values = []

    for column_name, column_config in columns.items():

        # Colonnes gérées par PostgreSQL.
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
                default=lambda obj: (
                    float(obj) if isinstance(obj, Decimal) else obj
                ),
            )

        elif source:
            raw_value = get_source_value(feature, source)

            value = convert_value(
                raw_value,
                column_name,
                column_config,
                row_number,
            )

        else:
            raise ValueError(
                f"Source absente pour la colonne {column_name}"
            )

        values.append(value)

    return tuple(values)

# ==================================================
# SQL CONSTRUCTION
# ==================================================

def build_insert_query(
    config: IngestionContract,
    layer_name: str,
) -> tuple[sql.Composed, list[str]]:

    layer_config = get_layer_config(config, layer_name)

    schema = layer_config["silver"]["schema"]
    table = layer_config["table"]["table"]
    columns_config = layer_config["table"]["columns"]

    insert_columns = [
        name
        for name, definition in columns_config.items()
        if definition.get("generation") != "identity"
        and definition.get("default") is None
    ]

    placeholders = []

    for column in insert_columns:

        if columns_config[column].get("source") == "geometry":
            placeholders.append(
                sql.SQL(
                    "ST_SetSRID(ST_GeomFromGeoJSON(%s), 4326)"
                )
            )
        else:
            placeholders.append(sql.Placeholder())

    query = sql.SQL(
        "INSERT INTO {}.{} ({}) VALUES ({})"
    ).format(
        sql.Identifier(schema),
        sql.Identifier(table),
        sql.SQL(", ").join(
            sql.Identifier(column)
            for column in insert_columns
        ),
        sql.SQL(", ").join(placeholders),
    )

    return query, insert_columns


# ==================================================
# GEOJSON STREAMING
# ==================================================

def process_geojson(
    path: Path,
    config: IngestionContract,
    layer_name: str,
    execution_id: uuid.UUID | None,
    cursor: Any = None,
    dry_run: bool = False,
    stats: dict[str, int] | None = None,
) -> tuple[int, int]:

    layer_config = get_layer_config(config, layer_name)
    columns = layer_config["table"]["columns"]

    batch_size = int(
        layer_config["silver"].get("batch_size", 1000)
    )

    if batch_size <= 0:
        raise ValueError("batch_size doit être positif.")

    if not dry_run:
        if execution_id is None:
            raise ValueError("execution_id obligatoire.")

        if cursor is None:
            raise ValueError("Un curseur PostgreSQL est obligatoire.")

    query = None

    if not dry_run:
        query, _ = build_insert_query(config, layer_name)

    records_read = 0
    records_loaded = 0

    if stats is None:
        stats = {}

    batch = []

    logger.info("Début de lecture : %s", path)

    with gzip.open(path, "rb") as source:

        for feature in ijson.items(source, "features.item"):

            records_read += 1
            stats["records_read"] = records_read

            if not isinstance(feature, dict):
                raise ValueError(
                    f"Feature GeoJSON invalide à la ligne {records_read}"
                )

            converted_row = convert_feature(
                feature=feature,
                columns=columns,
                execution_id=execution_id,
                row_number=records_read,
                expected_geometry_type=layer_config["layer"]["geometry"]["type"],
            )

            if dry_run:
                continue

            batch.append(converted_row)

            if len(batch) >= batch_size:

                cursor.executemany(query, batch)

                records_loaded += len(batch)
                stats["records_loaded"] = records_loaded

                batch.clear()

                if records_loaded % 10000 == 0:
                    logger.info(
                        "%s lignes chargées.",
                        records_loaded,
                    )

        if batch and not dry_run:

            cursor.executemany(query, batch)

            records_loaded += len(batch)
            stats["records_loaded"] = records_loaded

            batch.clear()

    if dry_run:
        logger.info(
            "DRY-RUN : %s features contrôlées.",
            records_read,
        )

    else:
        if records_read != records_loaded:
            raise RuntimeError(
                f"Incohérence : {records_read} lues, "
                f"{records_loaded} chargées."
            )

        logger.info(
            "Chargement terminé : %s lignes.",
            records_loaded,
        )

    return records_read, records_loaded


# ==================================================
# LOAD ORCHESTRATION
# ==================================================

def load_dataset(
    acquisition_id: uuid.UUID,
    department_code: str,
    layer_name: str,
    dry_run: bool = False,
) -> int:

    config = load_configuration()

    # Vérification de la configuration de la couche.
    get_layer_config(config, layer_name)

    # Récupération des métadonnées et contrôle de cohérence Bronze.
    # dataset_version_id provient directement de cette association.
    # Adaptateur Cadastre -> modèle commun de métadonnées.
    # Le stockage PostgreSQL ne connaît plus department_code/layer_name :
    # il utilise resource_name/country_code/scope_type/scope_code.
    dataset = metadata.get_acquired_dataset(
        acquisition_id,
        resource_name=layer_name,
        country_code="FR",
        scope_type="department",
        scope_code=department_code,
    )

    dataset_version_id = dataset["dataset_version_id"]
    acquisition_dataset_id = dataset["acquisition_dataset_id"]

    if dataset["resource_name"] != layer_name:
        raise RuntimeError("La ressource retournée ne correspond pas à la couche demandée.")
    if dataset["country_code"] != "FR":
        raise RuntimeError("Le pays du dataset Cadastre doit être FR.")
    if dataset["scope_type"] != "department" or dataset["scope_code"] != department_code:
        raise RuntimeError("Le périmètre retourné ne correspond pas au département demandé.")

    # Vérification du contenu physique Bronze (SHA-256 et taille).
    path = validate_bronze_file(dataset)

    logger.info("Dataset : %s", layer_name)
    logger.info("Département : %s", department_code)
    logger.info("Acquisition : %s", acquisition_id)
    logger.info("Association acquisition/dataset : %s", acquisition_dataset_id)
    logger.info("Version du dataset : %s", dataset_version_id)
    logger.info("Périmètre : FR / department / %s", department_code)
    logger.info("Ressource : %s", layer_name)
    logger.info("Fichier : %s", path)

    # Consultation non bloquante et en lecture seule de l'historique.
    history = metadata.get_dataset_load_status(dataset_version_id)
    logger.info("État actuel du chargement Silver : %s", history["status"])

    # --------------------------------------------------
    # DRY RUN : contrôle complet du GeoJSON, sans écriture
    # --------------------------------------------------

    if dry_run:
        stats = {
            "records_read": 0,
            "records_loaded": 0,
        }

        records_read, _ = process_geojson(
            path=path,
            config=config,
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

    # --------------------------------------------------
    # RESERVATION ATOMIQUE DE LA VERSION
    # --------------------------------------------------

    # Cette réservation est l'autorité en cas de concurrence.
    # Elle recontrôle l'historique sous verrou dataset_version.
    claim = metadata.claim_dataset_execution(dataset)

    if not claim["claimed"]:
        logger.info(
            "Chargement ignoré : dataset_version_id=%s, statut=%s",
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
        "Dataset réservé : dataset_version_id=%s, execution_id=%s",
        dataset_version_id,
        execution_id,
    )

    stats = {
        "records_read": 0,
        "records_loaded": 0,
    }

    try:
        # Les insertions Silver et le passage de l'exécution à SUCCESS
        # appartiennent à la même transaction PostgreSQL.
        with get_connection() as connection:
            with connection.cursor() as cursor:
                records_read, records_loaded = process_geojson(
                    path=path,
                    config=config,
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

            # Important : appeler complete_execution AVANT la sortie du
            # contexte de connexion, donc avant le commit de la transaction.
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

        # À ce stade, la transaction contenant les insertions a été
        # annulée (ou son commit a échoué). Aucune ligne de ce chargement
        # ne doit être comptabilisée comme persistée.
        try:
            metadata.fail_execution(
                execution_id,
                stats.get("records_read", 0),
                0,
                str(exc),
            )
        except Exception:
            logger.exception(
                "Impossible de clôturer l'exécution en FAILED."
            )

        return 1


# ==================================================
# CLI
# ==================================================

def main() -> int:

    parser = argparse.ArgumentParser(
        description="Chargement Cadastre Bronze vers Silver"
    )

    parser.add_argument(
        "--acquisition-id",
        required=True,
        help="Identifiant de l'acquisition Bronze",
    )

    parser.add_argument(
        "--department",
        default="34",
    )

    parser.add_argument(
        "--layer",
        default="parcelles",
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Contrôle le fichier sans écrire dans PostgreSQL",
    )

    args = parser.parse_args()

    return load_dataset(
        acquisition_id=uuid.UUID(args.acquisition_id),
        department_code=args.department,
        layer_name=args.layer,
        dry_run=args.dry_run,
    )


if __name__ == "__main__":
    sys.exit(main())
