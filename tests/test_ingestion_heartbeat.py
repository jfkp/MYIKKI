from __future__ import annotations

import uuid
from contextlib import contextmanager
from io import BytesIO

import pytest

from scripts.common import metadata
from scripts.ingestion import load_silver


class FakeCursor:
    """Curseur minimal pour tester les requêtes de métadonnées sans PostgreSQL."""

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
        "source_url": "https://example.test/data.gpkg",
        "source_filename": "data.gpkg",
        "sha256": "a" * 64,
        "file_size_bytes": 1234,
        "integrity_ok": True,
    }


def _install_fake_connection(monkeypatch, cursor):
    connection = FakeConnection(cursor)
    monkeypatch.setattr(
        metadata, "get_connection", lambda: FakeConnectionContext(connection)
    )


def test_stale_running_execution_is_expired_then_new_execution_is_claimed(monkeypatch):
    cursor = FakeCursor(
        fetchone_values=[
            {"dataset_version_id": 12},
            {"success_count": 0, "running_count": 0},
        ],
        rowcount=1,
    )
    _install_fake_connection(monkeypatch, cursor)

    result = metadata.claim_dataset_execution(_dataset(), stale_after_seconds=900)

    assert result["claimed"] is True
    assert result["status"] == "CLAIMED"
    assert isinstance(result["execution_id"], uuid.UUID)

    # SELECT de verrouillage, UPDATE d'expiration, SELECT d'historique, INSERT.
    assert len(cursor.calls) == 4
    lock_query, lock_params = cursor.calls[0]
    assert "FOR UPDATE" in lock_query
    assert lock_params == (12,)

    expire_query, expire_params = cursor.calls[1]
    assert "SET status = 'FAILED'" in expire_query
    assert "heartbeat_at < CURRENT_TIMESTAMP" in expire_query
    assert expire_params[1:] == (12, 900)

    history_query, history_params = cursor.calls[2]
    assert "running_count" in history_query
    assert history_params == (12,)

    insert_query, _ = cursor.calls[3]
    assert "INSERT INTO meta.ingestion_execution" in insert_query


@pytest.mark.parametrize("timeout", [0, -1, True, 1.5, "900"])
def test_claim_rejects_invalid_stale_timeout(timeout):
    with pytest.raises(ValueError, match="stale_after_seconds"):
        metadata.claim_dataset_execution(_dataset(), stale_after_seconds=timeout)


def test_heartbeat_updates_only_a_running_execution(monkeypatch):
    cursor = FakeCursor(rowcount=1)
    _install_fake_connection(monkeypatch, cursor)
    execution_id = uuid.uuid4()

    metadata.heartbeat_execution(execution_id)

    assert len(cursor.calls) == 1
    query, params = cursor.calls[0]
    assert "SET heartbeat_at = CURRENT_TIMESTAMP" in query
    assert "WHERE execution_id = %s AND status = 'RUNNING'" in query
    assert params == (execution_id,)


def test_heartbeat_fails_if_execution_is_not_running(monkeypatch):
    cursor = FakeCursor(rowcount=0)
    _install_fake_connection(monkeypatch, cursor)

    with pytest.raises(RuntimeError, match="heartbeat"):
        metadata.heartbeat_execution(uuid.uuid4())


def test_recent_running_execution_blocks_a_second_claim(monkeypatch):
    cursor = FakeCursor(
        fetchone_values=[
            {"dataset_version_id": 12},
            {"success_count": 0, "running_count": 1},
        ],
        rowcount=0,
    )
    _install_fake_connection(monkeypatch, cursor)

    result = metadata.claim_dataset_execution(_dataset(), stale_after_seconds=900)

    assert result == {
        "claimed": False,
        "status": "IN_PROGRESS",
        "execution_id": None,
    }
    assert not any(
        "INSERT INTO meta.ingestion_execution" in query
        for query, _ in cursor.calls
    )


