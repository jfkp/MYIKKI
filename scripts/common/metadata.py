from __future__ import annotations

import logging
import re
from contextlib import nullcontext
import uuid
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from scripts.common.database import get_connection

logger = logging.getLogger(__name__)

DEFAULT_STALE_EXECUTION_TIMEOUT_SECONDS = 900

def _connection_context(connection: Any | None = None):
    """Réutilise une transaction existante ou ouvre une connexion autonome."""
    return nullcontext(connection) if connection is not None else get_connection()

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def _validate_sha256(value: str, field_name: str = "sha256") -> str:
    """Valide un SHA-256 hexadécimal canonique (64 caractères minuscules)."""
    if not isinstance(value, str) or not _SHA256_RE.fullmatch(value):
        raise ValueError(f"{field_name} doit contenir 64 caractères hexadécimaux minuscules")
    return value


def _normalize_country_code(country_code: str) -> str:
    """Valide et normalise un code pays ISO alpha-2."""
    if not isinstance(country_code, str):
        raise ValueError("country_code doit être une chaîne ISO alpha-2")
    normalized = country_code.strip().upper()
    if not re.fullmatch(r"[A-Z]{2}", normalized):
        raise ValueError("country_code doit être un code ISO alpha-2")
    return normalized


def _validate_scope(
    resource_name: str,
    country_code: str,
    scope_type: str,
    scope_code: str,
) -> tuple[str, str, str, str]:
    """Valide les dimensions génériques d'une ressource territoriale."""
    values = {
        "resource_name": resource_name,
        "scope_type": scope_type,
        "scope_code": scope_code,
    }
    for name, value in values.items():
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} est obligatoire")
    return (
        resource_name.strip(),
        _normalize_country_code(country_code),
        scope_type.strip(),
        scope_code.strip(),
    )


def _validate_record_counts(records_read: int, records_loaded: int) -> None:
    """Valide les compteurs d'une exécution d'ingestion."""
    if records_read < 0 or records_loaded < 0:
        raise ValueError("Les compteurs de lignes ne peuvent pas être négatifs")
    if records_loaded > records_read:
        raise ValueError("records_loaded ne peut pas dépasser records_read")


# ---------------------------------------------------------------------------
# Acquisition Bronze
# ---------------------------------------------------------------------------


def create_acquisition(
    acquisition_id: uuid.UUID,
    source_name: str,
    vintage: str | date | None,
    scope_type: str,
    scope_codes: list[str],
    manifest_path: str | None = None,
) -> None:
    """Crée une acquisition Bronze en statut RUNNING.

    vintage est volontairement textuel : une source peut publier un millésime
    daté (ex. 2026-09-01) ou un alias de version (ex. latest).
    """
    if not source_name or not source_name.strip():
        raise ValueError("source_name est obligatoire")
    if not scope_type or not scope_type.strip():
        raise ValueError("scope_type est obligatoire")
    if not isinstance(scope_codes, list) or not all(
        isinstance(code, str) and code.strip() for code in scope_codes
    ):
        raise ValueError("scope_codes doit être une liste de codes non vides")

    query = """
        INSERT INTO meta.acquisition (
            acquisition_id, source_name, vintage, scope_type, scope_codes,
            acquisition_status, started_at, manifest_path
        )
        VALUES (%s, %s, %s, %s, %s, 'RUNNING', CURRENT_TIMESTAMP, %s)
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                query,
                (
                    acquisition_id,
                    source_name,
                    str(vintage) if vintage is not None else None,
                    scope_type,
                    Jsonb(scope_codes),
                    manifest_path,
                ),
            )
    logger.info("Acquisition créée : %s", acquisition_id)


def get_acquisition_scope(acquisition_id: uuid.UUID) -> dict[str, Any]:
    """Retourne le périmètre réellement enregistré pour une acquisition."""
    query = """
        SELECT acquisition_id, source_name, vintage, scope_type, scope_codes,
               acquisition_status
        FROM meta.acquisition
        WHERE acquisition_id = %s
    """
    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, (acquisition_id,))
            row = cur.fetchone()
    if row is None:
        raise ValueError(f"Acquisition introuvable : {acquisition_id}.")
    codes = row.get("scope_codes")
    if isinstance(codes, str):
        import json
        codes = json.loads(codes)
    if not isinstance(codes, list) or not codes:
        raise ValueError(
            f"Périmètre enregistré invalide pour l'acquisition {acquisition_id}: "
            "scope_codes doit être une liste non vide."
        )
    row["scope_codes"] = [str(code) for code in codes]
    return dict(row)


def complete_acquisition(
    acquisition_id: uuid.UUID,
    acquisition_status: str,
    manifest_path: str | None = None,
    error_message: str | None = None,
) -> None:
    """Clôture une acquisition Bronze."""
    if acquisition_status not in {"SUCCESS", "PARTIAL", "FAILED"}:
        raise ValueError(f"Statut d'acquisition invalide : {acquisition_status}")

    query = """
        UPDATE meta.acquisition
        SET acquisition_status = %s,
            completed_at = CURRENT_TIMESTAMP,
            manifest_path = COALESCE(%s, manifest_path),
            error_message = %s
        WHERE acquisition_id = %s
          AND acquisition_status = 'RUNNING'
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (acquisition_status, manifest_path, error_message, acquisition_id))
            if cur.rowcount != 1:
                raise RuntimeError(f"Impossible de clôturer l'acquisition {acquisition_id}")
    logger.info("Acquisition terminée : %s (%s)", acquisition_id, acquisition_status)


