
from uuid import uuid4

import pytest

from scripts.gold.source.discovery import (
    SourceDiscovery,
    SourceDiscoveryError,
)
from scripts.gold.source.discovery_models import SourceDiscoveryPolicy


def make_execution(
    *,
    layer="parcelles",
    status="SUCCESS",
    scope_code="34",
    country_code="FR",
    scope_type="department",
    vintage="2026-09-01",
    source_name="cadastre_etalab",
    records_read=100,
    records_loaded=100,
):
    acquisition_id = uuid4()

    return {
        "execution_id": uuid4(),
        "status": status,
        "layer_name": layer,
        "scope_code": scope_code,
        "country_code": country_code,
        "scope_type": scope_type,
        "records_read": records_read,
        "records_loaded": records_loaded,
        "started_at": "2026-09-01T09:00:00Z",
        "completed_at": "2026-09-01T10:00:00Z",
        "acquisition_dataset_id": uuid4(),
        "acquisition_id": acquisition_id,
        "acquisition_source_name": source_name,
        "acquisition_vintage": vintage,
        "acquisition_scope_type": scope_type,
        "acquisition_scope_codes": [scope_code],
        "global_acquisition_status": "SUCCESS",
        "resource_acquisition_status": "SUCCESS",
        "acquisition_sha256": "abc123",
        "dataset_version_id": 1,
        "source_name": source_name,
        "vintage": vintage,
        "content_hash": "abc123",
    }


class FakeRepository:
    def __init__(self, anchor, candidates):
        self.anchor = anchor
        self.candidates = candidates
        self.anchor_calls = []
        self.scope_calls = []

    def get_execution(self, execution_id):
        self.anchor_calls.append(execution_id)
        return self.anchor

    def get_scope_executions(self, anchor):
        self.scope_calls.append(anchor)
        return self.candidates


@pytest.fixture
def policy():
    return SourceDiscoveryPolicy(
        source_name="cadastre_etalab",
        expected_scope_type="department",
        required_layers=("parcelles", "communes"),
        allowed_scope_codes=("34",),
    )


def test_discovery_selects_one_execution_per_required_layer(policy):
    anchor = make_execution(layer="parcelles")
    parcelles = make_execution(layer="parcelles")
    communes = make_execution(layer="communes")
    unrelated = make_execution(layer="batiments")

    repository = FakeRepository(
        anchor,
        [parcelles, communes, unrelated],
    )

    result = SourceDiscovery(repository).discover(
        anchor["execution_id"],
        policy,
    )

    assert set(result.executions) == {"parcelles", "communes"}
    assert result.executions["parcelles"]["execution_id"] == (
        parcelles["execution_id"]
    )
    assert result.executions["communes"]["execution_id"] == (
        communes["execution_id"]
    )
    assert "batiments" not in result.executions


def test_discovery_falls_back_to_older_valid_execution(policy):
    anchor = make_execution(layer="parcelles")

    newest_invalid = make_execution(
        layer="parcelles",
        status="FAILED",
    )
    older_valid = make_execution(layer="parcelles")
    communes = make_execution(layer="communes")

    repository = FakeRepository(
        anchor,
        [newest_invalid, older_valid, communes],
    )

    result = SourceDiscovery(repository).discover(
        anchor["execution_id"],
        policy,
    )

    assert result.executions["parcelles"]["execution_id"] == (
        older_valid["execution_id"]
    )


def test_discovery_uses_repository_candidate_order(policy):
    anchor = make_execution(layer="parcelles")
    first = make_execution(layer="parcelles")
    second = make_execution(layer="parcelles")
    communes = make_execution(layer="communes")

    repository = FakeRepository(
        anchor,
        [first, second, communes],
    )

    result = SourceDiscovery(repository).discover(
        anchor["execution_id"],
        policy,
    )

    assert result.executions["parcelles"]["execution_id"] == (
        first["execution_id"]
    )


def test_discovery_rejects_invalid_anchor(policy):
    anchor = make_execution(status="FAILED")
    repository = FakeRepository(anchor, [])

    with pytest.raises(
        SourceDiscoveryError,
        match="Anchor execution is not eligible",
    ):
        SourceDiscovery(repository).discover(
            anchor["execution_id"],
            policy,
        )


def test_discovery_rejects_anchor_id_mismatch(policy):
    anchor = make_execution()
    repository = FakeRepository(anchor, [])

    with pytest.raises(
        SourceDiscoveryError,
        match="different execution_id",
    ):
        SourceDiscovery(repository).discover(uuid4(), policy)


def test_discovery_rejects_missing_required_layer(policy):
    anchor = make_execution(layer="parcelles")
    repository = FakeRepository(
        anchor,
        [make_execution(layer="parcelles")],
    )

    with pytest.raises(
        SourceDiscoveryError,
        match="communes",
    ):
        SourceDiscovery(repository).discover(
            anchor["execution_id"],
            policy,
        )


def test_discovery_rejects_candidates_from_another_scope(policy):
    anchor = make_execution(layer="parcelles")
    parcelles = make_execution(layer="parcelles")
    communes_wrong_scope = make_execution(
        layer="communes",
        scope_code="30",
    )

    repository = FakeRepository(
        anchor,
        [parcelles, communes_wrong_scope],
    )

    with pytest.raises(
        SourceDiscoveryError,
        match="communes",
    ):
        SourceDiscovery(repository).discover(
            anchor["execution_id"],
            policy,
        )


def test_discovery_builds_normalized_context(policy):
    anchor = make_execution(layer="parcelles")
    repository = FakeRepository(
        anchor,
        [
            make_execution(layer="parcelles"),
            make_execution(layer="communes"),
        ],
    )

    result = SourceDiscovery(repository).discover(
        anchor["execution_id"],
        policy,
    )

    assert result.context.source_name == "cadastre_etalab"
    assert result.context.country_code == "FR"
    assert result.context.scope_type == "department"
    assert result.context.scope_code == "34"
    assert result.context.scope_key == "department:34"
    assert result.context.vintage == "2026-09-01"
    assert result.context.anchor_acquisition_id == anchor["acquisition_id"]


def test_discovery_passes_anchor_to_repository(policy):
    anchor = make_execution(layer="parcelles")
    repository = FakeRepository(
        anchor,
        [
            make_execution(layer="parcelles"),
            make_execution(layer="communes"),
        ],
    )

    SourceDiscovery(repository).discover(
        anchor["execution_id"],
        policy,
    )

    assert repository.anchor_calls == [anchor["execution_id"]]
    assert repository.scope_calls == [anchor]
