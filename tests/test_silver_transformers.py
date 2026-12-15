from datetime import date
from decimal import Decimal
import uuid

import pytest

from scripts.ingestion.transformers.attribute import get_source_value
from scripts.ingestion.transformers.type import convert_value
from scripts.ingestion.transformers.feature import convert_feature
from scripts.ingestion.validators.geometry import (
    is_empty_geometry,
    normalize_expected_geometry_types,
    validate_geometry_type,
)


def test_get_source_value_supports_nested_properties_and_geometry():
    feature = {"properties": {"identifiant": "A1"}, "geometry": {"type": "Point"}}
    assert get_source_value(feature, "properties.identifiant") == "A1"
    assert get_source_value(feature, "geometry") == {"type": "Point"}
    assert get_source_value(feature, "properties.absent.value") is None


def test_convert_value_preserves_supported_conversions():
    assert convert_value("abc", "nom", {"type": "VARCHAR(5)"}, 1) == "abc"
    assert convert_value("12", "code", {"type": "INTEGER"}, 1) == 12
    assert convert_value(Decimal("12.0"), "code", {"type": "BIGINT"}, 1) == 12
    assert convert_value(True, "actif", {"type": "BOOLEAN"}, 1) is True
    assert convert_value("2026-12-15", "date", {"type": "DATE"}, 1) == date(2026, 12, 15)
    assert convert_value(None, "facultatif", {"type": "VARCHAR(5)"}, 1) is None


def test_convert_value_rejects_invalid_values():
    with pytest.raises(ValueError, match="Valeur NULL interdite"):
        convert_value(None, "obligatoire", {"type": "INTEGER", "nullable": False}, 7)
    with pytest.raises(ValueError, match="Valeur trop longue"):
        convert_value("abcdef", "nom", {"type": "VARCHAR(3)"}, 7)
    with pytest.raises(ValueError, match="Entier invalide"):
        convert_value("1.5", "code", {"type": "INTEGER"}, 7)
    with pytest.raises(ValueError, match="Booléen invalide"):
        convert_value("true", "actif", {"type": "BOOLEAN"}, 7)
    with pytest.raises(ValueError, match="Date invalide"):
        convert_value("15/12/2026", "date", {"type": "DATE"}, 7)


def test_geometry_validation_does_not_mutate_geometry():
    geometry = {"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 0]]] }
    original = {"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 0]]] }
    assert not is_empty_geometry(geometry)
    assert normalize_expected_geometry_types(["Polygon", "MultiPolygon"]) == ["Polygon", "MultiPolygon"]
    validate_geometry_type(geometry, ["Polygon", "MultiPolygon"], 4)
    assert geometry == original
    assert is_empty_geometry(None)
    assert is_empty_geometry({"type": "Polygon", "coordinates": []})
    with pytest.raises(ValueError, match="Type géométrique inattendu"):
        validate_geometry_type(geometry, "Point", 9)


def test_convert_feature_uses_contract_column_order_and_skips_defaults():
    execution_id = uuid.uuid4()
    feature = {
        "properties": {"code": "001", "nombre": "4"},
        "geometry": {"type": "Point", "coordinates": [1, 2]},
    }
    layer_config = {
        "dataset_layer": {"geometry": {"type": "Point"}},
        "columns": {
            "id": {"generation": "identity", "type": "BIGINT"},
            "code": {"source": "properties.code", "type": "VARCHAR(5)"},
            "nombre": {"source": "properties.nombre", "type": "INTEGER"},
            "execution_id": {"source": "execution_id", "type": "UUID"},
            "source_row_number": {"source": "source_row_number", "type": "BIGINT"},
            "geometry": {"source": "geometry", "type": "geometry(Point,2154)"},
            "created_at": {"default": "now()", "type": "TIMESTAMP"},
        },
    }
    row = convert_feature(feature, layer_config, execution_id, 12)
    assert row[:5] == ("001", 4, execution_id, 12, '{"type":"Point","coordinates":[1,2]}')
    assert len(row) == 5
