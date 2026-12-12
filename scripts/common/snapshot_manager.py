from __future__ import annotations

import uuid
from typing import Any

from psycopg import sql
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from scripts.common.database import get_connection


def relation(schema: str, table: str) -> sql.Composed:
    return sql.SQL("{}.{}").format(sql.Identifier(schema), sql.Identifier(table))


def publication_identity(
    settings: dict[str, Any], context: dict[str, Any]
) -> tuple[str, str, str, str]:
    identity = (
        settings["domain_name"],
        settings["publication_name"],
        settings["scope_type"],
        context["scope_key"],
    )
    if any(not str(value).strip() for value in identity):
        raise ValueError(f"Identité de publication incomplète : {identity!r}")
    return identity


def create_snapshot(
    *,
    context: dict[str, Any],
    executions: dict[str, dict[str, Any]],
    settings: dict[str, Any],
    definition_hash: str,
    source_fingerprint: str,
    definition_config: dict[str, Any],
    snapshot_id: uuid.UUID | None = None,
) -> uuid.UUID:
    """Crée un snapshot BUILDING et fige une source par ressource Silver."""
    snapshot_id = snapshot_id or uuid.uuid4()
    domain, publication, scope_type, scope_key = publication_identity(settings, context)

    snapshot_table = relation(*settings["snapshot_table"])
    source_table = relation(*settings["source_table"])
    control_table = relation(*settings["control_table"])

    if not executions:
        raise ValueError("Impossible de créer un snapshot sans source Silver.")
    if len(definition_hash) != 64 or len(source_fingerprint) != 64:
        raise ValueError("Les empreintes doivent être des SHA-256 hexadécimaux.")

    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        # La ligne de contrôle sérialise les constructions d'une même publication.
        cur.execute(
            sql.SQL("""
                INSERT INTO {} (
                    domain_name, publication_name, scope_type, scope_key
                ) VALUES (%s, %s, %s, %s)
                ON CONFLICT DO NOTHING
            """).format(control_table),
            (domain, publication, scope_type, scope_key),
        )
        cur.execute(
            sql.SQL("""
                SELECT active_snapshot_id
                FROM {}
                WHERE domain_name = %s
                  AND publication_name = %s
                  AND scope_type = %s
                  AND scope_key = %s
                FOR UPDATE
            """).format(control_table),
            (domain, publication, scope_type, scope_key),
        )
        if cur.fetchone() is None:
            raise RuntimeError("Impossible de verrouiller le contrôle de publication.")

        cur.execute(
            sql.SQL("""
                SELECT snapshot_id, status
                FROM {}
                WHERE domain_name = %s
                  AND publication_name = %s
                  AND scope_type = %s
                  AND scope_key = %s
                  AND vintage IS NOT DISTINCT FROM %s
                  AND definition_hash = %s
                  AND source_fingerprint = %s
                  AND status IN (%s, %s)
                ORDER BY started_at DESC
                LIMIT 1
                FOR UPDATE
            """).format(snapshot_table),
            (
                domain, publication, scope_type, scope_key,
                context.get("vintage"), definition_hash, source_fingerprint,
                settings["initial_status"], settings["ready_status"],
            ),
        )
        duplicate = cur.fetchone()
        if duplicate:
            raise RuntimeError(
                "Une construction identique existe déjà : "
                f"{duplicate['snapshot_id']} ({duplicate['status']})."
            )

        cur.execute(
            sql.SQL("""
                INSERT INTO {} (
                    snapshot_id, domain_name, publication_name,
                    scope_type, scope_key, vintage, status,
                    definition_version, definition_hash,
                    source_fingerprint, definition_config
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """).format(snapshot_table),
            (
                snapshot_id, domain, publication, scope_type, scope_key,
                context.get("vintage"), settings["initial_status"],
                settings["definition_version"], definition_hash,
                source_fingerprint, Jsonb(definition_config),
            ),
        )

        for resource_name, execution in sorted(executions.items()):
            # source_name désigne le fournisseur ; resource_name désigne la couche.
            cur.execute(
                sql.SQL("""
                    INSERT INTO {} (
                        snapshot_id, resource_name, source_name,
                        execution_id, dataset_version_id, content_hash,
                        records_read, records_loaded
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """).format(source_table),
                (
                    snapshot_id,
                    resource_name,
                    execution["source_name"],
                    execution["execution_id"],
                    execution["dataset_version_id"],
                    execution["content_hash"],
                    execution["records_read"],
                    execution["records_loaded"],
                ),
            )

    return snapshot_id


def record_snapshot_object(
    cursor: Any,
    *,
    snapshot_id: uuid.UUID,
    object_name: str,
    metrics: dict[str, int],
    settings: dict[str, Any],
) -> None:
    object_table = relation(*settings["object_table"])
    values = (
        metrics.get("records_written", 0),
        metrics.get("records_rejected", 0),
        metrics.get("records_repaired", 0),
    )
    if any(value is None or value < 0 for value in values):
        raise ValueError(f"Métriques invalides pour {object_name}: {values!r}")

    cursor.execute(
        sql.SQL("""
            INSERT INTO {} (
                snapshot_id, object_name, records_written,
                records_rejected, records_repaired
            )
            VALUES (%s, %s, %s, %s, %s)
        """).format(object_table),
        (snapshot_id, object_name, *values),
    )


def finalize_snapshot_ready(
    cursor: Any, snapshot_id: uuid.UUID, settings: dict[str, Any]
) -> None:
    snapshot_table = relation(*settings["snapshot_table"])
    object_table = relation(*settings["object_table"])

    expected = {
        cfg["table"]
        for cfg in settings["gold_tables"].values()
        if cfg.get("enabled", True)
    }
    cursor.execute(
        sql.SQL("SELECT object_name FROM {} WHERE snapshot_id = %s").format(object_table),
        (snapshot_id,),
    )
    actual = {row["object_name"] for row in cursor.fetchall()}
    missing = expected - actual
    unexpected = actual - expected

    if settings.get("require_all_enabled_objects", True) and (missing or unexpected):
        raise RuntimeError(
            f"Inventaire Gold incorrect : manquants={sorted(missing)}, "
            f"inattendus={sorted(unexpected)}"
        )
    if not actual:
        raise RuntimeError("Aucun objet Gold enregistré pour ce snapshot.")

    cursor.execute(
        sql.SQL("""
            UPDATE {}
            SET status = %s, completed_at = CURRENT_TIMESTAMP, error_message = NULL
            WHERE snapshot_id = %s AND status = %s
        """).format(snapshot_table),
        (settings["ready_status"], snapshot_id, settings["initial_status"]),
    )
    if cursor.rowcount != 1:
        raise RuntimeError(f"Transition BUILDING -> READY impossible : {snapshot_id}")


def mark_snapshot_failed(
    snapshot_id: uuid.UUID, error_message: str, settings: dict[str, Any]
) -> None:
    snapshot_table = relation(*settings["snapshot_table"])
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            sql.SQL("""
                UPDATE {}
                SET status = %s, completed_at = CURRENT_TIMESTAMP, error_message = %s
                WHERE snapshot_id = %s AND status = %s
            """).format(snapshot_table),
            (
                settings["failed_status"], error_message[:8000],
                snapshot_id, settings["initial_status"],
            ),
        )
        if cur.rowcount != 1:
            raise RuntimeError(f"Impossible de marquer le snapshot FAILED : {snapshot_id}")
