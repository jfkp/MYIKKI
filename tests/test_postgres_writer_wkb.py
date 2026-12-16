import pytest

pytest.importorskip("psycopg")
from scripts.ingestion.writers import PostgresWriter


def test_writer_uses_wkb_constructor_for_geopackage_geometry():
    layer_config = {
        "layer_name": "batiment",
        "schema": "silver",
        "table_name": "bdt_batiment",
        "source_srid": 2154,
        "geometry_encoding": "wkb",
        "columns": {
            "execution_id": {"type": "UUID", "source": "execution_id"},
            "geom": {"type": "geometry(MULTIPOLYGONZ,2154)", "source": "geometry"},
        },
    }
    query, columns = PostgresWriter().build_insert_query(layer_config)
    rendered = query.as_string()
    assert columns == ["execution_id", "geom"]
    assert "ST_GeomFromWKB(%s, 2154)" in rendered
    assert "ST_GeomFromGeoJSON" not in rendered
