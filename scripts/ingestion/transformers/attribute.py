from __future__ import annotations

from typing import Any


def get_source_value(feature: dict[str, Any], source: str) -> Any:
    """Extrait une valeur depuis une propriété source, avec notation pointée."""
    if source == "geometry":
        return feature.get("geometry")

    current: Any = feature
    for part in source.split("."):
        if not isinstance(current, dict):
            return None
        current = current.get(part)

    return current
