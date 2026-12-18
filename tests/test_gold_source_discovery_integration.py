
from datetime import datetime, timezone
from uuid import uuid4

import pytest

from scripts.gold.source.discovery import (
    SourceDiscovery,
    SourceDiscoveryError,
)
from scripts.gold.source.discovery_models import SourceDiscoveryPolicy


def make_execution(
    layer,
    *,
    execution_id=None,
    content_hash=None,
    completed_at=None,
    scope_code="34",
):
    content_hash = content_hash or f"sha256-{layer}"

    return {
        "execution_id": execution_id or uuid4(),
        "status": "SUCCESS",
        "layer_name": layer,
        "scope_code": scope_code,
        "country_code": "FR",
        "scope_type": "department",
        "records_read": 100,
        "records_loaded": 100,
        "completed_at": completed_at or datetime.now(timezone.utc),
        "acquisition_id": uuid4(),
        "acquisition_source_name": "cadastre_etalab",
        "acquisition_vintage": "2026-09-01",
        "acquisition_scope_type": "department",
        "acquisition_scope_codes": ["34"],
        "global_acquisition_status": "SUCCESS",
        "resource_acquisition_status": "SUCCESS",
        "acquisition_sha256": content_hash,
        "dataset_version_id": 1,
        "source_name": "cadastre_etalab",
        "vintage": "2026-09-01",
        "content_hash": content_hash,
    }


class FakeRepository:
    def __init__(self, anchor, candidates):
        self.anchor = anchor
        self.candidates = candidates
        self.anchor_calls = []
        self.candidate_calls = []

    def get_execution(self, execution_id):
        self.anchor_calls.append(execution_id)
        return self.anchor

    def get_scope_executions(self, anchor):
        self.candidate_calls.append(anchor)
        return self.candidates


def make_policy(layers=("parcelles",)):
    return SourceDiscoveryPolicy(
        source_name="cadastre_etalab",
        expected_scope_type="department",
        required_layers=layers,
        allowed_scope_codes=("34",),
    )


def make_discovery(anchor, candidates):
    repository = FakeRepository(anchor, candidates)
    discovery = SourceDiscovery(repository)
    return discovery, repository


def test_discovery_selects_valid_execution_per_required_layer():
    anchor_id = uuid4()
    anchor = make_execution(
        "parcelles",
        execution_id=anchor_id,
    )

    parcelles = make_execution("parcelles")
    communes = make_execution("communes")

    discovery, repository = make_discovery(
        anchor,
        [parcelles, communes],
    )

    result = discovery.discover(
        anchor_id,
        make_policy(("parcelles", "communes")),
    )

    assert result.anchor_execution["execution_id"] == anchor_id
    assert set(result.executions) == {"parcelles", "communes"}
    assert result.executions["parcelles"]["execution_id"] == (
        parcelles["execution_id"]
    )
    assert result.executions["communes"]["execution_id"] == (
        communes["execution_id"]
    )

    assert len(repository.anchor_calls) == 1
    assert len(repository.candidate_calls) == 1


def test_discovery_falls_back_to_older_valid_execution():
    anchor_id = uuid4()
    anchor = make_execution(
        "parcelles",
        execution_id=anchor_id,
    )

    newer_invalid = make_execution(
        "parcelles",
        content_hash="hash-a",
    )
    newer_invalid["acquisition_sha256"] = "hash-b"

    older_valid = make_execution("parcelles")

    discovery, _ = make_discovery(
        anchor,
        [newer_invalid, older_valid],
    )

    result = discovery.discover(
        anchor_id,
        make_policy(),
    )

    assert result.executions["parcelles"]["execution_id"] == (
        older_valid["execution_id"]
    )


def test_discovery_ignores_non_required_layers():
    anchor_id = uuid4()
    anchor = make_execution(
        "parcelles",
        execution_id=anchor_id,
    )

    irrelevant_layer = {
        "layer_name": "communes",
        "status": "FAILED",
    }
    parcelles = make_execution("parcelles")

    discovery, _ = make_discovery(
        anchor,
        [irrelevant_layer, parcelles],
    )

    result = discovery.discover(
        anchor_id,
        make_policy(("parcelles",)),
    )

    assert set(result.executions) == {"parcelles"}


def test_discovery_rejects_missing_required_layer():
    anchor_id = uuid4()
    anchor = make_execution(
        "parcelles",
        execution_id=anchor_id,
    )

    discovery, _ = make_discovery(
        anchor,
        [],
    )

    with pytest.raises(
        SourceDiscoveryError,
        match="No valid Silver execution",
    ):
        discovery.discover(
            anchor_id,
            make_policy(("parcelles",)),
        )


def test_discovery_rejects_invalid_anchor():
    anchor_id = uuid4()
    anchor = make_execution(
        "parcelles",
        execution_id=anchor_id,
    )
    anchor["status"] = "FAILED"

    discovery, _ = make_discovery(anchor, [])

    with pytest.raises(
        SourceDiscoveryError,
        match="Anchor execution is not eligible",
    ):
        discovery.discover(
            anchor_id,
            make_policy(),
        )


def test_discovery_rejects_wrong_anchor_execution_id():
    anchor = make_execution("parcelles")

    discovery, _ = make_discovery(anchor, [])

    with pytest.raises(
        SourceDiscoveryError,
        match="different execution_id",
    ):
        discovery.discover(
            uuid4(),
            make_policy(),
        )


def test_discovery_rejects_candidate_from_another_scope():
    anchor_id = uuid4()
    anchor = make_execution(
        "parcelles",
        execution_id=anchor_id,
    )

    candidate = make_execution(
        "parcelles",
        scope_code="30",
    )

    discovery, _ = make_discovery(
        anchor,
        [candidate],
    )

    with pytest.raises(
        SourceDiscoveryError,
        match="No valid Silver execution",
    ):
        discovery.discover(
            anchor_id,
            make_policy(),
        )
