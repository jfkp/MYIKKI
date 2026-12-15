from __future__ import annotations

import uuid

import pytest

from scripts.common import metadata


class FakeCursor:
    def __init__(self, fetchone_values=(), rowcount=1):
        self.fetchone_values = list(fetchone_values)
        self.rowcount = rowcount
        self.calls = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def execute(self, query, params=None):
        self.calls.append((query, params))

    def fetchone(self):
        if not self.fetchone_values:
            return None
        return self.fetchone_values.pop(0)


class FakeConnection:
    def __init__(self, cursor):
        self._cursor = cursor

    def cursor(self, **kwargs):
        return self._cursor


class FakeConnectionContext:
    def __init__(self, connection):
        self.connection = connection

    def __enter__(self):
        return self.connection

    def __exit__(self, exc_type, exc, tb):
        return False


def _dataset():
    return {
        "dataset_version_id": 12,
        "acquisition_dataset_id": 34,
        "source_url": "https://example.test/data.geojson.gz",
        "source_filename": "data.geojson.gz",
        "sha256": "a" * 64,
        "file_size_bytes": 1234,
        "integrity_ok": True,
    }


def test_claim_dataset_execution_expires_stale_running_and_claims(monkeypatch):
    cursor = FakeCursor(
        fetchone_values=[
            {"dataset_version_id": 12},
            {"success_count": 0, "running_count": 0},
        ],
        rowcount=1,
    )
    connection = FakeConnection(cursor)
    monkeypatch.setattr(
        metadata, "get_connection", lambda: FakeConnectionContext(connection)
    )

    result = metadata.claim_dataset_execution(_dataset(), stale_after_seconds=900)

    assert result["claimed"] is True
    assert result["status"] == "CLAIMED"
    assert result["execution_id"] is not None
    update_query, update_params = cursor.calls[1]
    assert "heartbeat_at" in update_query
    assert update_params[1:] == (12, 900)
    assert "INSERT INTO meta.ingestion_execution" in cursor.calls[3][0]


def test_claim_dataset_execution_rejects_invalid_timeout():
    with pytest.raises(ValueError, match="stale_after_seconds"):
        metadata.claim_dataset_execution(_dataset(), stale_after_seconds=0)


def test_heartbeat_execution_updates_only_running_execution(monkeypatch):
    cursor = FakeCursor(rowcount=1)
    connection = FakeConnection(cursor)
    monkeypatch.setattr(
        metadata, "get_connection", lambda: FakeConnectionContext(connection)
    )
    execution_id = uuid.uuid4()

    metadata.heartbeat_execution(execution_id)

    query, params = cursor.calls[0]
    assert "SET heartbeat_at = CURRENT_TIMESTAMP" in query
    assert "status = 'RUNNING'" in query
    assert params == (execution_id,)


def test_heartbeat_execution_fails_when_execution_is_not_running(monkeypatch):
    cursor = FakeCursor(rowcount=0)
    connection = FakeConnection(cursor)
    monkeypatch.setattr(
        metadata, "get_connection", lambda: FakeConnectionContext(connection)
    )

    with pytest.raises(RuntimeError, match="heartbeat"):
        metadata.heartbeat_execution(uuid.uuid4())


def test_claim_dataset_execution_keeps_recent_running_execution(monkeypatch):
    cursor = FakeCursor(
        fetchone_values=[
            {"dataset_version_id": 12},
            {"success_count": 0, "running_count": 1},
        ],
        rowcount=0,
    )
    connection = FakeConnection(cursor)
    monkeypatch.setattr(
        metadata, "get_connection", lambda: FakeConnectionContext(connection)
    )

    result = metadata.claim_dataset_execution(_dataset(), stale_after_seconds=900)

    assert result == {
        "claimed": False,
        "status": "IN_PROGRESS",
        "execution_id": None,
    }
    assert not any("INSERT INTO meta.ingestion_execution" in call[0] for call in cursor.calls)
