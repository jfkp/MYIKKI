from unittest.mock import Mock

import pytest

pytest.importorskip("psycopg")
from psycopg import sql

from scripts.ingestion.writers import PostgresWriter


@pytest.fixture
def layer_config():
    return {
        "layer_name": "parcelles",
        "schema": "silver",
        "table_name": "cad_parcelle",
        "source_srid": 2154,
        "columns": {
            "silver_id": {"type": "BIGINT", "generation": "identity"},
            "execution_id": {"type": "UUID", "source": "execution_id"},
            "source_row_number": {"type": "BIGINT", "source": "source_row_number"},
            "id": {"type": "VARCHAR(30)", "source": "properties.id"},
            "geometrie": {"type": "geometry(MultiPolygon,2154)", "source": "geometry"},
            "created_at": {"type": "TIMESTAMP", "default": "CURRENT_TIMESTAMP"},
        },
    }


def test_build_insert_query_omits_identity_and_default_columns(layer_config):
    query, columns = PostgresWriter().build_insert_query(layer_config)
    assert columns == ["execution_id", "source_row_number", "id", "geometrie"]
    rendered = query.as_string()
    assert 'INSERT INTO "silver"."cad_parcelle"' in rendered
    assert '"silver_id"' not in rendered
    assert '"created_at"' not in rendered
    assert "ST_SetSRID(ST_GeomFromGeoJSON(%s), 2154)" in rendered


def test_build_insert_query_rejects_empty_insert_columns(layer_config):
    layer_config["columns"] = {
        "id": {"generation": "identity"},
        "created_at": {"default": "CURRENT_TIMESTAMP"},
    }
    with pytest.raises(ValueError, match="Aucune colonne"):
        PostgresWriter().build_insert_query(layer_config)


def test_build_insert_query_rejects_invalid_srid(layer_config):
    layer_config["source_srid"] = 0
    with pytest.raises(ValueError, match="SRID source invalide"):
        PostgresWriter().build_insert_query(layer_config)


def test_write_batch_uses_executemany_and_returns_row_count():
    cursor = Mock()
    query = sql.SQL("INSERT INTO t (id) VALUES (%s)")
    rows = [(1,), (2,)]
    assert PostgresWriter().write_batch(cursor, query, rows) == 2
    cursor.executemany.assert_called_once_with(query, rows)


def test_write_batch_empty_batch_does_not_call_cursor():
    cursor = Mock()
    assert PostgresWriter().write_batch(cursor, sql.SQL("SELECT 1"), []) == 0
    cursor.executemany.assert_not_called()


def test_write_batch_requires_cursor_and_query():
    writer = PostgresWriter()
    with pytest.raises(ValueError, match="curseur"):
        writer.write_batch(None, sql.SQL("SELECT 1"), [(1,)])
    with pytest.raises(ValueError, match="requête"):
        writer.write_batch(Mock(), None, [(1,)])
