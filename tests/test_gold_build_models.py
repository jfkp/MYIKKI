
import uuid

from scripts.gold.build.models import (
    GoldBuildRequest,
    GoldBuildResult,
)


def test_gold_build_request_defaults():
    request = GoldBuildRequest(
        config=None,  # type: ignore[arg-type]
        anchor_execution_id=uuid.uuid4(),
    )

    assert request.dry_run is False


def test_gold_build_request_dry_run():
    execution_id = uuid.uuid4()

    request = GoldBuildRequest(
        config=None,  # type: ignore[arg-type]
        anchor_execution_id=execution_id,
        dry_run=True,
    )

    assert request.anchor_execution_id == execution_id
    assert request.dry_run is True


def test_gold_build_result_defaults():
    result = GoldBuildResult(status="DRY_RUN")

    assert result.snapshot_id is None
    assert result.source_executions == {}
    assert result.objects == {}
    assert result.quality_report is None
    assert result.definition_hash is None
    assert result.source_fingerprint is None
    assert result.dry_run is False


def test_gold_build_result_with_snapshot():
    snapshot_id = uuid.uuid4()
    execution_id = uuid.uuid4()

    result = GoldBuildResult(
        status="READY",
        snapshot_id=snapshot_id,
        source_executions={
            "parcelles": {
                "execution_id": execution_id,
            }
        },
        objects={
            "parcelle": {
                "records_written": 100,
            }
        },
        definition_hash="a" * 64,
        source_fingerprint="b" * 64,
    )

    assert result.status == "READY"
    assert result.snapshot_id == snapshot_id
    assert result.source_executions["parcelles"]["execution_id"] == execution_id
    assert result.objects["parcelle"]["records_written"] == 100
