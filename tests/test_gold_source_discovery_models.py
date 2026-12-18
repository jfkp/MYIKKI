
from uuid import uuid4

import pytest

from scripts.gold.source.discovery_models import (
    SourceDiscoveryContext,
    SourceDiscoveryPolicy,
    SourceDiscoveryResult,
)


def test_policy_accepts_valid_configuration():
    policy = SourceDiscoveryPolicy(
        source_name="cadastre_etalab",
        expected_scope_type="department",
        required_layers=("parcelles", "communes"),
        allowed_scope_codes=("34",),
    )

    assert policy.required_layers == ("parcelles", "communes")


def test_policy_rejects_empty_source_name():
    with pytest.raises(ValueError, match="source_name"):
        SourceDiscoveryPolicy(
            source_name="",
            expected_scope_type="department",
            required_layers=("parcelles",),
        )


def test_policy_rejects_duplicate_layers():
    with pytest.raises(ValueError, match="duplicates"):
        SourceDiscoveryPolicy(
            source_name="cadastre_etalab",
            expected_scope_type="department",
            required_layers=("parcelles", "parcelles"),
        )


def test_context_accepts_valid_values():
    context = SourceDiscoveryContext(
        source_name="cadastre_etalab",
        country_code="FR",
        scope_type="department",
        scope_code="34",
        scope_key="department:34",
        vintage="2026-09-01",
        anchor_acquisition_id=uuid4(),
    )

    assert context.scope_key == "department:34"


def test_context_rejects_missing_vintage():
    with pytest.raises(ValueError, match="vintage"):
        SourceDiscoveryContext(
            source_name="cadastre_etalab",
            country_code="FR",
            scope_type="department",
            scope_code="34",
            scope_key="department:34",
            vintage=None,
        )


def test_result_exposes_execution_ids_by_layer():
    execution_id = uuid4()

    result = SourceDiscoveryResult(
        anchor_execution={"execution_id": execution_id},
        context=SourceDiscoveryContext(
            source_name="cadastre_etalab",
            country_code="FR",
            scope_type="department",
            scope_code="34",
            scope_key="department:34",
            vintage="2026-09-01",
        ),
        executions={
            "parcelles": {
                "layer_name": "parcelles",
                "execution_id": execution_id,
            }
        },
    )

    assert result.execution_ids["parcelles"] == execution_id


def test_result_rejects_layer_mismatch():
    with pytest.raises(ValueError, match="mismatch"):
        SourceDiscoveryResult(
            anchor_execution={"execution_id": uuid4()},
            context=SourceDiscoveryContext(
                source_name="cadastre_etalab",
                country_code="FR",
                scope_type="department",
                scope_code="34",
                scope_key="department:34",
                vintage="2026-09-01",
            ),
            executions={
                "parcelles": {
                    "layer_name": "communes",
                    "execution_id": uuid4(),
                }
            },
        )


def test_result_rejects_empty_executions():
    with pytest.raises(ValueError, match="No Silver execution"):
        SourceDiscoveryResult(
            anchor_execution={"execution_id": uuid4()},
            context=SourceDiscoveryContext(
                source_name="cadastre_etalab",
                country_code="FR",
                scope_type="department",
                scope_code="34",
                scope_key="department:34",
                vintage="2026-09-01",
            ),
            executions={},
        )
