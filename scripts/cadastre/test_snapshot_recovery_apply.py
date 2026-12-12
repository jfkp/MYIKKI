from __future__ import annotations

import logging
import sys
import uuid
from pathlib import Path
from typing import Any

# Compatibilité avec : python -m scripts.cadastre.test_snapshot_recovery_apply
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.common.database import get_connection
from scripts.cadastre import load_gold as gold
from scripts.cadastre import recover_snapshots as recovery


ANCHOR_EXECUTION_ID = uuid.UUID(
    "984b99b0-f48b-45ca-962e-59a25b1067ee"
)

# Le récupérateur utilise un seuil de 24 h par défaut.
TEST_AGE_HOURS = 24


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


def get_snapshot_state(settings: dict[str, Any], snapshot_id: uuid.UUID):
    snapshot_schema, snapshot_name = settings["snapshot_table"]
    snapshot_table = gold.relation(snapshot_schema, snapshot_name)

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                gold.sql.SQL("""
                    SELECT status, started_at, completed_at, error_message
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
                      AND domain_name = %s
                      AND status = %s
                """).format(snapshot_table),
                (
                    older_than_hours + 1,
                    snapshot_id,
                    settings["domain_name"],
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
    row = get_snapshot_state(settings, snapshot_id)
    if row is None:
        return

    status = row[0]
    if status == settings["initial_status"]:
        gold.mark_snapshot_failed(
            snapshot_id,
            "TEST TECHNIQUE - nettoyage après test de récupération effective",
            settings,
        )
        print("[INFO] Snapshot technique passé à FAILED pendant le nettoyage.")
    elif status == settings["failed_status"]:
        print("[OK] Snapshot technique conservé en FAILED.")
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

    print("=== TEST DE RÉCUPÉRATION EFFECTIVE D'UN SNAPSHOT ABANDONNÉ ===")
    print(f"Domaine            : {settings['domain_name']}")
    print(f"Scope              : {context['scope_key']}")
    print(f"Snapshot technique : {test_snapshot_id}")
    print(f"Seuil récupérateur : {TEST_AGE_HOURS} heures")
    print(f"Ancienneté simulée : {TEST_AGE_HOURS + 1} heures")
    print(f"Pointeur actif     : {active_before}")
    print()

    try:
        # Création volontaire sans snapshot_build_lock :
        # cela simule un BUILDING abandonné après disparition du processus.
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
        print("[OK] Snapshot technique créé en BUILDING, sans verrou advisory.")

        backdate_test_snapshot(
            settings,
            test_snapshot_id,
            TEST_AGE_HOURS,
        )
        print("[OK] Ancienneté simulée au-delà du seuil de récupération.")

        candidates = recovery.find_candidates(
            settings=settings,
            older_than_hours=TEST_AGE_HOURS,
            snapshot_id=test_snapshot_id,
        )
        if len(candidates) != 1:
            raise AssertionError(
                "Le snapshot technique devrait être l'unique candidat. "
                f"Candidats trouvés : {len(candidates)}"
            )

        candidate = candidates[0]
        if candidate["domain_name"] != settings["domain_name"]:
            raise AssertionError(
                "Le récupérateur a retourné un snapshot d'un autre domaine."
            )
        print("[OK] Le récupérateur identifie le snapshot du domaine Cadastre.")

        # Étape 1 : diagnostic strictement sans écriture.
        dry_result = recovery.inspect_or_recover_candidate(
            candidate=candidate,
            settings=settings,
            older_than_hours=TEST_AGE_HOURS,
            apply=False,
        )
        if dry_result != "RECOVERABLE":
            raise AssertionError(
                "Le diagnostic devait retourner RECOVERABLE. "
                f"Résultat obtenu : {dry_result}"
            )

        state_after_dry = get_snapshot_state(settings, test_snapshot_id)
        if state_after_dry is None or state_after_dry[0] != settings["initial_status"]:
            raise AssertionError(
                "Le mode diagnostic a modifié l'état du snapshot."
            )
        print("[OK] Diagnostic : RECOVERABLE, sans modification de l'état.")

        # Étape 2 : application ciblée sur ce seul snapshot.
        apply_result = recovery.inspect_or_recover_candidate(
            candidate=candidate,
            settings=settings,
            older_than_hours=TEST_AGE_HOURS,
            apply=True,
        )
        if apply_result != "MARKED_FAILED":
            raise AssertionError(
                "L'application devait retourner MARKED_FAILED. "
                f"Résultat obtenu : {apply_result}"
            )

        state_after_apply = get_snapshot_state(settings, test_snapshot_id)
        if state_after_apply is None:
            raise AssertionError("Le snapshot technique a disparu.")
        if state_after_apply[0] != settings["failed_status"]:
            raise AssertionError(
                "Le snapshot n'est pas passé à FAILED : "
                f"{state_after_apply[0]}"
            )
        if state_after_apply[2] is None:
            raise AssertionError(
                "completed_at n'a pas été renseigné lors de la récupération."
            )
        if not state_after_apply[3]:
            raise AssertionError(
                "error_message n'explique pas la récupération administrative."
            )
        print("[OK] Application : BUILDING -> FAILED.")
        print("[OK] completed_at et error_message renseignés.")

        active_after = get_active_pointer(settings, context["scope_key"])
        if active_after != active_before:
            raise AssertionError(
                "Le pointeur actif a changé pendant le test : "
                f"{active_before} -> {active_after}"
            )
        print("[OK] Le pointeur ACTIVE est inchangé.")

    finally:
        if snapshot_created:
            cleanup_test_snapshot(settings, test_snapshot_id)

    print()
    print("TEST DE RÉCUPÉRATION EFFECTIVE : SUCCESS")
    return 0


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )
    try:
        raise SystemExit(run())
    except Exception:
        logging.exception("Échec du test de récupération effective.")
        raise
