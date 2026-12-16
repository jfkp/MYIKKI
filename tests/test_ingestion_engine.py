from __future__ import annotations

import logging
import uuid

import pytest

from scripts.ingestion.engine import SilverIngestionEngine, IngestionRunResult


def test_engine_continues_after_unit_returns_failure():
    acquisition_id = uuid.uuid4()
    calls = []

    def loader(*, acquisition_id, scope, layer_name, dry_run, bundle):
        calls.append((scope["scope_code"], layer_name))
        if layer_name == "batiment":
            return 1
        return 0

    engine = SilverIngestionEngine(loader, logger=logging.getLogger("test-engine"))
    scopes = [
        {"country_code": "FRA", "scope_type": "department", "scope_code": "34"},
        {"country_code": "FRA", "scope_type": "department", "scope_code": "30"},
    ]
    result = engine.run(
        acquisition_id=acquisition_id,
        scopes=scopes,
        resources=["batiment", "commune"],
        dry_run=False,
        bundle=object(),
    )

    assert calls == [
        ("34", "batiment"),
        ("34", "commune"),
        ("30", "batiment"),
        ("30", "commune"),
    ]
    assert result == IngestionRunResult(
        total_units=4,
        succeeded_units=2,
        failed_units=2,
    )
    assert result.exit_code == 1


def test_engine_continues_after_unit_raises_exception():
    acquisition_id = uuid.uuid4()
    calls = []

    def loader(*, acquisition_id, scope, layer_name, dry_run, bundle):
        calls.append(layer_name)
        if layer_name == "batiment":
            raise RuntimeError("Erreur simulée")
        return 0

    engine = SilverIngestionEngine(loader, logger=logging.getLogger("test-engine"))
    result = engine.run(
        acquisition_id=acquisition_id,
        scopes=[
            {"country_code": "FRA", "scope_type": "department", "scope_code": "34"}
        ],
        resources=["batiment", "commune", "route"],
        bundle=None,
    )

    assert calls == ["batiment", "commune", "route"]
    assert result.total_units == 3
    assert result.succeeded_units == 2
    assert result.failed_units == 1
    assert result.exit_code == 1


def test_engine_counts_all_units_when_everything_succeeds():
    engine = SilverIngestionEngine(
        lambda **kwargs: 0,
        logger=logging.getLogger("test-engine"),
    )

    result = engine.run(
        acquisition_id=uuid.uuid4(),
        scopes=[
            {"country_code": "FRA", "scope_type": "department", "scope_code": "34"},
            {"country_code": "FRA", "scope_type": "department", "scope_code": "30"},
        ],
        resources=["batiment", "commune"],
    )

    assert result == IngestionRunResult(
        total_units=4,
        succeeded_units=4,
        failed_units=0,
    )
    assert result.exit_code == 0


@pytest.mark.parametrize(
    "kwargs, error",
    [
        ({"acquisition_id": "not-a-uuid", "scopes": [{"scope_code": "34"}], "resources": ["batiment"]}, TypeError),
        ({"acquisition_id": uuid.uuid4(), "scopes": [], "resources": ["batiment"]}, ValueError),
        ({"acquisition_id": uuid.uuid4(), "scopes": [{"scope_code": "34"}], "resources": []}, ValueError),
    ],
)
def test_engine_rejects_invalid_run_inputs(kwargs, error):
    engine = SilverIngestionEngine(lambda **kw: 0)
    with pytest.raises(error):
        engine.run(**kwargs)


def test_engine_rejects_non_callable_loader():
    with pytest.raises(TypeError, match="unit_loader"):
        SilverIngestionEngine(None)
