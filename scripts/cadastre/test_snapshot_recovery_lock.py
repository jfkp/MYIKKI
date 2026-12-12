from __future__ import annotations

import sys
import uuid
import logging
from pathlib import Path
from typing import Any

# Compatibilité avec : python -m scripts.cadastre.test_snapshot_recovery_lock
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.common.database import get_connection
from scripts.cadastre import load_gold as gold
from scripts.cadastre import recover_snapshots as recovery


ANCHOR_EXECUTION_ID = uuid.UUID(
    "984b99b0-f48b-45ca-962e-59a25b1067ee"
)

TEST_AGE_HOURS = 2


def get_active_pointer(settings: dict[str, Any], scope_key: str):
    control_schema, control_name = settings["control_table"]
    control_table = gold.relation(control_schema, control_name)

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                gold.sql.SQL("""
                    SELECT active_snapshot_id
                    FROM {}
                    WHERE domain_name = %s
                      AND scope_key = %s
                """).format(control_table),
                (settings["domain_name"], scope_key),
            )
            row = cursor.fetchone()

    if row is None:
        raise RuntimeError(
            f"Ligne de contrôle absente : "
            f"{settings['domain_name']}/{scope_key}"
        )

    return row[0]


def get_snapshot_status(settings: dict[str, Any], snapshot_id: uuid.UUID):
    snapshot_schema, snapshot_name = settings["snapshot_table"]
    snapshot_table = gold.relation(snapshot_schema, snapshot_name)

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                gold.sql.SQL("""
                    SELECT status, started_at
                    FROM {}
                    WHERE snapshot_id = %s
                """).format(snapshot_table),
                (snapshot_id,),
            )
            return cursor.fetchone()


def backdate_test_snapshot(
    settings: dict[str, Any],
    snapshot_id: uuid.UUID,
    older_than_hours: int,
) -> None:
    snapshot_schema, snapshot_name = settings["snapshot_table"]
    snapshot_table = gold.relation(snapshot_schema, snapshot_name)

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                gold.sql.SQL("""
                    UPDATE {}
                    SET started_at =
                        CURRENT_TIMESTAMP - (%s * INTERVAL '1 hour')
                    WHERE snapshot_id = %s
                      AND status = %s
                """).format(snapshot_table),
                (
                    older_than_hours + 1,
                    snapshot_id,
                    settings["initial_status"],
                ),
            )

            if cursor.rowcount != 1:
                raise RuntimeError(
                    "Impossible de vieillir le snapshot technique de test."
                )


def cleanup_test_snapshot(
    settings: dict[str, Any],
    snapshot_id: uuid.UUID,
) -> None:
    row = get_snapshot_status(settings, snapshot_id)

    if row is None:
        return

    status = row[0]

    if status == settings["initial_status"]:
        gold.mark_snapshot_failed(
            snapshot_id,
            "TEST TECHNIQUE - vérification du verrou advisory de récupération",
            settings,
        )
        print("[OK] Snapshot technique passé à FAILED après le test.")

    elif status == settings["failed_status"]:
        print("[INFO] Snapshot technique déjà FAILED.")

    else:
        raise RuntimeError(
            f"État inattendu pendant le nettoyage : {snapshot_id} ({status}). "
            "Aucune transition automatique appliquée."
        )


def run() -> int:
    settings = gold.get_settings(gold.load_configuration())

    context, executions = gold.discover_and_validate_sources(
        ANCHOR_EXECUTION_ID,
        settings,
    )

    definition_hash, definition_config = (
        gold.calculate_definition_identity(settings)
    )
    source_fingerprint = gold.calculate_source_fingerprint(executions)

    test_snapshot_id = uuid.uuid4()
    snapshot_created = False
    active_before = get_active_pointer(settings, context["scope_key"])

    print("=== TEST INTÉGRÉ DU VERROU DE RÉCUPÉRATION ===")
    print(f"Domaine          : {settings['domain_name']}")
    print(f"Scope            : {context['scope_key']}")
    print(f"Snapshot de test : {test_snapshot_id}")
    print(f"Ancienneté simulée : {TEST_AGE_HOURS + 1} heures")
    print(f"Pointeur actif   : {active_before}")
    print()

    try:
        # Le verrou de construction est maintenu sur une connexion dédiée.
        with gold.snapshot_build_lock(test_snapshot_id):
            gold.create_snapshot(
                context=context,
                executions=executions,
                settings=settings,
                definition_hash=definition_hash,
                source_fingerprint=source_fingerprint,
                definition_config=definition_config,
                snapshot_id=test_snapshot_id,
            )
            snapshot_created = True

            backdate_test_snapshot(
                settings,
                test_snapshot_id,
                TEST_AGE_HOURS,
            )

            candidates = recovery.find_candidates(
                settings=settings,
                older_than_hours=TEST_AGE_HOURS,
                snapshot_id=test_snapshot_id,
            )

            if len(candidates) != 1:
                raise AssertionError(
                    "Le snapshot technique ancien aurait dû être candidat. "
                    f"Candidats trouvés : {len(candidates)}"
                )

            print("[OK] Snapshot BUILDING ancien détecté par le diagnostic.")

            # apply=True est volontaire : le test prouve que le verrou
            # protège réellement contre une récupération, même en mode apply.
            result = recovery.inspect_or_recover_candidate(
                candidate=candidates[0],
                settings=settings,
                older_than_hours=TEST_AGE_HOURS,
                apply=True,
            )

            if result != "ACTIVE_BUILD":
                raise AssertionError(
                    "La récupération aurait dû détecter le verrou actif. "
                    f"Résultat obtenu : {result}"
                )

            print("[OK] Le récupérateur détecte ACTIVE_BUILD.")
            print("[OK] Aucune transition vers FAILED n'a été effectuée.")

            row = get_snapshot_status(settings, test_snapshot_id)

            if row is None or row[0] != settings["initial_status"]:
                raise AssertionError(
                    "Le snapshot n'est plus BUILDING après le test."
                )

            print("[OK] Le snapshot reste BUILDING pendant la construction.")

        # À cet endroit, le verrou de construction est libéré.
        print("[OK] Le verrou de construction a été libéré.")

        active_after = get_active_pointer(settings, context["scope_key"])

        if active_after != active_before:
            raise AssertionError(
                "Le pointeur actif a changé pendant le test : "
                f"{active_before} -> {active_after}"
            )

        print("[OK] Le pointeur actif est inchangé.")

    finally:
        if snapshot_created:
            cleanup_test_snapshot(settings, test_snapshot_id)

    print()
    print("VERIFICATION INTEGREE DU VERROU : SUCCESS")
    return 0


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )
    try:
        raise SystemExit(run())
    except Exception:
        logging.exception("Échec du test intégré du verrou advisory.")
        raise