# ---------------------------------------------------------------------------
# Objets physiques Bronze et versions logiques
# ---------------------------------------------------------------------------


def get_content_object(sha256: str) -> dict[str, Any] | None:
    """Retourne les métadonnées d'un objet connu par son SHA-256.

    La fonction permet notamment à un domaine (BAN) de réutiliser un objet
    déjà enregistré par un autre domaine (Cadastre), sans le recopier dans
    une seconde racine physique.
    """
    _validate_sha256(sha256)
    query = """
        SELECT sha256, storage_path, file_size_bytes, compression, created_at
        FROM meta.content_object
        WHERE sha256 = %s
    """
    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, (sha256,))
            row = cur.fetchone()
    return dict(row) if row is not None else None


def register_content_object(
    sha256: str,
    storage_path: str,
    file_size_bytes: int,
    compression: str | None,
    *,
    connection: Any | None = None,
) -> None:
    """Enregistre un objet Bronze ou vérifie strictement ses métadonnées.

    Si connection est fourni, l'opération participe à la transaction appelante.
    """
    _validate_sha256(sha256)
    if not storage_path or not storage_path.strip():
        raise ValueError("storage_path est obligatoire")
    if file_size_bytes < 0:
        raise ValueError("file_size_bytes ne peut pas être négatif")

    query = """
        INSERT INTO meta.content_object (sha256, storage_path, file_size_bytes, compression)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (sha256) DO NOTHING
    """
    with _connection_context(connection) as conn:
        with conn.cursor() as cur:
            cur.execute(query, (sha256, storage_path, file_size_bytes, compression))
            cur.execute(
                """
                SELECT storage_path, file_size_bytes, compression
                FROM meta.content_object
                WHERE sha256 = %s
                """,
                (sha256,),
            )
            existing = cur.fetchone()
            if existing is None:
                raise RuntimeError(f"Objet SHA-256 introuvable après insertion : {sha256}")
            if (
                existing[0] != storage_path
                or existing[1] != file_size_bytes
                or existing[2] != compression
            ):
                raise RuntimeError(f"Incohérence de métadonnées pour l'objet {sha256}")


def register_dataset_version(
    source_name: str,
    resource_name: str,
    country_code: str,
    scope_type: str,
    scope_code: str,
    vintage: str | date,
    file_format: str,
    compression: str | None,
    sha256: str,
    file_size_bytes: int,
    bronze_path: str,
    *,
    connection: Any | None = None,
) -> int:
    """Enregistre ou retrouve une version logique générique du dataset.

    Si connection est fourni, l'opération participe à la transaction appelante.
    """
    resource_name, country_code, scope_type, scope_code = _validate_scope(
        resource_name, country_code, scope_type, scope_code
    )
    _validate_sha256(sha256, "sha256")
    if not source_name or not source_name.strip():
        raise ValueError("source_name est obligatoire")
    if not vintage or not str(vintage).strip():
        raise ValueError("vintage est obligatoire")
    if not file_format or not file_format.strip():
        raise ValueError("file_format est obligatoire")
    if not bronze_path or not bronze_path.strip():
        raise ValueError("bronze_path est obligatoire")
    if file_size_bytes < 0:
        raise ValueError("file_size_bytes ne peut pas être négatif")

    identity = (
        source_name.strip(),
        resource_name,
        country_code,
        scope_type,
        scope_code,
        str(vintage),
        file_format,
        sha256,
    )
    insert_query = """
        INSERT INTO meta.dataset_version (
            source_name, resource_name, country_code, scope_type, scope_code,
            vintage, file_format, compression, content_hash,
            file_size_bytes, bronze_path
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (
            source_name, resource_name, country_code, scope_type, scope_code,
            vintage, file_format, content_hash
        ) DO NOTHING
    """
    select_query = """
        SELECT dataset_version_id, file_size_bytes, bronze_path, compression
        FROM meta.dataset_version
        WHERE source_name = %s
          AND resource_name = %s
          AND country_code = %s
          AND scope_type = %s
          AND scope_code = %s
          AND vintage = %s
          AND file_format = %s
          AND content_hash = %s
    """
    with _connection_context(connection) as conn:
        with conn.cursor() as cur:
            cur.execute(
                insert_query,
                identity[:7] + (compression, sha256, file_size_bytes, bronze_path),
            )
            cur.execute(select_query, identity)
            row = cur.fetchone()
            if row is None:
                raise RuntimeError("Impossible de retrouver la version du dataset après insertion.")
            dataset_version_id, stored_size, stored_path, stored_compression = row
            if (
                stored_size != file_size_bytes
                or stored_path != bronze_path
                or stored_compression != compression
            ):
                raise RuntimeError(
                    f"Incohérence de métadonnées pour la version {dataset_version_id}."
                )
    return dataset_version_id


