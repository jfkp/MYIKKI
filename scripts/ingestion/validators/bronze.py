from __future__ import annotations

import hashlib
import logging
import uuid

from pathlib import Path
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from scripts.common.config_bundle import ConfigBundle

logger = logging.getLogger("silver-loader")


def calculate_file_metadata(path: Path) -> tuple[str, int]:
    digest = hashlib.sha256()
    size = 0

    with path.open("rb") as file:
        while chunk := file.read(1024 * 1024):
            digest.update(chunk)
            size += len(chunk)

    return digest.hexdigest(), size


def validate_bronze_file(dataset: dict[str, Any]) -> Path:
    raw_path = dataset.get("content_path")
    if not raw_path:
        raise ValueError("Le chemin physique de l'objet Bronze est absent.")

    path = Path(raw_path)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    path = path.resolve()

    if not path.is_file():
        raise FileNotFoundError(f"Objet Bronze introuvable : {path}")

    actual_sha256, actual_size = calculate_file_metadata(path)

    if actual_sha256 != dataset.get("sha256"):
        raise ValueError(
            "SHA-256 incorrect : "
            f"{actual_sha256} != {dataset.get('sha256')}"
        )

    if actual_size != dataset.get("file_size_bytes"):
        raise ValueError(
            "Taille incorrecte : "
            f"{actual_size} != {dataset.get('file_size_bytes')}"
        )

    logger.info(
        "Intégrité Bronze validée : SHA-256=%s, taille=%s octets.",
        actual_sha256,
        actual_size,
    )
    return path


def validate_acquired_dataset(
    dataset: dict[str, Any],
    acquisition_id: uuid.UUID,
    layer_name: str,
    scope: dict[str, str],
    bundle: ConfigBundle,
    layer_config: dict[str, Any],
) -> None:
    expected = {
        "acquisition_id": acquisition_id,
        "resource_name": layer_name,
        "country_code": scope["country_code"],
        "scope_type": scope["scope_type"],
        "scope_code": scope["scope_code"],
        "source_name": bundle.dataset.provider["source_name"],
    }

    for field, expected_value in expected.items():
        actual_value = dataset.get(field)
        if actual_value != expected_value:
            raise ValueError(
                f"Incohérence des métadonnées Bronze pour {field} : "
                f"{actual_value!r} != {expected_value!r}."
            )

    expected_format = str(layer_config["file"].get("format", "")).lower()
    actual_format = str(dataset.get("file_format", "")).lower()
    if actual_format != expected_format:
        raise ValueError(
            f"Format Bronze inattendu : {actual_format!r} != {expected_format!r}."
        )

    expected_compression = layer_config["compression"]
    actual_compression = str(dataset.get("compression") or "none").lower()
    if actual_compression != expected_compression:
        raise ValueError(
            f"Compression Bronze inattendue : {actual_compression!r} "
            f"!= {expected_compression!r}."
        )

