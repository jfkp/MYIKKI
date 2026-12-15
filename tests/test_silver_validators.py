from __future__ import annotations

import hashlib
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.ingestion.validators.bronze import validate_bronze_file
from scripts.ingestion.validators.schema import validate_loading_strategy


def test_validate_bronze_file_accepts_matching_hash_and_size(tmp_path: Path):
    content = b'{"type":"FeatureCollection","features":[]}'
    path = tmp_path / "source.geojson"
    path.write_bytes(content)
    dataset = {
        "content_path": str(path),
        "sha256": hashlib.sha256(content).hexdigest(),
        "file_size_bytes": len(content),
    }
    assert validate_bronze_file(dataset) == path.resolve()


def test_validate_bronze_file_rejects_wrong_hash(tmp_path: Path):
    path = tmp_path / "source.geojson"
    path.write_bytes(b"data")
    dataset = {
        "content_path": str(path),
        "sha256": "0" * 64,
        "file_size_bytes": 4,
    }
    with pytest.raises(ValueError, match="SHA-256 incorrect"):
        validate_bronze_file(dataset)


def test_validate_bronze_file_rejects_wrong_size(tmp_path: Path):
    path = tmp_path / "source.geojson"
    path.write_bytes(b"data")
    dataset = {
        "content_path": str(path),
        "sha256": hashlib.sha256(b"data").hexdigest(),
        "file_size_bytes": 99,
    }
    with pytest.raises(ValueError, match="Taille incorrecte"):
        validate_bronze_file(dataset)


def test_validate_loading_strategy_accepts_append():
    bundle = SimpleNamespace(ingestion=SimpleNamespace(loading={"strategy": "append"}))
    validate_loading_strategy(bundle)


def test_validate_loading_strategy_rejects_other_strategy():
    bundle = SimpleNamespace(ingestion=SimpleNamespace(loading={"strategy": "replace"}))
    with pytest.raises(ValueError, match="loading.strategy: append"):
        validate_loading_strategy(bundle)