# ---------------------------------------------------------------------------
# Association entre acquisition et ressource territoriale
# ---------------------------------------------------------------------------


def register_acquisition_dataset(
    acquisition_id: uuid.UUID,
    resource_name: str,
    country_code: str,
    scope_type: str,
    scope_code: str,
    acquisition_status: str,
    source_url: str,
    dataset_version_id: int | None = None,
    sha256: str | None = None,
    file_size_bytes: int | None = None,
    bronze_path: str | None = None,
    attempts: int = 0,
    error_message: str | None = None,
    *,
    connection: Any | None = None,
) -> int:
    """Enregistre le résultat d'acquisition d'une ressource et retourne son ID.

    L'UPSERT rend l'opération idempotente pour le couple acquisition/ressource/
    territoire, conformément à la contrainte unique de acquisition_dataset.
    """
    allowed = {"PENDING", "RUNNING", "SUCCESS", "FAILED"}
    if acquisition_status not in allowed:
        raise ValueError(f"Statut acquisition_dataset invalide : {acquisition_status}")
    if attempts < 0:
        raise ValueError("attempts ne peut pas être négatif")
    resource_name, country_code, scope_type, scope_code = _validate_scope(
        resource_name, country_code, scope_type, scope_code
    )
    if not source_url or not source_url.strip():
        raise ValueError("source_url est obligatoire")
    if file_size_bytes is not None and file_size_bytes < 0:
        raise ValueError("file_size_bytes ne peut pas être négatif")
    if sha256 is not None:
        _validate_sha256(sha256)
    if acquisition_status == "SUCCESS":
        required = {
            "dataset_version_id": dataset_version_id,
            "sha256": sha256,
            "file_size_bytes": file_size_bytes,
            "bronze_path": bronze_path,
        }
        missing = [name for name, value in required.items() if value is None]
        if missing:
            raise ValueError(
                "Métadonnées manquantes pour une acquisition SUCCESS : " + ", ".join(missing)
            )
        if not bronze_path or not bronze_path.strip():
            raise ValueError("bronze_path est obligatoire pour une acquisition SUCCESS")

    query = """
        INSERT INTO meta.acquisition_dataset (
            acquisition_id, dataset_version_id, resource_name, country_code,
            scope_type, scope_code, acquisition_status, source_url, sha256,
            file_size_bytes, bronze_path, attempts, acquired_at, error_message
        )
        VALUES (
            %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
            CASE WHEN %s = 'SUCCESS' THEN CURRENT_TIMESTAMP ELSE NULL END,
            %s
        )
        ON CONFLICT (acquisition_id, resource_name, country_code, scope_type, scope_code)
        DO UPDATE SET
            dataset_version_id = EXCLUDED.dataset_version_id,
            acquisition_status = EXCLUDED.acquisition_status,
            source_url = EXCLUDED.source_url,
            sha256 = EXCLUDED.sha256,
            file_size_bytes = EXCLUDED.file_size_bytes,
            bronze_path = EXCLUDED.bronze_path,
            attempts = EXCLUDED.attempts,
            acquired_at = EXCLUDED.acquired_at,
            error_message = EXCLUDED.error_message
        RETURNING acquisition_dataset_id
    """
    with _connection_context(connection) as conn:
        with conn.cursor() as cur:
            if acquisition_status == "SUCCESS":
                cur.execute(
                    """
                    SELECT 1
                    FROM meta.acquisition a
                    JOIN meta.dataset_version dv
                      ON dv.dataset_version_id = %s
                    WHERE a.acquisition_id = %s
                      AND dv.source_name = a.source_name
                      AND (a.vintage IS NULL OR dv.vintage = a.vintage)
                      AND dv.resource_name = %s
                      AND dv.country_code = %s
                      AND dv.scope_type = %s
                      AND dv.scope_code = %s
                      AND dv.content_hash = %s
                      AND dv.file_size_bytes = %s
                      AND dv.bronze_path = %s
                    """,
                    (
                        dataset_version_id, acquisition_id, resource_name,
                        country_code, scope_type, scope_code, sha256,
                        file_size_bytes, bronze_path,
                    ),
                )
                if cur.fetchone() is None:
                    raise ValueError(
                        "La dataset_version ne correspond pas à l'acquisition, "
                        "à la ressource, au périmètre ou au contenu fourni."
                    )

            cur.execute(
                query,
                (
                    acquisition_id, dataset_version_id, resource_name,
                    country_code, scope_type, scope_code,
                    acquisition_status, source_url, sha256, file_size_bytes,
                    bronze_path, attempts, acquisition_status, error_message,
                ),
            )
            row = cur.fetchone()
            if row is None:
                raise RuntimeError("Impossible de récupérer acquisition_dataset_id après UPSERT")
            return row[0]


