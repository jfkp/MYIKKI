from __future__ import annotations

import uuid

import pytest

from scripts.common import metadata


class FakeConnection:
    """Connexion factice utilisée pour vérifier le partage de transaction."""


class FakeConnectionContext:
    def __init__(self):
        self.connection = FakeConnection()
        self.committed = False
        self.rolled_back = False

    def __enter__(self):
        return self.connection

    def __exit__(self, exc_type, exc, traceback):
        if exc_type is None:
            self.committed = True
        else:
            self.rolled_back = True
        return False


def _arguments():
    return {
        "acquisition_id": uuid.uuid4(),
        "source_name": "cadastre_etalab",
        "vintage": "2026-09-01",
        "resource_name": "parcelles",
        "country_code": "FR",
        "scope_type": "department",
        "scope_code": "34",
        "file_format": "geojson",
        "compression": "gzip",
        "sha256": "a" * 64,
        "storage_path": "bronze/objects/aa/" + "a" * 64 + ".json.gz",
        "file_size_bytes": 123,
        "source_url": "https://example.test/parcelles.json.gz",
        "attempts": 1,
    }


def _install_successful_operations(monkeypatch, context, calls):
    monkeypatch.setattr(metadata, "get_connection", lambda: context)

    def register_content_object(**kwargs):
        calls.append(("content", kwargs["connection"]))

    def register_dataset_version(**kwargs):
        calls.append(("version", kwargs["connection"]))
        return 42

    def register_acquisition_dataset(**kwargs):
        calls.append(("association", kwargs["connection"]))
        return 84

    monkeypatch.setattr(metadata, "register_content_object", register_content_object)
    monkeypatch.setattr(metadata, "register_dataset_version", register_dataset_version)
    monkeypatch.setattr(metadata, "register_acquisition_dataset", register_acquisition_dataset)


def test_register_acquired_dataset_uses_one_transaction(monkeypatch):
    context = FakeConnectionContext()
    calls = []
    _install_successful_operations(monkeypatch, context, calls)

    result = metadata.register_acquired_dataset(**_arguments())

    assert result == 84
    assert context.committed is True
    assert context.rolled_back is False
    assert [name for name, _ in calls] == ["content", "version", "association"]
    assert all(connection is context.connection for _, connection in calls)


@pytest.mark.parametrize("failing_step", ["content", "version", "association"])
def test_register_acquired_dataset_rolls_back_on_any_step_failure(
    monkeypatch, failing_step
):
    context = FakeConnectionContext()
    calls = []
    _install_successful_operations(monkeypatch, context, calls)

    def fail(**kwargs):
        calls.append((failing_step, kwargs["connection"]))
        raise RuntimeError(f"failure at {failing_step}")

    target = {
        "content": "register_content_object",
        "version": "register_dataset_version",
        "association": "register_acquisition_dataset",
    }[failing_step]
    monkeypatch.setattr(metadata, target, fail)

    with pytest.raises(RuntimeError, match=f"failure at {failing_step}"):
        metadata.register_acquired_dataset(**_arguments())

    assert context.committed is False
    assert context.rolled_back is True
    assert all(connection is context.connection for _, connection in calls)
