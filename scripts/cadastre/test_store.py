from __future__ import annotations

import copy
import sys
import uuid
from typing import Any

from psycopg.types.json import Jsonb
from scripts.cadastre import load_gold as module


ANCHOR_EXECUTION_ID = uuid.UUID(
    "984b99b0-f48b-45ca-962e-59a25b1067ee"
)
EXPECTED_ACTIVE_SNAPSHOT_ID = uuid.UUID(
    "1f9ea61e-0439-4048-accb-1b33bc249b1f"
)


def relation_from_settings(settings: dict[str, Any], key: str):
    schema, table = settings[key]
    return module.relation(schema, table)


def read_active_pointer(settings: dict[str, Any], context: dict[str, Any]):
    control_table = relation_from_settings(settings, "control_table")

    with module.get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                module.sql.SQL("""
                    SELECT active_snapshot_id
                    FROM {}
                    WHERE domain_name = %s
                      AND scope_key = %s
                """).format(control_table),
                (settings["domain_name"], context["scope_key"]),
            )
            row = cursor.fetchone()

    if row is None:
        raise RuntimeError(
            "Ligne gold_snapshot_control absente pour le scope testé."
        )
    return row[0]


def assert_no_pending_snapshots(
    settings: dict[str, Any], context: dict[str, Any]
) -> None:
    snapshot_table = relation_from_settings(settings, "snapshot_table")

    with module.get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                module.sql.SQL("""
                    SELECT snapshot_id, status
                    FROM {}
                    WHERE domain_name = %s
                      AND scope_key = %s
                      AND status IN (%s, %s)
                    ORDER BY started_at DESC
                """).format(snapshot_table),
                (
                    settings["domain_name"],
                    context["scope_key"],
                    settings["initial_status"],
                    settings["ready_status"],
                ),
            )
            rows = cursor.fetchall()

    if rows:
        raise RuntimeError(
            "Précondition non satisfaite : des snapshots BUILDING/READY "
            f"existent déjà : {rows}"
        )


def delete_test_snapshots(
    snapshot_ids: list[uuid.UUID],
    settings: dict[str, Any],
    context: dict[str, Any],
) -> None:
    if not snapshot_ids:
        return

    snapshot_table = relation_from_settings(settings, "snapshot_table")

    with module.get_connection() as connection:
        with connection.cursor() as cursor:
            for snapshot_id in reversed(snapshot_ids):
                cursor.execute(
                    module.sql.SQL("""
                        DELETE FROM {}
                        WHERE snapshot_id = %s
                          AND domain_name = %s
                          AND scope_key = %s
                          AND status <> %s
                    """).format(snapshot_table),
                    (
                        snapshot_id,
                        settings["domain_name"],
                        context["scope_key"],
                        settings["active_status"],
                    ),
                )
                if cursor.rowcount != 1:
                    raise RuntimeError(
                        "Nettoyage interrompu : snapshot de test absent, "
                        "hors scope ou ACTIVE : "
                        f"{snapshot_id} (rowcount={cursor.rowcount})."
                    )


def create_test_snapshot(
    context: dict[str, Any],
    executions: dict[str, dict[str, Any]],
    settings: dict[str, Any],
    tracked_ids: list[uuid.UUID],
) -> uuid.UUID:
    definition_hash, definition_config = (
        module.calculate_definition_identity(settings)
    )
    source_fingerprint = module.calculate_source_fingerprint(executions)

    snapshot_id = module.create_snapshot(
        context=context,
        executions=executions,
        settings=settings,
        definition_hash=definition_hash,
        source_fingerprint=source_fingerprint,
        definition_config=definition_config,
    )
    tracked_ids.append(snapshot_id)
    return snapshot_id