def register_acquired_dataset(
    *,
    acquisition_id: uuid.UUID,
    source_name: str,
    vintage: str | date,
    resource_name: str,
    country_code: str,
    scope_type: str,
    scope_code: str,
    file_format: str,
    compression: str | None,
    sha256: str,
    storage_path: str,
    file_size_bytes: int,
    source_url: str,
    attempts: int = 0,
) -> int:
    """Persiste atomiquement l'objet, la version et leur association.

    Les trois opérations partagent une seule connexion PostgreSQL. Toute
    exception provoque le rollback de l'ensemble par get_connection().
    Le fichier physique Bronze, déjà publié, n'est pas concerné par ce rollback.
    """
    with get_connection() as conn:
        register_content_object(
            sha256=sha256,
            storage_path=storage_path,
            file_size_bytes=file_size_bytes,
            compression=compression,
            connection=conn,
        )
        dataset_version_id = register_dataset_version(
            source_name=source_name,
            resource_name=resource_name,
            country_code=country_code,
            scope_type=scope_type,
            scope_code=scope_code,
            vintage=vintage,
            file_format=file_format,
            compression=compression,
            sha256=sha256,
            file_size_bytes=file_size_bytes,
            bronze_path=storage_path,
            connection=conn,
        )
        acquisition_dataset_id = register_acquisition_dataset(
            acquisition_id=acquisition_id,
            resource_name=resource_name,
            country_code=country_code,
            scope_type=scope_type,
            scope_code=scope_code,
            dataset_version_id=dataset_version_id,
            acquisition_status="SUCCESS",
            source_url=source_url,
            sha256=sha256,
            file_size_bytes=file_size_bytes,
            bronze_path=storage_path,
            attempts=attempts,
            connection=conn,
        )
    return acquisition_dataset_id



# ---------------------------------------------------------------------------
# Recherche et lecture des acquisitions
# ---------------------------------------------------------------------------



def find_reusable_dataset(
    source_name: str,
    vintage: str | date,
    file_format: str,
    *,
    resource_name: str,
    country_code: str,
    scope_type: str,
    scope_code: str,
) -> dict[str, Any] | None:
    """Trouve un dataset Bronze réussi et intégralement cohérent, réutilisable."""
    resource_name, country_code, scope_type, scope_code = _validate_scope(
        resource_name, country_code, scope_type, scope_code
    )
    if not source_name or not source_name.strip():
        raise ValueError("source_name est obligatoire")
    if (
        vintage is None
        or not str(vintage).strip()
        or not file_format
        or not file_format.strip()
    ):
        raise ValueError("vintage et file_format sont obligatoires")

    query = """
        SELECT
            ad.acquisition_dataset_id, ad.acquisition_id, ad.dataset_version_id,
            ad.resource_name, ad.country_code, ad.scope_type, ad.scope_code,
            ad.acquisition_status, ad.source_url, ad.sha256, ad.file_size_bytes,
            ad.bronze_path, ad.attempts, ad.acquired_at,
            a.source_name, a.vintage,
            a.acquisition_status AS overall_acquisition_status,
            a.started_at, a.completed_at,
            dv.file_format, dv.compression, dv.content_hash,
            dv.file_size_bytes AS version_file_size_bytes,
            dv.bronze_path AS version_bronze_path,
            dv.created_at AS version_created_at,
            co.storage_path, co.file_size_bytes AS object_file_size_bytes,
            co.compression AS object_compression
        FROM meta.acquisition_dataset ad
        JOIN meta.acquisition a ON a.acquisition_id = ad.acquisition_id
        JOIN meta.dataset_version dv ON dv.dataset_version_id = ad.dataset_version_id
        JOIN meta.content_object co ON co.sha256 = dv.content_hash
        WHERE a.source_name = %s
          AND ad.resource_name = %s
          AND ad.country_code = %s
          AND ad.scope_type = %s
          AND ad.scope_code = %s
          AND a.vintage = %s
          AND dv.file_format = %s
          AND a.acquisition_status = 'SUCCESS'
          AND ad.acquisition_status = 'SUCCESS'
          AND ad.sha256 = dv.content_hash
          AND ad.file_size_bytes = dv.file_size_bytes
          AND ad.bronze_path = dv.bronze_path
          AND co.file_size_bytes = dv.file_size_bytes
          AND co.storage_path = dv.bronze_path
          AND co.compression IS NOT DISTINCT FROM dv.compression
        ORDER BY ad.acquired_at DESC NULLS LAST,
                 a.completed_at DESC NULLS LAST,
                 a.started_at DESC
        LIMIT 1
    """
    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                query,
                (source_name, resource_name, country_code, scope_type, scope_code,
                 str(vintage), file_format),
            )
            dataset = cur.fetchone()

    if dataset is None:
        logger.info(
            "Aucun dataset réutilisable : %s/%s/%s/%s/%s",
            source_name, country_code, scope_type, scope_code, resource_name,
        )
        return None

    dataset["content_path"] = dataset["storage_path"]
    logger.info(
        "Dataset candidat à la réutilisation : %s/%s | acquisition=%s | sha256=%s",
        scope_code, resource_name, dataset["acquisition_id"], dataset["sha256"],
    )
    return dict(dataset)


