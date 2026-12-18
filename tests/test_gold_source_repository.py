
from contextlib import contextmanager
from uuid import uuid4

import pytest
from psycopg import sql

from scripts.gold.source.repository import (
    PostgresSourceRepository,
    SourceRepositoryConfig,
    SourceRepositoryError,
)


class FakeCursor:
    def __init__(self, rows):
        self.rows = rows
        self.query = None
        self.params = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def execute(self, query, params):
        self.query = query
        self.params = params

    def fetchall(self):
        return self.rows


class FakeConnection:
    def __init__(self, rows):
        self.cursor_instance = FakeCursor(rows)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def cursor(self, row_factory=None):
        return self.cursor_instance


@pytest.fixture
def config():
    return SourceRepositoryConfig(
        schema="meta",
        execution_table="ingestion_execution",
    )


@pytest.fixture
def provenance_row():
    return {
        "execution_id": uuid4(),
        "status": "SUCCESS",
        "layer_name": "parcelles",
        "scope_code": "34",
        "country_code": "FR",
        "scope_type": "department",
        "records_read": 100,
        "records_loaded": 100,
        "completed_at": "2026-09-01T10:00:00Z",
        "acquisition_id": uuid4(),
        "acquisition_source_name": "cadastre_etalab",
        "acquisition_vintage": "2026-09-01",
        "acquisition_scope_type": "department",
        "acquisition_scope_codes": ["34"],
        "global_acquisition_status": "SUCCESS",
        "resource_acquisition_status": "SUCCESS",
        "acquisition_sha256": "abc123",
        "dataset_version_id": 1,
        "source_name": "cadastre_etalab",
        "vintage": "2026-09-01",
        "content_hash": "abc123",
    }


def make_repository(config, rows):
    connection = FakeConnection(rows)

    @contextmanager
    def connection_factory():
        yield connection

    repository = PostgresSourceRepository(
        config=config,
        connection_factory=connection_factory,
    )
    return repository, connection


def test_config_accepts_valid_relations():
    config = SourceRepositoryConfig(
        schema="meta",
        execution_table="ingestion_execution",
        acquisition_dataset_table="acquisition_dataset",
        acquisition_table="acquisition",
        dataset_version_table="dataset_version",
    )

    assert config.schema == "meta"


@pytest.mark.parametrize(
    "field",
    [
        "schema",
        "execution_table",
        "acquisition_dataset_table",
        "acquisition_table",
        "dataset_version_table",
    ],
)
def test_config_rejects_empty_relation_name(field):
    values = {
        "schema": "meta",
        "execution_table": "ingestion_execution",
        "acquisition_dataset_table": "acquisition_dataset",
        "acquisition_table": "acquisition",
        "dataset_version_table": "dataset_version",
    }
    values[field] = ""

    with pytest.raises(ValueError, match=field):
        SourceRepositoryConfig(**values)


def test_get_execution_returns_normalized_provenance(
    config,
    provenance_row,
):
    repository, connection = make_repository(
        config,
        [provenance_row],
    )
    execution_id = provenance_row["execution_id"]

    result = repository.get_execution(execution_id)

    assert result == provenance_row
    assert result["scope_code"] == "34"
    assert "department_code" not in result
    assert connection.cursor_instance.params == (execution_id,)


def test_get_execution_uses_composed_sql(
    config,
    provenance_row,
):
    repository, connection = make_repository(
        config,
        [provenance_row],
    )

    repository.get_execution(provenance_row["execution_id"])

    query = connection.cursor_instance.query
    assert isinstance(query, sql.Composable)


@pytest.mark.parametrize("rows", [[], [{"execution_id": uuid4()}, {"execution_id": uuid4()}]])
def test_get_execution_rejects_missing_or_ambiguous_result(
    config,
    rows,
):
    repository, _ = make_repository(config, rows)

    with pytest.raises(SourceRepositoryError, match="not found or provenance"):
        repository.get_execution(uuid4())


def test_get_scope_executions_returns_candidates(
    config,
    provenance_row,
):
    repository, connection = make_repository(
        config,
        [provenance_row],
    )

    result = repository.get_scope_executions(provenance_row)

    assert result == [provenance_row]
    assert connection.cursor_instance.params == (
        "FR",
        "department",
        "34",
        "cadastre_etalab",
        "2026-09-01",
    )


def test_get_scope_executions_uses_composed_sql(
    config,
    provenance_row,
):
    repository, connection = make_repository(
        config,
        [provenance_row],
    )

    repository.get_scope_executions(provenance_row)

    assert isinstance(
        connection.cursor_instance.query,
        sql.Composable,
    )


@pytest.mark.parametrize(
    "anchor",
    [
        None,
        {},
        {"country_code": "FR"},
        {
            "country_code": "FR",
            "scope_type": "department",
            "scope_code": "34",
        },
    ],
)
def test_get_scope_executions_rejects_invalid_anchor(
    config,
    anchor,
):
    repository, _ = make_repository(config, [])

    with pytest.raises((TypeError, ValueError)):
        repository.get_scope_executions(anchor)