def expect_duplicate(
    context: dict[str, Any],
    executions: dict[str, dict[str, Any]],
    settings: dict[str, Any],
    expected_status: str,
) -> None:
    definition_hash, definition_config = (
        module.calculate_definition_identity(settings)
    )
    source_fingerprint = module.calculate_source_fingerprint(executions)

    try:
        module.create_snapshot(
            context=context,
            executions=executions,
            settings=settings,
            definition_hash=definition_hash,
            source_fingerprint=source_fingerprint,
            definition_config=definition_config,
        )
    except RuntimeError as exc:
        message = str(exc)
        if "Une construction identique existe déjà" not in message:
            raise
        if expected_status not in message:
            raise AssertionError(
                f"Le doublon a été refusé, mais le statut attendu "
                f"{expected_status!r} n'apparaît pas dans le message : {message}"
            ) from exc
        print(f"[OK] Doublon refusé pour un snapshot {expected_status}.")
        return

    raise AssertionError(
        f"create_snapshot() a accepté un doublon {expected_status}."
    )


def set_snapshot_ready(
    snapshot_id: uuid.UUID,
    settings: dict[str, Any],
) -> None:
    snapshot_table = relation_from_settings(settings, "snapshot_table")

    with module.get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                module.sql.SQL("""
                    UPDATE {}
                    SET status = %s,
                        completed_at = CURRENT_TIMESTAMP
                    WHERE snapshot_id = %s
                      AND status = %s
                """).format(snapshot_table),
                (
                    settings["ready_status"],
                    snapshot_id,
                    settings["initial_status"],
                ),
            )
            if cursor.rowcount != 1:
                raise RuntimeError(
                    f"Impossible de passer le snapshot {snapshot_id} à READY."
                )


def insert_source_fingerprint_sentinel(
    settings: dict[str, Any],
    context: dict[str, Any],
    definition_hash: str,
    definition_config: dict[str, Any],
    actual_source_fingerprint: str,
    tracked_ids: list[uuid.UUID],
) -> uuid.UUID:
    """
    Insère une ligne technique BUILDING minimale avec la même définition,
    mais une empreinte de source différente. Elle ne contient aucune ligne
    gold_snapshot_source et sera supprimée en fin de scénario.
    """
    snapshot_table = relation_from_settings(settings, "snapshot_table")
    sentinel_id = uuid.uuid4()

    alternate_fingerprint = (
        "f" * 64
        if actual_source_fingerprint != "f" * 64
        else "0" * 64
    )

    with module.get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                module.sql.SQL("""
                    INSERT INTO {} (
                        snapshot_id,
                        domain_name,
                        scope_key,
                        vintage,
                        status,
                        definition_version,
                        definition_hash,
                        source_fingerprint,
                        definition_config
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """).format(snapshot_table),
                (
                    sentinel_id,
                    settings["domain_name"],
                    context["scope_key"],
                    context["vintage"],
                    settings["initial_status"],
                    settings["definition_version"],
                    definition_hash,
                    alternate_fingerprint,
                    Jsonb(definition_config),
                ),
            )

    tracked_ids.append(sentinel_id)
    print(
        "[INFO] Sentinelle technique créée avec une empreinte source "
        "différente. Aucune provenance Silver n'a été modifiée."
    )
    return sentinel_id