def get_acquired_dataset(
    acquisition_id: uuid.UUID,
    *,
    resource_name: str,
    country_code: str,
    scope_type: str,
    scope_code: str,
) -> dict[str, Any]:
    """Récupère une ressource acquise et contrôle ses métadonnées Bronze."""
    resource_name, country_code, scope_type, scope_code = _validate_scope(
        resource_name, country_code, scope_type, scope_code
    )
    query = """
        SELECT
            ad.acquisition_dataset_id, ad.acquisition_id, ad.dataset_version_id,
            ad.resource_name, ad.country_code, ad.scope_type, ad.scope_code,
            ad.acquisition_status, ad.source_url, ad.sha256, ad.file_size_bytes,
            ad.bronze_path, ad.attempts, ad.acquired_at,
            a.source_name, a.vintage,
            dv.content_hash, dv.file_size_bytes AS version_file_size_bytes,
            dv.bronze_path AS version_bronze_path, dv.file_format,
            dv.compression AS version_compression,
            co.sha256 AS object_sha256, co.storage_path,
            co.file_size_bytes AS object_file_size_bytes,
            co.compression AS object_compression
        FROM meta.acquisition_dataset ad
        JOIN meta.acquisition a ON a.acquisition_id = ad.acquisition_id
        LEFT JOIN meta.dataset_version dv ON dv.dataset_version_id = ad.dataset_version_id
        LEFT JOIN meta.content_object co ON co.sha256 = dv.content_hash
        WHERE ad.acquisition_id = %s
          AND ad.resource_name = %s
          AND ad.country_code = %s
          AND ad.scope_type = %s
          AND ad.scope_code = %s
    """
    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, (acquisition_id, resource_name, country_code, scope_type, scope_code))
            dataset = cur.fetchone()

    if dataset is None:
        raise ValueError(
            f"Dataset introuvable : {acquisition_id}/{country_code}/"
            f"{scope_type}/{scope_code}/{resource_name}"
        )
    if dataset["acquisition_status"] != "SUCCESS":
        raise ValueError(
            f"Le dataset n'a pas été acquis avec succès : {dataset['acquisition_status']}"
        )
    if dataset["dataset_version_id"] is None:
        raise ValueError("dataset_version_id absent de l'association acquisition/dataset")
    if not dataset["sha256"]:
        raise ValueError("SHA-256 absent du dataset acquis")
    if dataset["file_size_bytes"] is None:
        raise ValueError("Taille du fichier absente")

    errors: list[str] = []
    checks = (
        (dataset["content_hash"] is not None and dataset["sha256"] == dataset["content_hash"],
         "SHA-256 acquisition différent de dataset_version"),
        (dataset["version_file_size_bytes"] is not None
         and dataset["file_size_bytes"] == dataset["version_file_size_bytes"],
         "Taille acquisition différente de dataset_version"),
        (dataset["version_bronze_path"] is not None
         and dataset["bronze_path"] == dataset["version_bronze_path"],
         "Chemin acquisition différent de dataset_version"),
        (dataset["object_sha256"] is not None
         and dataset["object_sha256"] == dataset["content_hash"],
         "Objet absent ou SHA-256 différent dans content_object"),
        (dataset["object_file_size_bytes"] is not None
         and dataset["object_file_size_bytes"] == dataset["version_file_size_bytes"],
         "Taille objet différente de dataset_version"),
        (dataset["storage_path"] is not None
         and dataset["storage_path"] == dataset["version_bronze_path"],
         "Chemin objet différent de dataset_version"),
        (dataset["object_compression"] == dataset["version_compression"],
         "Compression objet différente de dataset_version"),
    )
    errors.extend(message for ok, message in checks if not ok)
    if errors:
        raise ValueError("Incohérence des métadonnées Bronze : " + "; ".join(errors))

    dataset["source_filename"] = unquote(Path(urlparse(dataset["source_url"]).path).name)
    dataset["content_path"] = dataset["storage_path"]
    dataset["compression"] = dataset["object_compression"]
    return dict(dataset)


# ---------------------------------------------------------------------------
# Historique et orchestration des chargements Silver
# ---------------------------------------------------------------------------


