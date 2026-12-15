from __future__ import annotations

from typing import Any


def normalize_expected_geometry_types(value: Any) -> list[str]:
    """Normalise la déclaration geometry.type du contrat Dataset."""
    if isinstance(value, str) and value.strip():
        return [value.strip()]

    if (
        isinstance(value, list)
        and value
        and all(isinstance(item, str) and item.strip() for item in value)
    ):
        return [item.strip() for item in value]

    raise ValueError(f"Déclaration geometry.type invalide : {value!r}.")


def is_empty_geometry(geometry: Any) -> bool:
    """Détecte une géométrie absente ou sans coordonnées exploitables."""
    if not isinstance(geometry, dict):
        return True

    coordinates = geometry.get("coordinates")
    if not isinstance(coordinates, list) or not coordinates:
        return True

    return False


def validate_geometry_type(geometry: Any, expected_types: Any, row_number: int) -> None:
    """Valide présence, structure minimale et type, sans modifier la géométrie."""
    if is_empty_geometry(geometry):
        raise ValueError(f"Géométrie absente ou vide à la ligne {row_number}.")

    allowed_types = normalize_expected_geometry_types(expected_types)
    geometry_type = geometry.get("type")
    if geometry_type not in allowed_types:
        raise ValueError(
            f"Type géométrique inattendu à la ligne {row_number} : "
            f"{geometry_type!r} (attendu : {', '.join(allowed_types)})."
        )
