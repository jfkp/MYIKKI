from __future__ import annotations

import argparse
import hashlib
import logging
import sys
import uuid
from pathlib import Path
from typing import Any

from psycopg import sql
from psycopg.rows import dict_row

# Compatibilité avec : python -m scripts.cadastre.recover_snapshots
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.common.config_loader import load_yaml
from scripts.common.database import get_connection
from scripts.common.paths import CADASTRE_INGESTION_CONFIG
from scripts.cadastre.load_gold import get_settings, relation, snapshot_lock_key

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger("cadastre-snapshot-recovery")


def load_settings() -> dict[str, Any]:
    return get_settings(load_yaml(CADASTRE_INGESTION_CONFIG))


def find_candidates(
    settings: dict[str, Any],
    older_than_hours: int,
    snapshot_id: uuid.UUID | None = None,
) -> list[dict[str, Any]]:
    snapshot_schema, snapshot_name = settings["snapshot_table"]
    snapshot_table = relation(snapshot_schema, snapshot_name)

    query = sql.SQL("""
        SELECT
            snapshot_id,
            domain_name,
            scope_key,
            status,
            started_at,
            CURRENT_TIMESTAMP - started_at AS age
        FROM {}
        WHERE domain_name = %s
          AND status = %s
          AND started_at <= CURRENT_TIMESTAMP - (%s * INTERVAL '1 hour')
          AND (%s::uuid IS NULL OR snapshot_id = %s::uuid)
        ORDER BY started_at
    """).format(snapshot_table)

    with get_connection() as connection, connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            query,
            (
                settings["domain_name"],
                settings["initial_status"],
                older_than_hours,
                snapshot_id,
                snapshot_id,
            ),
        )
        return cursor.fetchall()


def inspect_or_recover_candidate(
    candidate: dict[str, Any],
    settings: dict[str, Any],
    older_than_hours: int,
    apply: bool,
) -> str:
    snapshot_id = candidate["snapshot_id"]
    lock_key = snapshot_lock_key(snapshot_id)
    snapshot_schema, snapshot_name = settings["snapshot_table"]
    snapshot_table = relation(snapshot_schema, snapshot_name)

    with get_connection() as connection:
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT pg_try_advisory_lock(%s)",
                    (lock_key,),
                )
                lock_acquired = cursor.fetchone()[0]

            if not lock_acquired:
                return "ACTIVE_BUILD"

            if not apply:
                return "RECOVERABLE"

            update_query = sql.SQL("""
                UPDATE {}
                SET
                    status = %s,
                    completed_at = CURRENT_TIMESTAMP,
                    error_message = %s
                WHERE snapshot_id = %s
                  AND status = %s
                  AND started_at <= CURRENT_TIMESTAMP - (%s * INTERVAL '1 hour')
                RETURNING snapshot_id
            """).format(snapshot_table)

            reason = (
                "Récupération administrative : snapshot BUILDING ancien "
                f"d'au moins {older_than_hours} heures, sans verrou de construction actif."
            )

            with connection.cursor() as cursor:
                cursor.execute(
                    update_query,
                    (
                        settings["failed_status"],
                        reason[:8000],
                        snapshot_id,
                        settings["initial_status"],
                        older_than_hours,
                    ),
                )
                updated = cursor.fetchone()

            return "MARKED_FAILED" if updated else "STATE_CHANGED"

        finally:
            # Libération explicite avant fermeture de la connexion.
            # Si le processus ou la connexion disparaît, PostgreSQL libère
            # automatiquement le verrou de session.
            try:
                with connection.cursor() as cursor:
                    cursor.execute(
                        "SELECT pg_advisory_unlock(%s)",
                        (lock_key,),
                    )
                    cursor.fetchone()
            except Exception:
                logger.exception(
                    "Impossible de libérer explicitement le verrou du snapshot %s",
                    snapshot_id,
                )


def run(
    older_than_hours: int = 24,
    apply: bool = False,
    snapshot_id: uuid.UUID | None = None,
) -> int:
    if older_than_hours < 1:
        raise ValueError("--older-than-hours doit être supérieur ou égal à 1.")

    settings = load_settings()
    candidates = find_candidates(settings, older_than_hours, snapshot_id)

    print("=== DIAGNOSTIC DES SNAPSHOTS BUILDING ===")
    print(f"Domaine          : {settings['domain_name']}")
    print(f"Seuil            : {older_than_hours} heure(s)")
    print(f"Mode             : {'APPLICATION' if apply else 'DIAGNOSTIC'}")
    print(f"Candidats        : {len(candidates)}")

    if not candidates:
        print("Aucun snapshot BUILDING ne dépasse le seuil.")
        return 0

    counts = {
        "ACTIVE_BUILD": 0,
        "RECOVERABLE": 0,
        "MARKED_FAILED": 0,
        "STATE_CHANGED": 0,
    }

    for candidate in candidates:
        snapshot_id_value = candidate["snapshot_id"]
        result = inspect_or_recover_candidate(
            candidate,
            settings,
            older_than_hours,
            apply,
        )
        counts[result] += 1

        if result == "ACTIVE_BUILD":
            label = "CONSTRUCTION ACTIVE - aucune modification"
        elif result == "RECOVERABLE":
            label = "RÉCUPÉRABLE - aucune modification (ajouter --apply)"
        elif result == "MARKED_FAILED":
            label = "PASSÉ À FAILED"
        else:
            label = "ÉTAT MODIFIÉ ENTRE-TEMPS - aucune modification"

        print(
            f"[{label}] {snapshot_id_value} | "
            f"{candidate['domain_name']}/{candidate['scope_key']} | "
            f"début={candidate['started_at']} | âge={candidate['age']}"
        )

    print("\n=== BILAN ===")
    print(f"Constructions encore verrouillées : {counts['ACTIVE_BUILD']}")
    if apply:
        print(f"Snapshots passés à FAILED         : {counts['MARKED_FAILED']}")
    else:
        print(f"Snapshots récupérables            : {counts['RECOVERABLE']}")
        print("Aucune donnée n'a été modifiée.")
    print(f"États modifiés entre lecture/test  : {counts['STATE_CHANGED']}")

    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Diagnostic et récupération contrôlée des snapshots Cadastre abandonnés."
    )
    parser.add_argument(
        "--older-than-hours",
        type=int,
        default=24,
        help="Âge minimal d'un snapshot BUILDING (défaut : 24 heures).",
    )
    parser.add_argument(
        "--snapshot-id",
        help="Limiter le traitement à un snapshot précis (le seuil d'âge reste appliqué).",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Passer à FAILED les snapshots anciens dont le verrou de construction est libre.",
    )
    args = parser.parse_args()

    try:
        target_id = uuid.UUID(args.snapshot_id) if args.snapshot_id else None
        return run(
            older_than_hours=args.older_than_hours,
            apply=args.apply,
            snapshot_id=target_id,
        )
    except Exception:
        logger.exception("Échec du diagnostic/rétablissement des snapshots.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
