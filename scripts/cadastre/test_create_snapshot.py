
import uuid
import hashlib
import json
from scripts.cadastre.load_gold import (
    load_configuration,
    get_settings,
    discover_and_validate_sources,
    validate_silver_layer_counts,
    calculate_definition_identity,
    calculate_source_fingerprint,
    create_snapshot,
)


def main():
    # 1. Charger la configuration
    config = load_configuration()
    settings = get_settings(config)

    # 2. Exécution Cadastre connue
    anchor_execution_id = uuid.UUID(
        "984b99b0-f48b-45ca-962e-59a25b1067ee"
    )

    # 3. Découvrir et valider les sources Silver
    context, executions = discover_and_validate_sources(
        anchor_execution_id,
        settings,
    )

    validate_silver_layer_counts(executions, settings)

    # 4. Calculer les identités
    definition_hash, definition_config = calculate_definition_identity(
        settings
    )


    definition_hash = hashlib.sha256(
        json.dumps(
            definition_config,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            default=str,
        ).encode("utf-8")
    ).hexdigest()

    source_fingerprint = calculate_source_fingerprint(executions)
    source_fingerprint = hashlib.sha256(
    (
        source_fingerprint + "-test-different-sources"
    ).encode("utf-8")
    ).hexdigest()
    # 5. Créer le snapshot de test
    try:
        snapshot_id = create_snapshot(
            context=context,
            executions=executions,
            settings=settings,
            definition_hash=definition_hash,
            source_fingerprint=source_fingerprint,
            definition_config=definition_config,
        )

    except RuntimeError as exc:
        if "construction identique existe déjà" in str(exc):
            print("\nTEST ANTI-DOUBLON RÉUSSI")
            print("Création refusée :", exc)
            return

        raise

    # 6. Afficher uniquement en cas de création effective
    print("\nSNAPSHOT DE TEST CRÉÉ")
    print("Snapshot ID        :", snapshot_id)
    print("Status             :", settings["initial_status"])
    print("Definition version :", settings["definition_version"])
    print("Definition hash    :", definition_hash)
    print("Source fingerprint :", source_fingerprint)
    print("Silver executions  :", len(executions))


if __name__ == "__main__":
    main()