def run() -> None:
    config = module.load_configuration()
    settings = module.get_settings(config)

    context, executions = module.discover_and_validate_sources(
        ANCHOR_EXECUTION_ID,
        settings,
    )

    print("=== TESTS ANTI-DOUBLON DES SNAPSHOTS GOLD ===")
    print(f"Domaine          : {settings['domain_name']}")
    print(f"Scope            : {context['scope_key']}")
    print(f"Vintage          : {context['vintage']}")
    print(f"Sources          : {len(executions)}")
    print(f"Exécution ancre  : {ANCHOR_EXECUTION_ID}")

    base_definition_hash, base_definition_config = (
        module.calculate_definition_identity(settings)
    )
    base_source_fingerprint = module.calculate_source_fingerprint(executions)

    print(f"Definition hash  : {base_definition_hash}")
    print(f"Source fingerprint: {base_source_fingerprint}")

    # Refus de démarrer si un autre chargement est en cours.
    assert_no_pending_snapshots(settings, context)

    active_pointer_before = read_active_pointer(settings, context)
    if active_pointer_before != EXPECTED_ACTIVE_SNAPSHOT_ID:
        raise RuntimeError(
            "Le pointeur actif n'est pas celui du snapshot Cadastre V4 attendu. "
            f"Valeur trouvée : {active_pointer_before}"
        )

    tracked_ids: list[uuid.UUID] = []

    try:
        # T2 : une définition différente ne bloque pas la définition réelle.
        variant_settings = copy.deepcopy(settings)
        variant_settings["definition_version"] = (
            f"{settings['definition_version']}-anti-duplicate-test"
        )
        variant_hash, variant_config = (
            module.calculate_definition_identity(variant_settings)
        )
        if variant_hash == base_definition_hash:
            raise AssertionError(
                "La variante de définition n'a pas produit une empreinte différente."
            )

        variant_id = module.create_snapshot(
            context=context,
            executions=executions,
            settings=variant_settings,
            definition_hash=variant_hash,
            source_fingerprint=base_source_fingerprint,
            definition_config=variant_config,
        )
        tracked_ids.append(variant_id)

        base_building_id = create_test_snapshot(
            context, executions, settings, tracked_ids
        )
        print(
            "[OK] T2 : définition différente, mêmes sources -> "
            "nouvelle construction autorisée."
        )

        # T1.1 : un BUILDING strictement identique doit bloquer.
        expect_duplicate(
            context, executions, settings, settings["initial_status"]
        )

        # T1.2 : un READY strictement identique doit aussi bloquer.
        set_snapshot_ready(base_building_id, settings)
        expect_duplicate(
            context, executions, settings, settings["ready_status"]
        )

        # Nettoyage intermédiaire pour isoler T3 et T4.
        delete_test_snapshots(tracked_ids, settings, context)
        tracked_ids.clear()
        print("[INFO] Snapshots du scénario T1/T2 nettoyés.")

        # T3 : même définition, empreinte source préexistante différente.
        insert_source_fingerprint_sentinel(
            settings=settings,
            context=context,
            definition_hash=base_definition_hash,
            definition_config=base_definition_config,
            actual_source_fingerprint=base_source_fingerprint,
            tracked_ids=tracked_ids,
        )

        create_test_snapshot(context, executions, settings, tracked_ids)
        print(
            "[OK] T3 : même définition, source préexistante différente -> "
            "nouvelle construction autorisée."
        )

        delete_test_snapshots(tracked_ids, settings, context)
        tracked_ids.clear()
        print("[INFO] Snapshots du scénario T3 nettoyés.")

        # T4 : le snapshot ACTIVE existant ne bloque pas une construction.
        create_test_snapshot(context, executions, settings, tracked_ids)
        print(
            "[OK] T4 : présence du snapshot ACTIVE existant -> "
            "nouvelle construction autorisée."
        )

    finally:
        # Nettoyage même si un test échoue.
        delete_test_snapshots(tracked_ids, settings, context)

        active_pointer_after = read_active_pointer(settings, context)
        if active_pointer_after != active_pointer_before:
            raise RuntimeError(
                "ALERTE : le pointeur actif a changé pendant les tests. "
                f"Avant={active_pointer_before}, après={active_pointer_after}"
            )

        print("[OK] Nettoyage des snapshots techniques terminé.")
        print(f"[OK] Pointeur actif inchangé : {active_pointer_after}")

    print()
    print("BILAN : tous les scénarios anti-doublon sont validés.")


if __name__ == "__main__":
    try:
        run()
    except Exception as exc:
        print(f"[ECHEC] {type(exc).__name__}: {exc}", file=sys.stderr)
        raise
