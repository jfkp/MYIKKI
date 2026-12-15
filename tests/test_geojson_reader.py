import gzip
import json
from pathlib import Path

import pytest

import sys
from types import SimpleNamespace

from scripts.ingestion.readers.geojson_reader import GeoJSONReader


def _payload():
    return {
        "type": "FeatureCollection",
        "features": [
            {"type": "Feature", "properties": {"id": 1}, "geometry": {"type": "Point", "coordinates": [1, 2]}},
            {"type": "Feature", "properties": {"id": 2}, "geometry": {"type": "Point", "coordinates": [3, 4]}},
        ],
    }


@pytest.mark.parametrize("compression", ["none", "gzip"])
def test_reader_streams_features_from_supported_compressions(tmp_path: Path, compression: str, monkeypatch):
    path = tmp_path / ("features.json.gz" if compression == "gzip" else "features.json")
    data = json.dumps(_payload()).encode("utf-8")
    if compression == "gzip":
        with gzip.open(path, "wb") as stream:
            stream.write(data)
    else:
        path.write_bytes(data)

    # Le test porte sur l'ouverture du flux et la délégation au parseur.
    # ijson est une dépendance du projet et est simulé dans cet environnement.
    class Parser:
        @staticmethod
        def items(stream, prefix):
            assert prefix == "features.item"
            return iter(json.load(stream)["features"])

    monkeypatch.setitem(sys.modules, "ijson", Parser)
    features = list(GeoJSONReader().read(path, compression))

    assert len(features) == 2
    assert features[0]["properties"]["id"] == 1
    assert features[1]["properties"]["id"] == 2


def test_reader_rejects_unsupported_compression(tmp_path: Path, monkeypatch):
    path = tmp_path / "features.json"
    path.write_text(json.dumps(_payload()), encoding="utf-8")

    class Parser:
        @staticmethod
        def items(stream, prefix):
            return iter(json.load(stream)["features"])

    monkeypatch.setitem(sys.modules, "ijson", Parser)
    with pytest.raises(ValueError, match="Compression non supportée"):
        list(GeoJSONReader().read(path, "zip"))
