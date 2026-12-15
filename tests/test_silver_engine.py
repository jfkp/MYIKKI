from __future__ import annotations

import uuid

import pytest

from scripts.ingestion.engine import SilverIngestionEngine, IngestionRunResult


ACQUISITION_ID = uuid.uuid4()
SCOPES = [
    {"country_code": "FR", "scope_type": "department", "scope_code": "34"},
    {"country_code": "FR", "scope_type": "department", "scope_code": "30"},
]


def test_engine_runs_each_scope_resource_pair():
    calls = []

    def loader(**kwargs):
        calls.append(kwargs)
        return 0

    result = SilverIngestionEngine(loader).run(
        acquisition_id=ACQUISITION_ID,
        scopes=SCOPES,
        resources=["parcelles", "communes"],
    )

    assert result == IngestionRunResult(4, 4, 0)
    assert [(c["scope"]["scope_code"], c["layer_name"]) for c in calls] == [
        ("34", "parcelles"),
        ("34", "communes"),
        ("30", "parcelles"),
        ("30", "communes"),
    ]


def test_engine_continues_after_unit_exception():
    calls = []

    def loader(**kwargs):
        calls.append(kwargs)
        if kwargs["scope"]["scope_code"] == "34":
            raise RuntimeError("unit failure")
        return 0

    result = SilverIngestionEngine(loader).run(
        acquisition_id=ACQUISITION_ID,
        scopes=SCOPES,
        resources=["parcelles"],
    )

    assert result == IngestionRunResult(2, 1, 1)
    assert len(calls) == 2


def test_engine_counts_nonzero_unit_return_as_failure():
    result = SilverIngestionEngine(lambda **kwargs: 1).run(
        acquisition_id=ACQUISITION_ID,
        scopes=SCOPES[:1],
        resources=["parcelles"],
    )
    assert result.exit_code == 1
    assert result.failed_units == 1


def test_engine_passes_bundle_and_dry_run_to_unit_loader():
    bundle = object()
    captured = {}

    def loader(**kwargs):
        captured.update(kwargs)
        return 0

    SilverIngestionEngine(loader).run(
        acquisition_id=ACQUISITION_ID,
        scopes=SCOPES[:1],
        resources=["parcelles"],
        dry_run=True,
        bundle=bundle,
    )

    assert captured["dry_run"] is True
    assert captured["bundle"] is bundle


@pytest.mark.parametrize(
    "kwargs, message",
    [
        ({"scopes": [], "resources": ["parcelles"]}, "scope"),
        ({"scopes": SCOPES, "resources": []}, "ressource"),
    ],
)
def test_engine_rejects_empty_plan(kwargs, message):
    args = {
        "acquisition_id": ACQUISITION_ID,
        "scopes": SCOPES,
        "resources": ["parcelles"],
    }
    args.update(kwargs)
    with pytest.raises(ValueError, match=message):
        SilverIngestionEngine(lambda **kw: 0).run(**args)


def test_engine_rejects_non_uuid_acquisition_id():
    with pytest.raises(TypeError, match="UUID"):
        SilverIngestionEngine(lambda **kw: 0).run(
            acquisition_id="not-a-uuid",
            scopes=SCOPES,
            resources=["parcelles"],
        )