def test_already_successful_dataset_is_not_claimed_again(monkeypatch):
    cursor = FakeCursor(
        fetchone_values=[
            {"dataset_version_id": 12},
            {"success_count": 1, "running_count": 0},
        ],
        rowcount=0,
    )
    _install_fake_connection(monkeypatch, cursor)

    result = metadata.claim_dataset_execution(_dataset(), stale_after_seconds=900)

    assert result == {
        "claimed": False,
        "status": "ALREADY_LOADED",
        "execution_id": None,
    }
    assert not any(
        "INSERT INTO meta.ingestion_execution" in query
        for query, _ in cursor.calls
    )



def test_geojson_processor_refreshes_heartbeat_at_start_and_after_each_batch(monkeypatch, tmp_path):
    heartbeats = []
    written_batch_sizes = []

    class FakeWriter:
        def build_insert_query(self, layer_config):
            return "INSERT", None

        def write_batch(self, cursor, query, batch):
            written_batch_sizes.append(len(batch))
            return len(batch)

    @contextmanager
    def fake_open_source_file(path, compression):
        yield BytesIO(b"fake")

    monkeypatch.setattr(
        load_silver, "get_layer_config",
        lambda bundle, layer_name: {
            "batch_size": 2,
            "compression": "none",
        },
    )
    monkeypatch.setattr(load_silver, "PostgresWriter", FakeWriter)
    monkeypatch.setattr(load_silver, "open_source_file", fake_open_source_file)
    monkeypatch.setattr(
        load_silver.ijson, "items",
        lambda source, prefix: iter([
            {"type": "Feature", "geometry": {"type": "Point", "coordinates": [0, 0]}},
            {"type": "Feature", "geometry": {"type": "Point", "coordinates": [1, 1]}},
            {"type": "Feature", "geometry": {"type": "Point", "coordinates": [2, 2]}},
        ]),
    )
    monkeypatch.setattr(load_silver, "is_empty_geometry", lambda geometry: False)
    monkeypatch.setattr(
        load_silver, "convert_feature",
        lambda feature, layer_config, execution_id, row_number: (row_number,),
    )
    monkeypatch.setattr(
        load_silver.metadata, "heartbeat_execution",
        lambda execution_id: heartbeats.append(execution_id),
    )

    execution_id = uuid.uuid4()
    stats = {}
    read_count, loaded_count = load_silver.process_geojson(
        path=tmp_path / "fake.geojson",
        bundle=object(),
        layer_name="test_layer",
        execution_id=execution_id,
        cursor=object(),
        dry_run=False,
        stats=stats,
    )

    assert (read_count, loaded_count) == (3, 3)
    assert written_batch_sizes == [2, 1]
    # Un heartbeat au démarrage, puis un après chaque batch écrit.
    assert heartbeats == [execution_id, execution_id, execution_id]
    assert stats["records_read"] == 3
    assert stats["records_loaded"] == 3



def test_geopackage_processor_refreshes_heartbeat_at_start_and_after_each_batch(monkeypatch, tmp_path):
    heartbeats = []
    written_batch_sizes = []

    class FakeReader:
        def __init__(self, layer_name, **kwargs):
            self.layer_name = layer_name

        def read(self, path, compression="none"):
            return iter([
                {"fid": 1, "geometry": b"wkb-1"},
                {"fid": 2, "geometry": b"wkb-2"},
                {"fid": 3, "geometry": b"wkb-3"},
            ])

    class FakeWriter:
        def build_insert_query(self, layer_config):
            return "INSERT", None

        def write_batch(self, cursor, query, batch):
            written_batch_sizes.append(len(batch))
            return len(batch)

    monkeypatch.setattr(
        load_silver, "get_layer_config",
        lambda bundle, layer_name: {
            "reader_adapter": "geopackage",
            "batch_size": 2,
            "compression": "none",
            "source_srid": 2154,
            "source_geometry_column": "geom",
            "source_fid_column": "fid",
            "dataset_layer": {"geometry": {"type": "MULTIPOLYGON", "has_z": False, "has_m": False}},
        },
    )
    monkeypatch.setattr(load_silver, "GeoPackageReader", FakeReader)
    monkeypatch.setattr(load_silver, "PostgresWriter", FakeWriter)
    monkeypatch.setattr(
        load_silver, "convert_feature",
        lambda feature, layer_config, execution_id, row_number: (row_number,),
    )
    monkeypatch.setattr(
        load_silver.metadata, "heartbeat_execution",
        lambda execution_id: heartbeats.append(execution_id),
    )

    execution_id = uuid.uuid4()
    stats = {}
    read_count, loaded_count = load_silver.process_geopackage(
        path=tmp_path / "fake.gpkg",
        bundle=object(),
        layer_name="test_layer",
        execution_id=execution_id,
        cursor=object(),
        dry_run=False,
        stats=stats,
    )

    assert (read_count, loaded_count) == (3, 3)
    assert written_batch_sizes == [2, 1]
    # Un heartbeat au démarrage, puis un après chaque batch écrit.
    assert heartbeats == [execution_id, execution_id, execution_id]
    assert stats["records_read"] == 3
    assert stats["records_loaded"] == 3


