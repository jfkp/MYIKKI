
"""Adapters resolving Gold object loaders from the object registry."""

from __future__ import annotations

from typing import Any

from scripts.gold.objects.object_registry import ObjectRegistry


class ObjectRegistryLoaderResolver:
    """Resolve a Gold loader declared by an object's loader_type."""

    def __init__(self, registry: ObjectRegistry) -> None:
        if not isinstance(registry, ObjectRegistry):
            raise TypeError("registry must be an ObjectRegistry.")

        self._registry = registry

    def resolve(self, object_config: Any) -> Any:
        """Return the registered loader for the supplied object."""
        return self._registry.get_loader_for_object(object_config)
