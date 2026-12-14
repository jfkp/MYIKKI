"""Tests unitaires portables du normaliseur DDL V2 (à placer dans tests/)."""
from scripts.ddl.normalizer import _geometry_from_type, _columns, _constraints, _indexes


def test_geometry_xyz_keeps_sql_type_srid_and_dimensions():
    geometry = _geometry_from_type(
        "geometry(MULTIPOLYGONZ,2154)",
        {"type": "MultiPolygon", "crs": "EPSG:2154", "dimensions": "XYZ", "has_z": True, "has_m": False},
    )
    assert geometry["geometry_type"] == "MULTIPOLYGON"
    assert geometry["srid"] == 2154
    assert geometry["dimensions"] == "XYZ"
    assert geometry["has_z"] is True
    assert geometry["has_m"] is False
    assert geometry["sql_type"] == "geometry(MULTIPOLYGONZ,2154)"


def test_geometry_xy_from_cadastre_contract():
    geometry = _geometry_from_type(
        "geometry(Polygon,4326)",
        {"type": "Polygon", "crs": "EPSG:4326"},
    )
    assert geometry["geometry_type"] == "POLYGON"
    assert geometry["srid"] == 4326
    assert geometry["dataset_geometry_type"] == "Polygon"
    assert geometry["dataset_srid"] == 4326


def test_column_semantics_are_attached_without_creating_sql_constraints():
    layer = {
        "properties": {
            "cleabs": {
                "type": "string", "source_type": "TEXT(24)",
                "semantic": {"definition": "Identifiant IGN", "possible_values": ["A", "B"], "max_length": "24"},
            }
        }
    }
    columns = _columns({"columns": {"cleabs": {"type": "TEXT", "source": "properties.cleabs"}}}, layer)
    column = columns[0]
    assert column.semantic["definition"] == "Identifiant IGN"
    assert column.source_type == "TEXT(24)"
    assert column.possible_values == ["A", "B"]
    assert column.max_length == "24"
    assert _constraints({"columns": {"cleabs": {"type": "TEXT"}}}) == []


def test_constraints_and_indexes_are_normalized_from_ingestion_only():
    raw = {
        "columns": {"id": {"type": "BIGINT", "primary_key": True}},
        "constraints": {"checks": [{"name": "ck_positive", "expression": "id > 0"}]},
        "indexes": [{"columns": ["id"], "type": "btree"}],
    }
    constraints = _constraints(raw)
    indexes = _indexes(raw)
    assert {c.kind for c in constraints} == {"primary_key", "check"}
    assert len(indexes) == 1 and indexes[0].method == "btree"