def get_dataset_load_status(dataset_version_id: int) -> dict[str, Any]:
    """Retourne l'état Silver agrégé sur toutes les acquisitions d'une version."""
    if dataset_version_id is None:
        raise ValueError("dataset_version_id obligatoire pour consulter l'historique")
    query = """
        SELECT
            COUNT(*) FILTER (WHERE ie.status = 'SUCCESS') AS success_count,
            COUNT(*) FILTER (WHERE ie.status = 'RUNNING') AS running_count,
            COUNT(*) FILTER (WHERE ie.status = 'FAILED') AS failed_count,
            MAX(ie.started_at) AS last_execution_at
        FROM meta.acquisition_dataset ad
        JOIN meta.ingestion_execution ie
          ON ie.acquisition_dataset_id = ad.acquisition_dataset_id
        WHERE ad.dataset_version_id = %s
    """
    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, (dataset_version_id,))
            history = cur.fetchone()

    success = history["success_count"] or 0
    running = history["running_count"] or 0
    failed = history["failed_count"] or 0
    status = (
        "ALREADY_LOADED" if success else
        "IN_PROGRESS" if running else
        "TO_RETRY" if failed else
        "TO_LOAD"
    )
    result = {
        "dataset_version_id": dataset_version_id,
        "status": status,
        "success_count": success,
        "running_count": running,
        "failed_count": failed,
        "last_execution_at": history["last_execution_at"],
    }
    logger.info(
        "Historique Silver : version=%s, statut=%s, SUCCESS=%s, RUNNING=%s, FAILED=%s",
        dataset_version_id, status, success, running, failed,
    )
    return result


def claim_dataset_execution(
    dataset: dict[str, Any],
    stale_after_seconds: int = DEFAULT_STALE_EXECUTION_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """Réserve atomiquement une version pour chargement Silver.

    Le verrouillage de dataset_version sérialise les réservations concurrentes
    de cette version, même si plusieurs acquisitions pointent vers elle.
    """
    if isinstance(stale_after_seconds, bool) or not isinstance(stale_after_seconds, int) or stale_after_seconds <= 0:
        raise ValueError("stale_after_seconds doit être un entier strictement positif")

    dataset_version_id = dataset.get("dataset_version_id")
    acquisition_dataset_id = dataset.get("acquisition_dataset_id")
    if dataset_version_id is None or acquisition_dataset_id is None:
        raise ValueError("dataset_version_id et acquisition_dataset_id sont obligatoires")
    if dataset.get("integrity_ok") is False:
        raise ValueError(
            "Impossible de réserver un dataset dont l'intégrité Bronze est invalide : "
            + str(dataset.get("integrity_errors", "erreur non précisée"))
        )
    for field in ("source_url", "source_filename", "sha256"):
        if not dataset.get(field):
            raise ValueError(f"Champ obligatoire absent pour créer l'exécution : {field}")
    if dataset.get("file_size_bytes") is None or dataset["file_size_bytes"] < 0:
        raise ValueError("file_size_bytes absent ou négatif pour créer l'exécution")

    execution_id = uuid.uuid4()
    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                "SELECT dataset_version_id FROM meta.dataset_version "
                "WHERE dataset_version_id = %s FOR UPDATE",
                (dataset_version_id,),
            )
            if cur.fetchone() is None:
                raise ValueError(f"Version de dataset introuvable : {dataset_version_id}")

            # Une exécution RUNNING sans heartbeat récent est considérée abandonnée.
            # Le balayage est limité à la version verrouillée pour préserver
            # la sérialisation des réservations concurrentes.
            cur.execute(
                """
                UPDATE meta.ingestion_execution ie
                SET status = 'FAILED',
                    completed_at = CURRENT_TIMESTAMP,
                    error_message = %s
                FROM meta.acquisition_dataset ad
                WHERE ad.acquisition_dataset_id = ie.acquisition_dataset_id
                  AND ad.dataset_version_id = %s
                  AND ie.status = 'RUNNING'
                  AND ie.heartbeat_at < CURRENT_TIMESTAMP - (%s * INTERVAL '1 second')
                """,
                (
                    f"Exécution considérée abandonnée : aucun heartbeat depuis {stale_after_seconds} secondes.",
                    dataset_version_id,
                    stale_after_seconds,
                ),
            )

            cur.execute(
                """
                SELECT
                    COUNT(*) FILTER (WHERE status = 'SUCCESS') AS success_count,
                    COUNT(*) FILTER (WHERE status = 'RUNNING') AS running_count
                FROM meta.ingestion_execution ie
                JOIN meta.acquisition_dataset ad
                  ON ad.acquisition_dataset_id = ie.acquisition_dataset_id
                WHERE ad.dataset_version_id = %s
                """,
                (dataset_version_id,),
            )
            history = cur.fetchone()
            if history["success_count"] > 0:
                return {"claimed": False, "status": "ALREADY_LOADED", "execution_id": None}
            if history["running_count"] > 0:
                return {"claimed": False, "status": "IN_PROGRESS", "execution_id": None}

            cur.execute(
                """
                INSERT INTO meta.ingestion_execution (
                    execution_id, acquisition_dataset_id, source_url,
                    source_filename, source_sha256, file_size_bytes,
                    started_at, records_read, records_loaded, status
                )
                VALUES (
                    %s, %s, %s, %s, %s, %s,
                    CURRENT_TIMESTAMP, 0, 0, 'RUNNING'
                )
                """,
                (
                    execution_id,
                    acquisition_dataset_id,
                    dataset["source_url"],
                    dataset["source_filename"],
                    dataset["sha256"],
                    dataset["file_size_bytes"],
                ),
            )

    logger.info("Dataset réservé : version=%s, exécution=%s", dataset_version_id, execution_id)
    return {"claimed": True, "status": "CLAIMED", "execution_id": execution_id}


