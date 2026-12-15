from __future__ import annotations

import hashlib
import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pytest

from scripts.common.content_store import publish_content


def _publish_from_process(args: tuple[str, str, str, str]) -> tuple[str, bool]:
    """Worker de test au niveau module pour le démarrage multiprocessing Windows."""
    temporary_path, content_root, sha256, suffix = args
    path, already_present = publish_content(
        Path(temporary_path),
        Path(content_root),
        sha256,
        suffix=suffix,
    )
    return str(path), already_present


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def test_publish_new_content(tmp_path: Path) -> None:
    data = b"cadastre-geojson-content"
    temporary = tmp_path / "download.part"
    temporary.write_bytes(data)

    path, already_present = publish_content(
        temporary,
        tmp_path / "bronze",
        _sha256(data),
        suffix=".geojson.gz",
    )

    assert path.name == f"{_sha256(data)}.geojson.gz"
    assert path.read_bytes() == data
    assert already_present is False
    assert not temporary.exists()


def test_reuse_existing_content_with_same_suffix(tmp_path: Path) -> None:
    data = b"same-content"
    sha256 = _sha256(data)
    content_root = tmp_path / "bronze"

    first = tmp_path / "first.part"
    first.write_bytes(data)
    first_path, first_reused = publish_content(first, content_root, sha256, suffix=".json.gz")

    second = tmp_path / "second.part"
    second.write_bytes(data)
    second_path, second_reused = publish_content(second, content_root, sha256, suffix=".json.gz")

    assert first_path == second_path
    assert first_reused is False
    assert second_reused is True
    assert not second.exists()


def test_reuse_existing_content_with_different_suffix(tmp_path: Path) -> None:
    data = b"same-bytes-different-logical-format"
    sha256 = _sha256(data)
    content_root = tmp_path / "bronze"

    first = tmp_path / "first.part"
    first.write_bytes(data)
    first_path, _ = publish_content(first, content_root, sha256, suffix=".geojson.gz")

    second = tmp_path / "second.part"
    second.write_bytes(data)
    second_path, already_present = publish_content(
        second, content_root, sha256, suffix=".csv.gz"
    )

    assert second_path == first_path
    assert second_path.suffixes == [".geojson", ".gz"]
    assert already_present is True
    assert not second.exists()
    assert len(list(first_path.parent.glob(f"{sha256}.*"))) == 1


def test_reject_corrupted_existing_object(tmp_path: Path) -> None:
    data = b"expected-content"
    sha256 = _sha256(data)
    content_root = tmp_path / "bronze"
    object_dir = content_root / sha256[:2]
    object_dir.mkdir(parents=True)
    (object_dir / f"{sha256}.json.gz").write_bytes(b"corrupted")

    temporary = tmp_path / "new.part"
    temporary.write_bytes(data)

    with pytest.raises(RuntimeError, match="corrompu"):
        publish_content(temporary, content_root, sha256, suffix=".csv.gz")

    # En cas d'anomalie, le temporaire est conservé pour diagnostic/reprise.
    assert temporary.exists()


def test_reject_temporary_hash_mismatch(tmp_path: Path) -> None:
    temporary = tmp_path / "wrong.part"
    temporary.write_bytes(b"wrong")

    with pytest.raises(ValueError, match="ne correspond pas"):
        publish_content(temporary, tmp_path / "bronze", _sha256(b"expected"))

    assert temporary.exists()


def test_reject_invalid_suffix(tmp_path: Path) -> None:
    temporary = tmp_path / "input.part"
    temporary.write_bytes(b"data")

    with pytest.raises(ValueError, match="suffix"):
        publish_content(temporary, tmp_path / "bronze", _sha256(b"data"), suffix="../escape")


def test_concurrent_different_suffixes_publish_one_physical_object(tmp_path: Path) -> None:
    data = b"identical-payload-for-concurrent-publish"
    sha256 = _sha256(data)
    content_root = tmp_path / "bronze"
    first = tmp_path / "first.part"
    second = tmp_path / "second.part"
    first.write_bytes(data)
    second.write_bytes(data)

    tasks = [
        (str(first), str(content_root), sha256, ".geojson.gz"),
        (str(second), str(content_root), sha256, ".csv.gz"),
    ]
    with ProcessPoolExecutor(
        max_workers=2, mp_context=multiprocessing.get_context("spawn")
    ) as executor:
        results = list(executor.map(_publish_from_process, tasks))

    published_paths = {path for path, _ in results}
    assert len(published_paths) == 1
    assert sorted(reused for _, reused in results) == [False, True]

    object_dir = content_root / sha256[:2]
    physical_objects = list(object_dir.glob(f"{sha256}.*"))
    assert len(physical_objects) == 1
    assert physical_objects[0].read_bytes() == data
    assert not first.exists()
    assert not second.exists()
