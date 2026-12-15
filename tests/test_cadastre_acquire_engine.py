from __future__ import annotations

import hashlib
import json
from pathlib import Path
from uuid import uuid4

import pytest

from scripts.cadastre import acquire as acquire_module


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class FakeResponse:
    def __init__(self, chunks: list[bytes], status_error: Exception | None = None):
        self.chunks = chunks
        self.status_error = status_error

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def raise_for_status(self):
        if self.status_error:
            raise self.status_error

    def iter_content(self, chunk_size: int):
        yield from self.chunks


def test_safe_relative_path_accepts_nested_relative_path() -> None:
    assert acquire_module._safe_relative_path(
        "acquisitions/123/manifest.json", "manifest_path"
    ) == Path("acquisitions/123/manifest.json")


@pytest.mark.parametrize("value", ["../escape", "a/../../escape"])
def test_safe_relative_path_rejects_escape(value: str) -> None:
    with pytest.raises(ValueError, match="chemin relatif"):
        acquire_module._safe_relative_path(value, "storage.path")


def test_safe_relative_path_rejects_absolute_path(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="chemin relatif"):
        acquire_module._safe_relative_path(str(tmp_path.resolve()), "storage.path")


def test_resolve_scope_normalizes_deduplicates_and_preserves_order() -> None:
    scope_type, departments = acquire_module._resolve_scope(
        {"type": "department", "codes": ["34", "1", "34", "2A"]}
    )
    assert scope_type == "department"
    assert departments == ["34", "01", "2A"]


def test_resolve_scope_rejects_unsupported_scope() -> None:
    with pytest.raises(ValueError, match="prend en charge"):
        acquire_module._resolve_scope({"type": "commune", "codes": ["34172"]})


def test_resolve_scope_requires_explicit_codes_for_national() -> None:
    with pytest.raises(ValueError, match="découverte automatique"):
        acquire_module._resolve_scope({"type": "national", "codes": []})


def test_verify_reusable_dataset_accepts_consistent_file(tmp_path: Path) -> None:
    payload = b"valid-bronze-content"
    path = tmp_path / "object.geojson.gz"
    path.write_bytes(payload)
    candidate = {
        "content_path": str(path),
        "sha256": _sha256(payload),
        "file_size_bytes": len(payload),
        "acquisition_id": uuid4(),
        "dataset_version_id": 42,
    }

    result, error = acquire_module.verify_reusable_dataset(
        candidate, "https://example.test/data", "source.geojson.gz"
    )

    assert error is None
    assert result is not None
    assert result["status"] == "SUCCESS"
    assert result["dataset_reused"] is True
    assert result["validation"]["sha256_matches"] is True


@pytest.mark.parametrize(
    ("candidate_updates", "expected_error"),
    [
        ({"content_path": None}, "Aucun chemin physique"),
        ({"sha256": None}, "Aucun SHA-256"),
        ({"file_size_bytes": None}, "Aucune taille"),
    ],
)
def test_verify_reusable_dataset_rejects_missing_metadata(
    tmp_path: Path, candidate_updates: dict, expected_error: str
) -> None:
    payload = b"valid-bronze-content"
    path = tmp_path / "object.geojson.gz"
    path.write_bytes(payload)
    candidate = {
        "content_path": str(path),
        "sha256": _sha256(payload),
        "file_size_bytes": len(payload),
    }
    candidate.update(candidate_updates)

    result, error = acquire_module.verify_reusable_dataset(
        candidate, "https://example.test/data", "source.geojson.gz"
    )

    assert result is None
    assert error is not None and expected_error in error


def test_verify_reusable_dataset_rejects_size_mismatch(tmp_path: Path) -> None:
    path = tmp_path / "object.geojson.gz"
    path.write_bytes(b"payload")
    candidate = {
        "content_path": str(path),
        "sha256": _sha256(b"payload"),
        "file_size_bytes": 999,
    }

    result, error = acquire_module.verify_reusable_dataset(
        candidate, "https://example.test/data", "source.geojson.gz"
    )

    assert result is None
    assert "Taille incohérente" in error


def test_verify_reusable_dataset_rejects_hash_mismatch(tmp_path: Path) -> None:
    path = tmp_path / "object.geojson.gz"
    path.write_bytes(b"payload")
    candidate = {
        "content_path": str(path),
        "sha256": _sha256(b"different"),
        "file_size_bytes": len(b"payload"),
    }

    result, error = acquire_module.verify_reusable_dataset(
        candidate, "https://example.test/data", "source.geojson.gz"
    )

    assert result is None
    assert "SHA-256 incohérent" in error


def test_write_manifest_writes_valid_json_atomically(tmp_path: Path) -> None:
    manifest_path = tmp_path / "acquisition" / "manifest.json"
    payload = {"status": "RUNNING", "layers": ["parcelles", "communes"]}

    acquire_module.write_manifest(manifest_path, payload)

    assert json.loads(manifest_path.read_text(encoding="utf-8")) == payload
    assert not manifest_path.with_suffix(".json.tmp").exists()


