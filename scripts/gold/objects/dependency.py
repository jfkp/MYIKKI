
"""Dependency resolution and deterministic ordering for Gold objects."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from scripts.gold.models import GoldObjectConfig


def _get_value(config: Any, key: str, default: Any = None) -> Any:
    """Read a property from a legacy mapping or a V2 configuration object."""
    if isinstance(config, Mapping):
        return config.get(key, default)

    return getattr(config, key, default)


def _get_load_order(config: Any, object_name: str) -> int | None:
    """Validate and return an optional load order."""
    order = _get_value(config, "load_order")

    if order is None:
        return None

    if isinstance(order, bool) or not isinstance(order, int):
        raise ValueError(
            f"load_order absent ou invalide pour l'objet Gold {object_name!r}."
        )

    return order


def _get_dependencies(config: Any, object_name: str) -> tuple[str, ...]:
    """Validate and normalize declared dependencies."""
    declared = _get_value(config, "depends_on", ())

    if not isinstance(declared, (list, tuple)):
        raise ValueError(
            f"depends_on invalide pour l'objet Gold {object_name!r}."
        )

    if any(not isinstance(dep, str) or not dep.strip() for dep in declared):
        raise ValueError(
            f"depends_on invalide pour l'objet Gold {object_name!r}."
        )

    dependencies = tuple(declared)

    if len(dependencies) != len(set(dependencies)):
        raise ValueError(
            f"Dépendance déclarée plusieurs fois pour l'objet Gold "
            f"{object_name!r}."
        )

    return dependencies


def _is_enabled(config: Any) -> bool:
    """Return whether a configured object is enabled."""
    return _get_value(config, "enabled", True) is True


def order_gold_objects(
    active_objects: Mapping[str, Any],
    all_objects: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Order active Gold objects according to dependencies and load_order.

    Supports both:
    - legacy mappings (dict-based configuration);
    - GoldConfig V2 objects (GoldObjectConfig).

    Dependencies always take precedence over load_order.

    Explicit load_order values must be unique. Objects without an explicit
    load_order are placed after explicitly ordered objects and sorted by name.
    """
    if not isinstance(active_objects, Mapping) or not active_objects:
        raise ValueError("Aucun objet Gold actif à ordonnancer.")

    configured_objects = (
        all_objects if all_objects is not None else active_objects
    )

    if not isinstance(configured_objects, Mapping):
        raise ValueError("La configuration des objets Gold doit être un mapping.")

    # Validate active object definitions and their optional load_order.
    load_orders: dict[str, int | None] = {}

    for key, config in active_objects.items():
        if not isinstance(key, str) or not key.strip():
            raise ValueError("Nom d'objet Gold invalide.")

        if isinstance(config, GoldObjectConfig):
            if config.name != key:
                raise ValueError(
                    f"Incohérence entre la clé {key!r} et le nom "
                    f"de l'objet Gold {config.name!r}."
                )

        load_orders[key] = _get_load_order(config, key)

    explicit_orders = [
        order for order in load_orders.values() if order is not None
    ]

    if len(explicit_orders) != len(set(explicit_orders)):
        raise ValueError(
            "Deux objets Gold ou plus possèdent le même load_order."
        )

    # Build the dependency graph.
    dependents: dict[str, list[str]] = {
        key: [] for key in active_objects
    }
    in_degree: dict[str, int] = {
        key: 0 for key in active_objects
    }

    for key, config in active_objects.items():
        dependencies = _get_dependencies(config, key)

        for dependency in dependencies:
            if dependency not in configured_objects:
                raise ValueError(
                    f"Dépendance inconnue pour l'objet Gold {key!r} : "
                    f"{dependency!r}."
                )

            if not _is_enabled(configured_objects[dependency]):
                raise ValueError(
                    f"Dépendance désactivée pour l'objet Gold {key!r} : "
                    f"{dependency!r} doit être activée."
                )

            if dependency not in active_objects:
                raise ValueError(
                    f"Dépendance désactivée pour l'objet Gold {key!r} : "
                    f"{dependency!r} doit être activée."
                )

            dependents[dependency].append(key)
            in_degree[key] += 1

    # Explicit load_order first; missing values are ordered by object name.
    def sort_key(object_key: str) -> tuple[bool, int, str]:
        order = load_orders[object_key]

        return (
            order is None,
            order if order is not None else 0,
            object_key,
        )

    ready = sorted(
        (
            key
            for key, degree in in_degree.items()
            if degree == 0
        ),
        key=sort_key,
    )

    ordered_keys: list[str] = []

    # Topological sort.
    while ready:
        current = ready.pop(0)
        ordered_keys.append(current)

        for dependent in dependents[current]:
            in_degree[dependent] -= 1

            if in_degree[dependent] == 0:
                ready.append(dependent)

        ready.sort(key=sort_key)

    # Detect cycles.
    if len(ordered_keys) != len(active_objects):
        cyclic_objects = sorted(
            key
            for key, degree in in_degree.items()
            if degree > 0
        )

        raise ValueError(
            "Cycle détecté dans les dépendances Gold : "
            f"{cyclic_objects}."
        )

    return {
        key: active_objects[key]
        for key in ordered_keys
    }
