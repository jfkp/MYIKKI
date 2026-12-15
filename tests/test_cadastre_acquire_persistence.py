
import importlib
import uuid

import pytest


acquire_module = importlib.import_module("scripts.cadastre.acquire")


@pytest.fixture
def success_result():
    return {
        "status": "SUCCESS",
        "url": "https://example.test/parcelles.geojson.gz",
        "sha256": "a" * 64,
        "content_path": "data/bronze/objects/aa/object.geojson.gz",
        "file_size_bytes": 12345,
        "attempts": 1,
    }


@pytest.fixture
def persistence_args(success_result):
    return {
        "acquisition_id": uuid.uuid4(),
        "source_name": "cadastre_etalab",
        "vintage": "2026-09-01",
        "country_code": "FR",
        "scope_type": "department",
        "scope_code": "34",
        "resource_name": "parcelles",
        "result": success_result,
        "file_format": "geojson",
        "compression": "gzip",
    }


def test_persist_success_calls_atomic_registration_once(
    monkeypatch, persistence_args
):
    calls = []

    monkeypatch.setattr(
        acquire_module,
        "register_acquired_dataset",
        lambda **kwargs: calls.append(kwargs),
    )
    monkeypatch.setattr(
        acquire_module,
        "register_acquisition_dataset",
        lambda **kwargs: pytest.fail(
            "La persistance SUCCESS ne doit pas utiliser l'enregistrement isolé"
        ),
    )

    acquire_module.persist_dataset_result(**persistence_args)

    assert len(calls) == 1
    assert calls[0] == {
        "acquisition_id": persistence_args["acquisition_id"],
        "source_name": "cadastre_etalab",
        "vintage": "2026-09-01",
        "resource_name": "parcelles",
        "country_code": "FR",
        "scope_type": "department",
        "scope_code": "34",
        "file_format": "geojson",
        "compression": "gzip",
        "sha256": "a" * 64,
        "storage_path": "data/bronze/objects/aa/object.geojson.gz",
        "file_size_bytes": 12345,
        "source_url": "https://example.test/parcelles.geojson.gz",
        "attempts": 1,
    }


def test_failed_download_registers_only_failed_association(
    monkeypatch, persistence_args
):
    calls = []

    persistence_args["result"] = {
        "status": "FAILED",
        "url": "https://example.test/parcelles.geojson.gz",
        "attempts": 3,
        "error": "HTTP 503",
    }

    monkeypatch.setattr(
        acquire_module,
        "register_acquisition_dataset",
        lambda **kwargs: calls.append(kwargs),
    )
    monkeypatch.setattr(
        acquire_module,
        "register_acquired_dataset",
        lambda **kwargs: pytest.fail(
            "register_acquired_dataset ne doit pas être appelé pour un échec"
        ),
    )

    acquire_module.persist_dataset_result(**persistence_args)

    assert len(calls) == 1
    assert calls[0]["acquisition_status"] == "FAILED"
    assert calls[0]["dataset_version_id"] is None
    assert calls[0]["sha256"] is None
    assert calls[0]["file_size_bytes"] is None
    assert calls[0]["attempts"] == 3
    assert calls[0]["error_message"] == "HTTP 503"


def test_success_registration_error_is_propagated(
    monkeypatch, persistence_args
):
    expected_error = RuntimeError("transaction failed")

    def fail_registration(**kwargs):
        raise expected_error

    monkeypatch.setattr(
        acquire_module, "register_acquired_dataset", fail_registration
    )

    with pytest.raises(RuntimeError, match="transaction failed") as exc_info:
        acquire_module.persist_dataset_result(**persistence_args)

    assert exc_info.value is expected_error