def create_execution(dataset: dict[str, Any]) -> uuid.UUID:
    """Crée explicitement une exécution RUNNING (API historique)."""
    if dataset.get("acquisition_dataset_id") is None:
        raise ValueError("acquisition_dataset_id obligatoire pour créer une exécution")
    execution_id = uuid.uuid4()
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO meta.ingestion_execution (
                    execution_id, acquisition_dataset_id, source_url,
                    source_filename, source_sha256, file_size_bytes,
                    started_at, records_read, records_loaded, status
                )
                VALUES (%s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP, 0, 0, 'RUNNING')
                """,
                (
                    execution_id, dataset["acquisition_dataset_id"],
                    dataset["source_url"], dataset["source_filename"],
                    dataset["sha256"], dataset["file_size_bytes"],
                ),
            )
    logger.info("Exécution créée : %s", execution_id)
    return execution_id


def heartbeat_execution(execution_id: uuid.UUID) -> None:
    """Actualise le heartbeat d'une exécution Silver toujours RUNNING."""
    query = """
        UPDATE meta.ingestion_execution
        SET heartbeat_at = CURRENT_TIMESTAMP
        WHERE execution_id = %s AND status = 'RUNNING'
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (execution_id,))
            if cur.rowcount != 1:
                raise RuntimeError(
                    f"Impossible d'actualiser le heartbeat de l'exécution {execution_id}"
                )


def complete_execution(
    execution_id: uuid.UUID,
    records_read: int,
    records_loaded: int,
    connection: Any | None = None,
) -> None:
    """Clôture une exécution SUCCESS, éventuellement dans la transaction Silver."""
    _validate_record_counts(records_read, records_loaded)
    query = """
        UPDATE meta.ingestion_execution
        SET completed_at = CURRENT_TIMESTAMP,
            records_read = %s,
            records_loaded = %s,
            status = 'SUCCESS',
            error_message = NULL
        WHERE execution_id = %s AND status = 'RUNNING'
    """
    if connection is not None:
        with connection.cursor() as cur:
            cur.execute(query, (records_read, records_loaded, execution_id))
            if cur.rowcount != 1:
                raise RuntimeError(f"Impossible de clôturer l'exécution {execution_id}")
    else:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (records_read, records_loaded, execution_id))
                if cur.rowcount != 1:
                    raise RuntimeError(f"Impossible de clôturer l'exécution {execution_id}")
    logger.info(
        "Exécution terminée : %s (%s lus, %s chargés)",
        execution_id, records_read, records_loaded,
    )


def fail_execution(
    execution_id: uuid.UUID,
    records_read: int,
    records_loaded: int,
    error_message: str,
) -> None:
    """Clôture une exécution FAILED."""
    _validate_record_counts(records_read, records_loaded)
    query = """
        UPDATE meta.ingestion_execution
        SET completed_at = CURRENT_TIMESTAMP,
            records_read = %s,
            records_loaded = %s,
            status = 'FAILED',
            error_message = %s
        WHERE execution_id = %s AND status = 'RUNNING'
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (records_read, records_loaded, error_message, execution_id))
            if cur.rowcount != 1:
                raise RuntimeError(f"Impossible d'enregistrer l'échec de l'exécution {execution_id}")
    logger.error("Exécution échouée : %s - %s", execution_id, error_message)


