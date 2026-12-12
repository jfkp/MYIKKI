from __future__ import annotations

import csv
import gzip
import logging
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, MutableMapping
from uuid import UUID

from psycopg import sql

from scripts.ban.config import load_ban_configuration
from scripts.common.content_store import calculate_sha256

logger = logging.getLogger("ban-normalization")

SUPPORTED_TYPES = {"text", "numeric", "integer"}


def load_configuration() -> dict[str, Any]:
    """Charge la vue fusionnée des configurations acquisition et ingestion."""
    return load_ban_configuration()


def get_source_schema(config: dict[str, Any]) -> list[dict[str, str]]:
    """Récupère et valide l'unique schéma CSV défini dans acquisition.yaml."""
    try:
        columns = config["source"]["csv_schema"]["columns"]
    except (KeyError, TypeError) as exc:
        raise ValueError("Configuration source.csv_schema.columns absente.") from exc

    if not isinstance(columns, list) or not columns:
        raise ValueError("source.csv_schema.columns doit être une liste non vide.")

    names: list[str] = []
    for column in columns:
        if not isinstance(column, dict):
            raise ValueError("Chaque colonne du schéma CSV doit être un objet YAML.")
        name = column.get("name")
        column_type = column.get("type")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Chaque colonne doit posséder un nom non vide.")
        if column_type not in SUPPORTED_TYPES:
            raise ValueError(
                f"Type non supporté pour '{name}' : {column_type!r}. "
                f"Types autorisés : {sorted(SUPPORTED_TYPES)}"
            )
        names.append(name)

    if len(names) != len(set(names)):
        raise ValueError("Le schéma CSV contient des noms de colonnes dupliqués.")

    silver_columns = config["storage"]["silver"].get("columns", {})
    silver_sources = {
        column.get("source")
        for column in silver_columns.values()
        if isinstance(column, dict) and column.get("source")
    }
    missing = sorted(set(names) - silver_sources)
    if missing:
        raise ValueError(
            "Colonnes CSV non mappées dans storage.silver.columns : "
            + ", ".join(missing)
        )
    return columns


def validate_csv_header(
    fieldnames: list[str] | None,
    schema: list[dict[str, str]],
) -> None:
    """Vérifie les noms, l'unicité et l'ordre des colonnes CSV."""
    if not fieldnames:
        raise ValueError("Le fichier CSV ne contient pas d'en-tête.")

    expected = [column["name"] for column in schema]
    if len(fieldnames) != len(set(fieldnames)):
        raise ValueError("Le fichier CSV contient des noms de colonnes dupliqués.")
    if fieldnames != expected:
        missing = sorted(set(expected) - set(fieldnames))
        unexpected = sorted(set(fieldnames) - set(expected))
        raise ValueError(
            "En-tête CSV incompatible avec acquisition.yaml. "
            f"Colonnes manquantes : {missing}. "
            f"Colonnes inattendues : {unexpected}. "
            f"Ordre attendu : {expected}. Ordre reçu : {fieldnames}."
        )


def validate_gzip(source_file: Path) -> None:
    """Lit intégralement le flux GZIP pour détecter les corruptions."""
    with gzip.open(source_file, "rb") as stream:
        while stream.read(1024 * 1024):
            pass


def calculate_file_metadata(source_file: Path) -> tuple[str, int]:
    """Retourne le SHA-256 et la taille compressée du fichier."""
    return calculate_sha256(source_file), source_file.stat().st_size


def validate_source_file(
    source_file: Path,
    dataset: dict[str, Any],
    config: dict[str, Any],
    schema: list[dict[str, str]],
    *,
    verify_hash: bool = True,
    verify_gzip: bool = True,
    verify_header: bool = True,
) -> None:
    """Vérifie le fichier physique par rapport aux métadonnées Bronze."""
    if not source_file.is_file():
        raise FileNotFoundError(f"Fichier Content Store introuvable : {source_file}")

    actual_size = source_file.stat().st_size
    expected_size = int(dataset["file_size_bytes"])
    if actual_size != expected_size:
        raise ValueError(
            f"Taille physique différente des métadonnées : {actual_size} != {expected_size}"
        )

    if verify_hash:
        actual_hash, _ = calculate_file_metadata(source_file)
        expected_hash = dataset["sha256"]
        if actual_hash != expected_hash:
            raise ValueError(
                f"SHA-256 physique différent des métadonnées : {actual_hash} != {expected_hash}"
            )

    source_config = config["source"]
    if source_config.get("compression", "gzip").lower() != "gzip":
        raise ValueError(
            f"Compression BAN non supportée : {source_config.get('compression')}"
        )

    if verify_gzip:
        validate_gzip(source_file)

    if verify_header:
        encoding = source_config.get("encoding", "utf-8")
        delimiter = source_config.get("delimiter", ";")
        with gzip.open(source_file, mode="rt", encoding=encoding, newline="") as stream:
            reader = csv.DictReader(stream, delimiter=delimiter)
            validate_csv_header(reader.fieldnames, schema)


