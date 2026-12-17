
from scripts.gold.fingerprint import (
    canonical_json,
    calculate_definition_identity,
    calculate_source_fingerprint,
    remove_descriptions,
)


def make_settings():
    return {
        "definition_version": "1",
        "domain_name": "cadastre",
        "publication_name": "referentiel_cadastral",
        "scope_type": "department",
        "loading_strategy": "full_snapshot",
        "silver_schema": "silver",
        "gold_schema": "gold",
        "silver_tables": {
            "parcelles": {
                "table": "cad_parcelle",
                "description": "Description Silver",
            },
            "communes": {
                "table": "cad_communes",
            },
        },
        "gold_tables": {
            "parcelle": {
                "enabled": True,
                "source_layer": "parcelles",
                "table": "parcelle",
                "description": "Description Gold",
            },
            "commune": {
                "enabled": True,
                "source_layer": "communes",
                "table": "commune",
            },
            "objet_desactive": {
                "enabled": False,
                "source_layer": "parcelles",
                "table": "objet_desactive",
            },
        },
    }


def test_remove_descriptions_recursively():
    value = {
        "name": "objet",
        "description": "Description",
        "nested": {
            "description": "Autre description",
            "value": 10,
        },
        "items": [
            {"description": "À supprimer", "value": 20}
        ],
    }

    result = remove_descriptions(value)

    assert result == {
        "name": "objet",
        "nested": {"value": 10},
        "items": [{"value": 20}],
    }


def test_canonical_json_is_deterministic():
    assert canonical_json({"b": 2, "a": 1}) == (
        canonical_json({"a": 1, "b": 2})
    )


def test_definition_identity_is_stable():
    settings = make_settings()

    hash_1, config_1 = calculate_definition_identity(settings)
    hash_2, config_2 = calculate_definition_identity(settings)

    assert hash_1 == hash_2
    assert config_1 == config_2


def test_definition_identity_ignores_descriptions():
    settings_1 = make_settings()
    settings_2 = make_settings()

    settings_2["gold_tables"]["parcelle"]["description"] = (
        "Nouvelle description"
    )
    settings_2["silver_tables"]["parcelles"]["description"] = (
        "Nouvelle description Silver"
    )

    hash_1, _ = calculate_definition_identity(settings_1)
    hash_2, _ = calculate_definition_identity(settings_2)

    assert hash_1 == hash_2


def test_definition_identity_changes_when_mapping_changes():
    settings_1 = make_settings()
    settings_2 = make_settings()

    settings_2["gold_tables"]["parcelle"]["table"] = (
        "parcelle_modifiee"
    )

    hash_1, _ = calculate_definition_identity(settings_1)
    hash_2, _ = calculate_definition_identity(settings_2)

    assert hash_1 != hash_2


def test_source_fingerprint_is_independent_of_dict_order():
    executions_1 = {
        "parcelles": {
            "source_name": "cadastre_etalab",
            "dataset_version_id": 10,
            "content_hash": "abc123",
            "records_read": 100,
            "records_loaded": 100,
        },
        "communes": {
            "source_name": "cadastre_etalab",
            "dataset_version_id": 20,
            "content_hash": "def456",
            "records_read": 5,
            "records_loaded": 5,
        },
    }

    executions_2 = dict(reversed(list(executions_1.items())))

    assert calculate_source_fingerprint(executions_1) == (
        calculate_source_fingerprint(executions_2)
    )


def test_source_fingerprint_ignores_execution_id_when_version_exists():
    executions_1 = {
        "parcelles": {
            "dataset_version_id": 10,
            "content_hash": "abc123",
            "records_read": 100,
            "records_loaded": 100,
            "execution_id": "execution-1",
        }
    }

    executions_2 = {
        "parcelles": {
            "dataset_version_id": 10,
            "content_hash": "abc123",
            "records_read": 100,
            "records_loaded": 100,
            "execution_id": "execution-2",
        }
    }

    assert calculate_source_fingerprint(executions_1) == (
        calculate_source_fingerprint(executions_2)
    )


def test_source_fingerprint_uses_execution_id_as_fallback():
    executions_1 = {
        "parcelles": {"execution_id": "execution-1"}
    }
    executions_2 = {
        "parcelles": {"execution_id": "execution-2"}
    }

    assert calculate_source_fingerprint(executions_1) != (
        calculate_source_fingerprint(executions_2)
    )
