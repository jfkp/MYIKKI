from __future__ import annotations

import uuid
from typing import Any

from psycopg import sql
from psycopg.rows import dict_row

from scripts.common.database import get_connection


def relation(schema: str, table: str) -> sql.Composed:
    return sql.SQL("{}.{}").format(sql.Identifier(schema), sql.Identifier(table))


def publish_snapshot(snapshot_id: uuid.UUID, settings: dict[str, Any]) -> None:
    """
    Publie atomiquement un snapshot READY pour son identité complète :
    domaine + publication + type de périmètre + clé de périmètre.

    Le pointeur de contrôle et les statuts ACTIVE/RETIRED sont modifiés
    dans une seule transaction PostgreSQL.
    """
    snapshot_table = relation(*settings["snapshot_table"])
    control_table = relation(*settings["control_table"])

    with get_connection() as connection:
        with connection.cursor(row_factory=dict_row) as cursor:
            # 1. Lire l'identité du snapshot cible.
            cursor.execute(
                sql.SQL("""
                    SELECT
                        snapshot_id,
                        domain_name,
                        publication_name,
                        scope_type,
                        scope_key,
                        status
                    FROM {}
                    WHERE snapshot_id = %s
                """).format(snapshot_table),
                (snapshot_id,),
            )
            target = cursor.fetchone()

            if target is None:
                raise ValueError(f"Snapshot Gold introuvable : {snapshot_id}")

            identity = (
                target["domain_name"],
                target["publication_name"],
                target["scope_type"],
                target["scope_key"],
            )
            if any(not str(value).strip() for value in identity):
                raise ValueError(
                    f"Identité de publication incomplète pour {snapshot_id}: {identity!r}"
                )

            # 2. Créer/verrouiller la ligne de contrôle de cette publication.
            cursor.execute(
                sql.SQL("""
                    INSERT INTO {} (
                        domain_name, publication_name, scope_type, scope_key
                    )
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (
                        domain_name, publication_name, scope_type, scope_key
                    ) DO NOTHING
                """).format(control_table),
                identity,
            )
            cursor.execute(
                sql.SQL("""
                    SELECT active_snapshot_id
                    FROM {}
                    WHERE domain_name = %s
                      AND publication_name = %s
                      AND scope_type = %s
                      AND scope_key = %s
                    FOR UPDATE
                """).format(control_table),
                identity,
            )
            control = cursor.fetchone()
            if control is None:
                raise RuntimeError(
                    f"Impossible de verrouiller le contrôle de publication {identity!r}"
                )

            # 3. Verrouiller à nouveau le snapshot cible et vérifier son état.
            cursor.execute(
                sql.SQL("""
                    SELECT status
                    FROM {}
                    WHERE snapshot_id = %s
                      AND domain_name = %s
                      AND publication_name = %s
                      AND scope_type = %s
                      AND scope_key = %s
                    FOR UPDATE
                """).format(snapshot_table),
                (snapshot_id, *identity),
            )
            locked_target = cursor.fetchone()
            if locked_target is None:
                raise RuntimeError(
                    f"L'identité du snapshot {snapshot_id} a changé pendant la publication."
                )

            previous_snapshot_id = control["active_snapshot_id"]

            # Publication idempotente : le pointeur cible déjà ce snapshot.
            if previous_snapshot_id == snapshot_id:
                if locked_target["status"] != settings["published_status"]:
                    raise RuntimeError(
                        "Le pointeur de publication désigne le snapshot cible, "
                        f"mais son statut est {locked_target['status']!r}."
                    )
                return

            if locked_target["status"] != settings["ready_status"]:
                raise ValueError(
                    "Seul un snapshot READY peut être publié "
                    f"(snapshot={snapshot_id}, statut={locked_target['status']!r})."
                )

            # 4. Retirer l'ancien snapshot actif, sans toucher aux autres publications.
            if previous_snapshot_id is not None:
                cursor.execute(
                    sql.SQL("""
                        UPDATE {}
                        SET status = %s
                        WHERE snapshot_id = %s
                          AND domain_name = %s
                          AND publication_name = %s
                          AND scope_type = %s
                          AND scope_key = %s
                          AND status = %s
                    """).format(snapshot_table),
                    (
                        settings["retired_status"],
                        previous_snapshot_id,
                        *identity,
                        settings["published_status"],
                    ),
                )
                if cursor.rowcount != 1:
                    raise RuntimeError(
                        "Le snapshot précédemment actif est absent ou son statut "
                        f"n'est pas {settings['published_status']!r} : {previous_snapshot_id}"
                    )

            # 5. Activer le nouveau snapshot.
            cursor.execute(
                sql.SQL("""
                    UPDATE {}
                    SET status = %s, published_at = CURRENT_TIMESTAMP,
                        error_message = NULL
                    WHERE snapshot_id = %s
                      AND domain_name = %s
                      AND publication_name = %s
                      AND scope_type = %s
                      AND scope_key = %s
                      AND status = %s
                """).format(snapshot_table),
                (
                    settings["published_status"],
                    snapshot_id,
                    *identity,
                    settings["ready_status"],
                ),
            )
            if cursor.rowcount != 1:
                raise RuntimeError(
                    f"Transition READY -> ACTIVE impossible pour {snapshot_id}"
                )

            # 6. Basculer le pointeur actif. La FK composite garantit
            #    que le snapshot appartient bien à cette publication.
            cursor.execute(
                sql.SQL("""
                    UPDATE {}
                    SET active_snapshot_id = %s,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE domain_name = %s
                      AND publication_name = %s
                      AND scope_type = %s
                      AND scope_key = %s
                """).format(control_table),
                (snapshot_id, *identity),
            )
            if cursor.rowcount != 1:
                raise RuntimeError(
                    f"Mise à jour du pointeur actif impossible pour {identity!r}"
                )