def test_download_layer_downloads_validates_and_publishes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    payload = b"compressed-geojson-placeholder"
    destination = tmp_path / "acquisition" / "34" / "parcelles.json.gz"
    destination.parent.mkdir(parents=True)
    content_root = tmp_path / "bronze" / "objects"
    validation = {
        "file_exists": True,
        "gzip_valid": True,
        "json_valid": True,
        "geojson_valid": True,
        "sha256": _sha256(payload),
        "file_size_bytes": len(payload),
        "uncompressed_size_bytes": 120,
        "feature_count": 3,
        "null_geometry_count": 0,
    }
    monkeypatch.setattr(
        acquire_module.requests,
        "get",
        lambda *args, **kwargs: FakeResponse([payload[:8], payload[8:]]),
    )
    monkeypatch.setattr(acquire_module, "validate_dataset", lambda path: validation)

    def fake_publish(*, temporary_path, content_root, expected_sha256, suffix):
        object_dir = Path(content_root) / expected_sha256[:2]
        object_dir.mkdir(parents=True, exist_ok=True)
        object_path = object_dir / f"{expected_sha256}{suffix}"
        Path(temporary_path).replace(object_path)
        return object_path, False

    monkeypatch.setattr(acquire_module, "publish_content", fake_publish)

    result = acquire_module.download_layer(
        url="https://example.test/parcelles.json.gz",
        destination=destination,
        content_root=content_root,
        timeout=10,
        retries=0,
        chunk_size=8,
        content_suffix=".json.gz",
    )

    assert result["status"] == "SUCCESS"
    assert result["feature_count"] == 3
    assert result["sha256"] == _sha256(payload)
    assert Path(result["content_path"]).read_bytes() == payload
    assert not destination.with_suffix(".json.gz.part").exists()


def test_download_layer_retries_invalid_package_and_returns_failed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    destination = tmp_path / "acquisition" / "34" / "parcelles.json.gz"
    destination.parent.mkdir(parents=True)
    calls = {"http": 0, "validation": 0}

    def fake_get(*args, **kwargs):
        calls["http"] += 1
        return FakeResponse([b"invalid-package"])

    def fake_validate(path):
        calls["validation"] += 1
        return {
            "file_exists": True,
            "gzip_valid": False,
            "json_valid": False,
            "geojson_valid": False,
        }

    monkeypatch.setattr(acquire_module.requests, "get", fake_get)
    monkeypatch.setattr(acquire_module, "validate_dataset", fake_validate)
    monkeypatch.setattr(acquire_module.time, "sleep", lambda seconds: None)

    result = acquire_module.download_layer(
        url="https://example.test/parcelles.json.gz",
        destination=destination,
        content_root=tmp_path / "bronze" / "objects",
        timeout=10,
        retries=1,
        chunk_size=8,
        content_suffix=".json.gz",
    )

    assert result["status"] == "FAILED"
    assert result["attempts"] == 2
    assert calls == {"http": 2, "validation": 2}
    assert not destination.with_suffix(".json.gz.part").exists()


def test_persist_failed_dataset_only_registers_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[dict] = []

    monkeypatch.setattr(
        acquire_module,
        "register_acquisition_dataset",
        lambda **kwargs: calls.append(kwargs),
    )
    # Une acquisition échouée ne doit pas créer d'objet ni de version.
    monkeypatch.setattr(
        acquire_module,
        "register_acquired_dataset",
        lambda **kwargs: pytest.fail(
            "register_acquired_dataset ne doit pas être appelé pour un échec"
        ),
    )

    acquisition_id = uuid4()
    acquire_module.persist_dataset_result(
        acquisition_id=acquisition_id,
        source_name="cadastre_etalab",
        vintage="2026-09-01",
        country_code="FR",
        scope_type="department",
        scope_code="34",
        resource_name="parcelles",
        result={
            "status": "FAILED",
            "url": "https://example.test/file",
            "error": "404",
            "attempts": 2,
        },
        file_format="geojson",
        compression="gzip",
    )

    assert len(calls) == 1
    assert calls[0]["acquisition_id"] == acquisition_id
    assert calls[0]["resource_name"] == "parcelles"
    assert calls[0]["acquisition_status"] == "FAILED"
    assert calls[0]["dataset_version_id"] is None
    assert calls[0]["sha256"] is None
    assert calls[0]["file_size_bytes"] is None
    assert calls[0]["attempts"] == 2
    assert calls[0]["error_message"] == "404"


def test_persist_success_uses_atomic_metadata_registration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[dict] = []

    monkeypatch.setattr(
        acquire_module,
        "register_acquired_dataset",
        lambda **kwargs: calls.append(kwargs),
    )
    monkeypatch.setattr(
        acquire_module,
        "register_acquisition_dataset",
        lambda **kwargs: pytest.fail(
            "La persistance réussie doit passer par register_acquired_dataset"
        ),
    )

    acquisition_id = uuid4()
    payload = b"payload"
    acquire_module.persist_dataset_result(
        acquisition_id=acquisition_id,
        source_name="cadastre_etalab",
        vintage="2026-09-01",
        country_code="FR",
        scope_type="department",
        scope_code="34",
        resource_name="parcelles",
        result={
            "status": "SUCCESS",
            "url": "https://example.test/file",
            "sha256": _sha256(payload),
            "content_path": "/bronze/objects/object.geojson.gz",
            "file_size_bytes": len(payload),
            "attempts": 1,
        },
        file_format="geojson",
        compression="gzip",
    )

    assert len(calls) == 1
    assert calls[0] == {
        "acquisition_id": acquisition_id,
        "source_name": "cadastre_etalab",
        "vintage": "2026-09-01",
        "resource_name": "parcelles",
        "country_code": "FR",
        "scope_type": "department",
        "scope_code": "34",
        "file_format": "geojson",
        "compression": "gzip",
        "sha256": _sha256(payload),
        "storage_path": "/bronze/objects/object.geojson.gz",
        "file_size_bytes": len(payload),
        "source_url": "https://example.test/file",
        "attempts": 1,
    }
