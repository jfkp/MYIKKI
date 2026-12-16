from __future__ import annotations

import uuid

import pytest

from scripts.ingestion.engine import (
    IngestionRunResult,
    SilverIngestionEngine,
    UnitLoadResult,
    UnitStatus,
)


ACQUISITION_ID = uuid.uuid4()
SCOPES = [
    {"country_code": "FR", "scope_type": "department", "scope_code": "34"},
    {"country_code": "FR", "scope_type": "department", "scope_code": "30"},
]


def test_engine_counts_each_explicit_status_separately():
    statuses = iter([
        UnitStatus.LOADED,
        UnitStatus.SKIPPED_ALREADY_LOADED,
        UnitStatus.SKIPPED_IN_PROGRESS,
        UnitStatus.FAILED,
    ])

    def loader(**kwargs):
        return UnitLoadResult(next(statuses))

    result = SilverIngestionEngine(loader).run(
        acquisition_id=ACQUISITION_ID,
        scopes=SCOPES,
        resources=["parcelles", "communes"],
    )

    assert result == IngestionRunResult(
        total_units=4,
        loaded_units=1,
        skipped_already_loaded_units=1,
        skipped_in_progress_units=1,
        failed_units=1,
    )
    assert result.succeeded_units == 3
    assert result.skipped_units == 2
    assert result.exit_code == 1


def test_engine_continues_after_unit_exception():
    calls = []

    def loader(**kwargs):
        calls.append(kwargs["layer_name"])
        if kwargs["layer_name"] == "parcelles":
            raise RuntimeError("unit failure")
        return UnitLoadResult(UnitStatus.LOADED, records_read=10, records_loaded=10)

    result = SilverIngestionEngine(loader).run(
        acquisition_id=ACQUISITION_ID,
        scopes=SCOPES[:1],
        resources=["parcelles", "communes"],
    )

    assert calls == ["parcelles", "communes"]
    assert result.loaded_units == 1
    assert result.failed_units == 1


def test_engine_counts_dry_run_as_validation_not_as_loaded():
    result = SilverIngestionEngine(
        lambda **kwargs: UnitLoadResult(UnitStatus.VALIDATED, records_read=25)
    ).run(
        acquisition_id=ACQUISITION_ID,
        scopes=SCOPES[:1],
        resources=["parcelles"],
        dry_run=True,
    )

    assert result.loaded_units == 0
    assert result.validated_units == 1
    assert result.exit_code == 0


def test_engine_supports_legacy_integer_loader_during_transition():
    result = SilverIngestionEngine(lambda **kwargs: 0).run(
        acquisition_id=ACQUISITION_ID,
        scopes=SCOPES[:1],
        resources=["parcelles"],
    )
    assert result.loaded_units == 1


def test_engine_rejects_invalid_loader_result():
    result = SilverIngestionEngine(lambda **kwargs: "SUCCESS").run(
        acquisition_id=ACQUISITION_ID,
        scopes=SCOPES[:1],
        resources=["parcelles"],
    )
    assert result.failed_units == 1


@pytest.mark.parametrize(
    "kwargs, error",
    [
        ({"acquisition_id": "not-a-uuid", "scopes": SCOPES, "resources": ["parcelles"]}, TypeError),
        ({"acquisition_id": ACQUISITION_ID, "scopes": [], "resources": ["parcelles"]}, ValueError),
        ({"acquisition_id": ACQUISITION_ID, "scopes": SCOPES, "resources": []}, ValueError),
    ],
)
def test_engine_rejects_invalid_run_inputs(kwargs, error):
    with pytest.raises(error):
        SilverIngestionEngine(lambda **kw: UnitLoadResult(UnitStatus.LOADED)).run(**kwargs)


def test_engine_rejects_non_callable_loader():
    with pytest.raises(TypeError, match="unit_loader"):
        SilverIngestionEngine(None)


def test_unit_result_rejects_inconsistent_counts():
    with pytest.raises(ValueError, match="dépasser"):
        UnitLoadResult(UnitStatus.LOADED, records_read=2, records_loaded=3)