def convert_value(
    value: str | None,
    column_name: str,
    column_type: str,
    row_number: int,
) -> Any:
    """Convertit une valeur CSV selon son type déclaré dans acquisition.yaml."""
    if value is None or value == "":
        return None
    if column_type == "text":
        return value
    if column_type == "numeric":
        try:
            return Decimal(value)
        except InvalidOperation as exc:
            raise ValueError(
                f"Valeur numérique invalide à la ligne {row_number}, "
                f"colonne '{column_name}' : {value}"
            ) from exc
    if column_type == "integer":
        try:
            return int(value)
        except ValueError as exc:
            raise ValueError(
                f"Valeur entière invalide à la ligne {row_number}, "
                f"colonne '{column_name}' : {value}"
            ) from exc
    raise ValueError(f"Type non géré : {column_type}")


def convert_row(
    row: dict[str, str | None],
    schema: list[dict[str, str]],
    execution_id: UUID,
    row_number: int,
) -> tuple[Any, ...]:
    """Convertit une ligne source en tuple prêt à être inséré dans Silver."""
    values: list[Any] = [execution_id, row_number]
    for column in schema:
        name = column["name"]
        values.append(
            convert_value(
                value=row.get(name),
                column_name=name,
                column_type=column["type"],
                row_number=row_number,
            )
        )
    return tuple(values)


def build_insert_query(
    config: dict[str, Any],
    schema: list[dict[str, str]],
) -> sql.Composed:
    """Construit un INSERT ciblant la table Silver configurée."""
    silver_config = config["storage"]["silver"]
    insert_columns = [
        "execution_id",
        "source_row_number",
        *[column["name"] for column in schema],
    ]
    placeholders = sql.SQL(", ").join(sql.Placeholder() for _ in insert_columns)
    columns = sql.SQL(", ").join(sql.Identifier(column) for column in insert_columns)
    return sql.SQL("INSERT INTO {}.{} ({}) VALUES ({})").format(
        sql.Identifier(silver_config["schema"]),
        sql.Identifier(silver_config["table"]),
        columns,
        placeholders,
    )


def load_silver(
    connection: Any,
    config: dict[str, Any],
    source_file: Path,
    execution_id: UUID,
    schema: list[dict[str, str]],
    *,
    progress: MutableMapping[str, int] | None = None,
) -> tuple[int, int]:
    """Insère une ressource BAN dans Silver par lots.

    La fonction ne démarre ni ne valide la transaction. L'orchestrateur
    encadre l'ensemble du chargement et l'appel à complete_execution dans
    une transaction unique.
    """
    source_config = config["source"]
    silver_config = config["storage"]["silver"]
    delimiter = source_config.get("delimiter", ";")
    encoding = source_config.get("encoding", "utf-8")
    batch_size = int(silver_config.get("batch_size", 1000))
    if batch_size <= 0:
        raise ValueError("storage.silver.batch_size doit être supérieur à zéro.")

    insert_query = build_insert_query(config, schema)
    records_read = 0
    records_loaded = 0
    batch: list[tuple[Any, ...]] = []

    if progress is not None:
        progress["records_read"] = 0
        progress["records_loaded"] = 0

    logger.info("Début du chargement Silver : %s", source_file)
    with gzip.open(source_file, mode="rt", encoding=encoding, newline="") as stream:
        reader = csv.DictReader(stream, delimiter=delimiter)
        validate_csv_header(reader.fieldnames, schema)

        with connection.cursor() as cursor:
            for row_number, row in enumerate(reader, start=1):
                records_read += 1
                if progress is not None:
                    progress["records_read"] = records_read

                if None in row:
                    raise ValueError(
                        f"Nombre de champs supérieur à l'en-tête à la ligne CSV {row_number + 1}."
                    )

                missing_values = [
                    column["name"]
                    for column in schema
                    if row.get(column["name"]) is None
                ]
                if missing_values:
                    raise ValueError(
                        f"Champs absents à la ligne CSV {row_number + 1} : {missing_values}"
                    )

                batch.append(convert_row(row, schema, execution_id, row_number))
                if len(batch) >= batch_size:
                    cursor.executemany(insert_query, batch)
                    records_loaded += len(batch)
                    batch.clear()
                    if progress is not None:
                        progress["records_loaded"] = records_loaded
                    if records_loaded and records_loaded % 10000 == 0:
                        logger.info("Lignes chargées (transaction en cours) : %s", records_loaded)

            if batch:
                cursor.executemany(insert_query, batch)
                records_loaded += len(batch)
                batch.clear()
                if progress is not None:
                    progress["records_loaded"] = records_loaded

    if records_read != records_loaded:
        raise RuntimeError(
            f"Incohérence entre lignes lues ({records_read}) et chargées ({records_loaded})."
        )

    logger.info("Chargement Silver préparé : %s lignes.", records_loaded)
    return records_read, records_loaded