def detect_datasets_to_load(
    source_name: str,
    *,
    country_code: str | None = None,
    scope_type: str | None = None,
    scope_code: str | None = None,
    resource_name: str | None = None,
) -> list[dict[str, Any]]:
    """Détecte les datasets acquis et leur état de chargement Silver."""
    if not source_name or not source_name.strip():
        raise ValueError("source_name est obligatoire")
    if country_code is not None:
        country_code = _normalize_country_code(country_code)
    query = """
        WITH eligible_datasets AS (
            SELECT
                ad.acquisition_dataset_id, ad.acquisition_id, ad.dataset_version_id,
                ad.resource_name, ad.country_code, ad.scope_type, ad.scope_code,
                ad.source_url, ad.sha256, ad.file_size_bytes, ad.bronze_path,
                ad.acquired_at, a.source_name, a.vintage,
                a.started_at AS acquisition_started_at,
                a.completed_at AS acquisition_completed_at,
                dv.file_format, dv.compression, dv.content_hash,
                dv.file_size_bytes AS version_file_size_bytes,
                dv.bronze_path AS version_bronze_path,
                co.sha256 AS object_sha256, co.storage_path,
                co.file_size_bytes AS object_file_size_bytes,
                co.compression AS object_compression,
                ROW_NUMBER() OVER (
                    PARTITION BY dv.dataset_version_id
                    ORDER BY ad.acquired_at DESC NULLS LAST,
                             a.completed_at DESC NULLS LAST,
                             a.started_at DESC,
                             ad.acquisition_id DESC
                ) AS acquisition_rank
            FROM meta.acquisition_dataset ad
            JOIN meta.acquisition a ON a.acquisition_id = ad.acquisition_id
            JOIN meta.dataset_version dv ON dv.dataset_version_id = ad.dataset_version_id
            LEFT JOIN meta.content_object co ON co.sha256 = dv.content_hash
            WHERE a.source_name = %s
              AND a.acquisition_status = 'SUCCESS'
              AND ad.acquisition_status = 'SUCCESS'
              AND ad.dataset_version_id IS NOT NULL
              AND (%s::text IS NULL OR ad.country_code = %s)
              AND (%s::text IS NULL OR ad.scope_type = %s)
              AND (%s::text IS NULL OR ad.scope_code = %s)
              AND (%s::text IS NULL OR ad.resource_name = %s)
        ),
        execution_history AS (
            SELECT
                ad.dataset_version_id,
                COUNT(ie.execution_id) FILTER (WHERE ie.status = 'SUCCESS') AS success_count,
                COUNT(ie.execution_id) FILTER (WHERE ie.status = 'RUNNING') AS running_count,
                COUNT(ie.execution_id) FILTER (WHERE ie.status = 'FAILED') AS failed_count,
                MAX(ie.started_at) AS last_execution_at
            FROM meta.acquisition_dataset ad
            JOIN meta.ingestion_execution ie
              ON ie.acquisition_dataset_id = ad.acquisition_dataset_id
            GROUP BY ad.dataset_version_id
        )
        SELECT
            ed.*,
            COALESCE(eh.success_count, 0) AS success_count,
            COALESCE(eh.running_count, 0) AS running_count,
            COALESCE(eh.failed_count, 0) AS failed_count,
            eh.last_execution_at,
            CASE
                WHEN COALESCE(eh.success_count, 0) > 0 THEN 'ALREADY_LOADED'
                WHEN COALESCE(eh.running_count, 0) > 0 THEN 'IN_PROGRESS'
                WHEN COALESCE(eh.failed_count, 0) > 0 THEN 'TO_RETRY'
                ELSE 'TO_LOAD'
            END AS load_status,
            (
                ed.sha256 IS NOT DISTINCT FROM ed.content_hash
                AND ed.file_size_bytes IS NOT DISTINCT FROM ed.version_file_size_bytes
                AND ed.bronze_path IS NOT DISTINCT FROM ed.version_bronze_path
                AND ed.object_sha256 IS NOT NULL
                AND ed.object_file_size_bytes IS NOT DISTINCT FROM ed.version_file_size_bytes
                AND ed.storage_path IS NOT DISTINCT FROM ed.version_bronze_path
                AND ed.object_compression IS NOT DISTINCT FROM ed.compression
            ) AS integrity_ok,
            CONCAT_WS('; ',
                CASE WHEN ed.sha256 IS DISTINCT FROM ed.content_hash
                    THEN 'SHA-256 acquisition différent de dataset_version' END,
                CASE WHEN ed.file_size_bytes IS DISTINCT FROM ed.version_file_size_bytes
                    THEN 'Taille acquisition différente de dataset_version' END,
                CASE WHEN ed.bronze_path IS DISTINCT FROM ed.version_bronze_path
                    THEN 'Chemin acquisition différent de dataset_version' END,
                CASE WHEN ed.object_sha256 IS NULL
                    THEN 'Objet absent de meta.content_object' END,
                CASE WHEN ed.object_file_size_bytes IS DISTINCT FROM ed.version_file_size_bytes
                    THEN 'Taille objet différente de dataset_version' END,
                CASE WHEN ed.storage_path IS DISTINCT FROM ed.version_bronze_path
                    THEN 'Chemin objet différent de dataset_version' END,
                CASE WHEN ed.object_compression IS DISTINCT FROM ed.compression
                    THEN 'Compression objet différente de dataset_version' END
            ) AS integrity_errors
        FROM eligible_datasets ed
        LEFT JOIN execution_history eh ON eh.dataset_version_id = ed.dataset_version_id
        WHERE ed.acquisition_rank = 1
        ORDER BY ed.country_code, ed.scope_type, ed.scope_code,
                 ed.resource_name, ed.dataset_version_id
    """
    params = (
        source_name,
        country_code, country_code,
        scope_type, scope_type,
        scope_code, scope_code,
        resource_name, resource_name,
    )
    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, params)
            datasets = cur.fetchall()

    results = [dict(row) for row in datasets]
    for dataset in results:
        logger.info(
            "Dataset détecté : pays=%s, périmètre=%s/%s, ressource=%s, "
            "version=%s, statut=%s, intégrité=%s",
            dataset["country_code"], dataset["scope_type"], dataset["scope_code"],
            dataset["resource_name"], dataset["dataset_version_id"],
            dataset["load_status"], dataset["integrity_ok"],
        )
        if not dataset["integrity_ok"]:
            logger.error(
                "Incohérence Bronze pour dataset_version_id=%s : %s",
                dataset["dataset_version_id"], dataset["integrity_errors"],
            )
    return results
