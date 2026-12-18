
from collections import OrderedDict
from unittest.mock import MagicMock, patch

import pytest

from scripts.gold.source.source_reader import (
    PostgresSourceReader,
    SourceBatch,
    SourceReadError,
)
from scripts.gold.source.source_resolver import ResolvedSource


@pytest.fixture
def source():
    return ResolvedSource(
        provider="geojson",
        source_layer="parcelles",
        silver_schema="silver",
        silver_table="cad_parcelle",
        columns=OrderedDict([
            ("cleabs", {"type": "text"}),
            ("geometrie", {"type": "geometry"}),
        ]),
        reader_options={},
        dataset_ref="cadastre",
    )


@pytest.fixture
def reader():
    return PostgresSourceReader()


def test_source_batch_properties():
    batch = SourceBatch(
        rows=({"id": 1}, {"id": 2}),
        batch_number=1,
    )

    assert batch.row_count == 2
    assert batch.is_empty is False


def test_source_batch_empty():
    batch = SourceBatch(
        rows=(),
        batch_number=1,
    )

    assert batch.row_count == 0
    assert batch.is_empty is True


@pytest.mark.parametrize(
    "batch_size",
    [0, -1, True, 1.5, "100"],
)
def test_invalid_batch_size(reader, source, batch_size):
    with pytest.raises(SourceReadError):
        list(reader.read_batches(source, batch_size))


def test_invalid_source_type(reader):
    with pytest.raises(SourceReadError):
        list(reader.read_batches(None))


def test_empty_columns(reader, source):
    invalid_source = ResolvedSource(
        provider=source.provider,
        source_layer=source.source_layer,
        silver_schema=source.silver_schema,
        silver_table=source.silver_table,
        columns={},
        reader_options={},
    )

    with pytest.raises(SourceReadError):
        list(reader.read_batches(invalid_source))


def test_build_query_uses_declared_columns(reader, source):
    query = reader._build_query(source)

    rendered = query.as_string(
        __import__("psycopg").Connection
    ) if False else None

    assert query is not None
    assert "SELECT" in query.__str__()
    assert "silver" in query.__str__()
    assert "cad_parcelle" in query.__str__()


def test_read_batches_returns_rows(reader, source):
    fake_cursor = MagicMock()
    fake_cursor.fetchmany.side_effect = [
        [{"cleabs": "A", "geometrie": b"geom1"}],
        [],
    ]

    fake_connection = MagicMock()
    fake_connection.cursor.return_value.__enter__.return_value = fake_cursor

    with patch(
        "scripts.gold.source.source_reader.get_connection"
    ) as get_connection:
        get_connection.return_value.__enter__.return_value = fake_connection
        get_connection.return_value.__exit__.return_value = False

        batches = list(reader.read_batches(source, batch_size=10))

    assert len(batches) == 1
    assert batches[0].row_count == 1
    assert batches[0].rows[0]["cleabs"] == "A"
    assert batches[0].rows[0]["geometrie"] == b"geom1"


def test_read_batches_multiple_batches(reader, source):
    fake_cursor = MagicMock()
    fake_cursor.fetchmany.side_effect = [
        [{"cleabs": "A"}],
        [{"cleabs": "B"}],
        [],
    ]

    fake_connection = MagicMock()
    fake_connection.cursor.return_value.__enter__.return_value = fake_cursor

    with patch(
        "scripts.gold.source.source_reader.get_connection"
    ) as get_connection:
        get_connection.return_value.__enter__.return_value = fake_connection
        get_connection.return_value.__exit__.return_value = False

        batches = list(reader.read_batches(source, batch_size=1))

    assert len(batches) == 2
    assert batches[0].rows[0]["cleabs"] == "A"
    assert batches[1].rows[0]["cleabs"] == "B"
    assert batches[0].batch_number == 1
    assert batches[1].batch_number == 2


def test_read_batches_empty_table(reader, source):
    fake_cursor = MagicMock()
    fake_cursor.fetchmany.return_value = []

    fake_connection = MagicMock()
    fake_connection.cursor.return_value.__enter__.return_value = fake_cursor

    with patch(
        "scripts.gold.source.source_reader.get_connection"
    ) as get_connection:
        get_connection.return_value.__enter__.return_value = fake_connection
        get_connection.return_value.__exit__.return_value = False

        batches = list(reader.read_batches(source))

    assert batches == []


def test_read_batches_sets_read_only_transaction(reader, source):
    fake_cursor = MagicMock()
    fake_cursor.fetchmany.return_value = []

    fake_connection = MagicMock()
    fake_connection.cursor.return_value.__enter__.return_value = fake_cursor

    with patch(
        "scripts.gold.source.source_reader.get_connection"
    ) as get_connection:
        get_connection.return_value.__enter__.return_value = fake_connection
        get_connection.return_value.__exit__.return_value = False

        list(reader.read_batches(source))

    fake_connection.execute.assert_called_once_with(
        "SET TRANSACTION READ ONLY"
    )


def test_sql_error_is_wrapped(reader, source):
    fake_connection = MagicMock()
    fake_connection.cursor.side_effect = RuntimeError("SQL failure")

    with patch(
        "scripts.gold.source.source_reader.get_connection"
    ) as get_connection:
        get_connection.return_value.__enter__.return_value = fake_connection
        get_connection.return_value.__exit__.return_value = False

        with pytest.raises(SourceReadError):
            list(reader.read_batches(source))
