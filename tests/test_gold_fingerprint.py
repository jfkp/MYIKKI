
import copy

import pytest

from scripts.gold.config import normalize_gold_config
from scripts.gold.source.fingerprint import (
    FingerprintError,
    calculate_definition_identity,
    calculate_source_fingerprint,
)


def make_config():
    return normalize_gold_config({
        "contract": {
            "name": "gold",
            "version": "2.0",
        },
        "metadata": {
            "ingestion_execution_table": "meta.ingestion_execution",
            "snapshot_tables": {},
        },
        "silver": {
            "reader": {
                "adapter": "postgres",
            },
            "tables": {
                "parcelles": {
                    "source_layer": "parcelles",
                    "table": "cad_parcelles",
                    "columns": {
                        "id": {"type": "text"},
                        "geometry": {"type": "geometry"},
                    },
                },
                "unused_layer": {
                    "source_layer": "unused_layer",
                    "table": "unused_table",
                    "columns": {
                        "id": {"type": "text"},
                    },
                },
            },
        },
        "gold": {
            "objects": {
                "parcelle": {
                    "source_layer": "parcelles",
                    "loader": "insert_select",
                    "table": "parcelle",
                    "load_order": 1,
                    "columns": {
                        "id": {
                            "source": "silver.id",
                            "nullable": False,
                        },
                    },
                },
            },
        },
        "target": {
            "domain": {
                "name": "cadastre",
                "publication_name": "default",
                "scope_type": "department",
            },
            "silver_schema": "silver",
            "gold_schema": "gold",
            "metadata_schema": "meta",
        },
        "transformations": {
            "definitions": {},
            "geometry_policy": {},
        },
        "quality": {
            "checks": [],
            "validation": {},
            "rejection_policy": {},
        },
        "publication": {
            "snapshot": {
                "definition_version": "1.0",
            },
        },
    })


def test_definition_identity_is_deterministic():
    config = make_config()

    hash_1, definition_1 = calculate_definition_identity(config)
    hash_2, definition_2 = calculate_definition_identity(config)

    assert hash_1 == hash_2
    assert definition_1 == definition_2
    assert len(hash_1) == 64


def test_documentation_changes_do_not_change_identity():
    raw = make_config().raw
    modified = copy.deepcopy(raw)

    modified["gold"]["objects"]["parcelle"]["description"] = (
        "Nouvelle description documentaire"
    )
    modified["silver"]["tables"]["parcelles"]["description"] = (
        "Documentation modifiée"
    )

    hash_1, _ = calculate_definition_identity(
        normalize_gold_config(raw)
    )
    hash_2, _ = calculate_definition_identity(
        normalize_gold_config(modified)
    )

    assert hash_1 == hash_2


def test_unused_silver_definition_does_not_change_identity():
    raw = make_config().raw
    modified = copy.deepcopy(raw)

    modified["silver"]["tables"]["unused_layer"]["table"] = (
        "another_unused_table"
    )

    hash_1, _ = calculate_definition_identity(
        normalize_gold_config(raw)
    )
    hash_2, _ = calculate_definition_identity(
        normalize_gold_config(modified)
    )

    assert hash_1 == hash_2


def test_used_silver_definition_changes_identity():
    raw = make_config().raw
    modified = copy.deepcopy(raw)

    modified["silver"]["tables"]["parcelles"]["table"] = (
        "cad_parcelles_v2"
    )

    hash_1, _ = calculate_definition_identity(
        normalize_gold_config(raw)
    )
    hash_2, _ = calculate_definition_identity(
        normalize_gold_config(modified)
    )

    assert hash_1 != hash_2


def test_domain_scope_changes_identity():
    raw = make_config().raw
    modified = copy.deepcopy(raw)

    modified["target"]["domain"]["scope_type"] = "commune"

    hash_1, _ = calculate_definition_identity(
        normalize_gold_config(raw)
    )
    hash_2, _ = calculate_definition_identity(
        normalize_gold_config(modified)
    )

    assert hash_1 != hash_2


def test_quality_checks_change_identity():
    raw = make_config().raw
    modified = copy.deepcopy(raw)

    modified["quality"]["checks"] = [
        {
            "name": "parcelle_id_not_null",
            "object": "parcelle",
            "type": "not_null",
            "column": "id",
            "enabled": False,
        }
    ]

    hash_1, _ = calculate_definition_identity(
        normalize_gold_config(raw)
    )
    hash_2, _ = calculate_definition_identity(
        normalize_gold_config(modified)
    )

    assert hash_1 != hash_2


def test_no_enabled_object_is_rejected():
    raw = make_config().raw
    modified = copy.deepcopy(raw)

    modified["gold"]["objects"]["parcelle"]["enabled"] = False

    config = normalize_gold_config(modified)

    with pytest.raises(
        FingerprintError,
        match="without enabled Gold objects",
    ):
        calculate_definition_identity(config)


def test_source_fingerprint_ignores_execution_id_when_version_exists():
    executions_1 = {
        "parcelles": {
            "source_name": "cadastre",
            "dataset_version_id": 10,
            "content_hash": "abc",
            "records_read": 100,
            "records_loaded": 100,
            "execution_id": "execution-1",
        }
    }

    executions_2 = copy.deepcopy(executions_1)
    executions_2["parcelles"]["execution_id"] = "execution-2"

    assert calculate_source_fingerprint(executions_1) == (
        calculate_source_fingerprint(executions_2)
    )


def test_source_fingerprint_uses_execution_id_without_stable_identity():
    executions_1 = {
        "parcelles": {
            "source_name": "cadastre",
            "dataset_version_id": None,
            "content_hash": None,
            "records_read": 100,
            "records_loaded": 100,
            "execution_id": "execution-1",
        }
    }

    executions_2 = copy.deepcopy(executions_1)
    executions_2["parcelles"]["execution_id"] = "execution-2"

    assert calculate_source_fingerprint(executions_1) != (
        calculate_source_fingerprint(executions_2)
    )


def test_source_fingerprint_is_deterministic():
    executions = {
        "parcelles": {
            "source_name": "cadastre",
            "dataset_version_id": 10,
            "content_hash": "abc",
            "records_read": 100,
            "records_loaded": 100,
        },
    }

    assert calculate_source_fingerprint(executions) == (
        calculate_source_fingerprint(executions)
    )