def test_load_dataset_rolls_back_silver_and_marks_execution_failed(monkeypatch):
    execution_id = uuid.uuid4()
    rollback_events = []
    failure_calls = []

    class FakeCursorContext:
        def __enter__(self):
            return object()

        def __exit__(self, exc_type, exc, tb):
            return False

    class FakeConnectionContext:
        def __enter__(self):
            return self

        def cursor(self):
            return FakeCursorContext()

        def __exit__(self, exc_type, exc, tb):
            if exc_type is not None:
                rollback_events.append(exc_type)
            else:
                raise AssertionError("Le test devait provoquer un rollback.")
            return False

    monkeypatch.setattr(load_silver, "validate_loading_strategy", lambda bundle: None)
    monkeypatch.setattr(
        load_silver, "get_layer_config",
        lambda bundle, layer_name: {"schema": "silver", "table_name": "test_layer"},
    )
    monkeypatch.setattr(
        load_silver.metadata, "get_acquired_dataset",
        lambda *args, **kwargs: {
            "dataset_version_id": 12,
            "acquisition_dataset_id": 34,
        },
    )
    monkeypatch.setattr(load_silver, "validate_acquired_dataset", lambda **kwargs: None)
    monkeypatch.setattr(load_silver, "validate_bronze_file", lambda dataset: "fake.gpkg")
    monkeypatch.setattr(
        load_silver.metadata, "get_dataset_load_status",
        lambda dataset_version_id: {"status": "TO_LOAD"},
    )
    monkeypatch.setattr(
        load_silver.metadata, "claim_dataset_execution",
        lambda dataset, stale_after_seconds: {
            "claimed": True,
            "status": "CLAIMED",
            "execution_id": execution_id,
        },
    )
    monkeypatch.setattr(load_silver, "get_stale_execution_timeout_seconds", lambda: 900)
    monkeypatch.setattr(
        load_silver, "get_connection",
        lambda: FakeConnectionContext(),
    )

    def fail_during_processing(**kwargs):
        kwargs["stats"]["records_read"] = 3
        kwargs["stats"]["records_loaded"] = 2
        raise RuntimeError("Erreur simulée pendant l'insertion Silver")

    monkeypatch.setattr(load_silver, "process_source", fail_during_processing)
    monkeypatch.setattr(
        load_silver.metadata, "fail_execution",
        lambda *args: failure_calls.append(args),
    )

    result = load_silver.load_dataset(
        acquisition_id=uuid.uuid4(),
        scope={
            "country_code": "FRA",
            "scope_type": "department",
            "scope_code": "34",
        },
        layer_name="test_layer",
        dry_run=False,
        bundle=object(),
    )

    assert result == 1
    assert rollback_events == [RuntimeError]
    assert len(failure_calls) == 1
    assert failure_calls[0][0] == execution_id
    assert failure_calls[0][1:] == (
        3,
        0,
        "Erreur simulée pendant l'insertion Silver",
    )
