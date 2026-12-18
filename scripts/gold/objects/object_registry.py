
"""Registry for Gold loaders, transformations and domain extensions.

The registry is deliberately independent from domain configuration and does
not instantiate or execute registered components.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any


_IDENTIFIER_PATTERN = re.compile(
    r"^[A-Za-z][A-Za-z0-9_.:-]*$"
)


class RegistryError(ValueError):
    """Raised when a registry operation cannot be completed."""


class ObjectRegistry:
    """Isolated registry of Gold execution components.

    Loaders, transformations and extensions use separate namespaces.
    Registered values can be classes, functions, factories or instances.
    The registry only resolves them; execution belongs to the engine.
    """

    def __init__(self) -> None:
        self._loaders: dict[str, Any] = {}
        self._transformations: dict[str, Any] = {}
        self._extensions: dict[str, Any] = {}

    # ------------------------------------------------------------------
    # Identifier validation
    # ------------------------------------------------------------------

    @staticmethod
    def _validate_identifier(identifier: str, namespace: str) -> str:
        if not isinstance(identifier, str):
            raise RegistryError(
                f"{namespace}: identifier must be a string."
            )

        # Reject empty identifiers and whitespace-only identifiers.
        if not identifier.strip():
            raise RegistryError(
                f"{namespace}: invalid identifier {identifier!r}: "
                "identifier cannot be empty."
            )

        # Do not normalize identifiers: leading or trailing spaces
        # must be rejected rather than silently removed.
        if not _IDENTIFIER_PATTERN.fullmatch(identifier):
            raise RegistryError(
                f"{namespace}: invalid identifier {identifier!r}."
            )

        return identifier

    @staticmethod
    def _validate_component(component: Any, namespace: str) -> Any:
        if component is None:
            raise RegistryError(
                f"{namespace}: component cannot be None."
            )
        return component

    @staticmethod
    def _register(
        registry: dict[str, Any],
        identifier: str,
        component: Any,
        namespace: str,
        *,
        replace: bool = False,
    ) -> None:
        if identifier in registry and not replace:
            raise RegistryError(
                f"{namespace}: component {identifier!r} is already registered. "
                "Use replace=True to replace it explicitly."
            )

        registry[identifier] = component

    @staticmethod
    def _get(
        registry: dict[str, Any],
        identifier: str,
        namespace: str,
    ) -> Any:
        identifier = ObjectRegistry._validate_identifier(
            identifier,
            namespace,
        )

        try:
            return registry[identifier]
        except KeyError as exc:
            raise RegistryError(
                f"{namespace}: component {identifier!r} is not registered."
            ) from exc

    @staticmethod
    def _has(
        registry: dict[str, Any],
        identifier: str,
        namespace: str,
    ) -> bool:
        identifier = ObjectRegistry._validate_identifier(
            identifier,
            namespace,
        )
        return identifier in registry

    @staticmethod
    def _list(registry: dict[str, Any]) -> tuple[str, ...]:
        return tuple(sorted(registry))

    # ------------------------------------------------------------------
    # Loaders
    # ------------------------------------------------------------------

    def register_loader(
        self,
        identifier: str,
        loader: Any,
        *,
        replace: bool = False,
    ) -> None:
        identifier = self._validate_identifier(identifier, "loader")
        loader = self._validate_component(loader, "loader")

        self._register(
            self._loaders,
            identifier,
            loader,
            "loader",
            replace=replace,
        )

    def get_loader(self, identifier: str) -> Any:
        return self._get(self._loaders, identifier, "loader")

    def get_loader_for_object(self, object_config: Any) -> Any:
        """Resolve the loader declared by a normalized Gold object.

        Supports an object exposing a ``loader_type`` attribute or a mapping
        containing the ``loader_type`` key.

        No default loader is inferred.
        """
        if isinstance(object_config, Mapping):
            loader_type = object_config.get("loader_type")
        else:
            loader_type = getattr(object_config, "loader_type", None)

        if loader_type is None or (
            isinstance(loader_type, str) and not loader_type.strip()
        ):
            object_name = self._get_object_name(object_config)
            raise RegistryError(
                f"object {object_name!r}: no loader_type is declared."
            )

        if not isinstance(loader_type, str):
            object_name = self._get_object_name(object_config)
            raise RegistryError(
                f"object {object_name!r}: loader_type must be a string."
            )

        return self.get_loader(loader_type)

    def has_loader(self, identifier: str) -> bool:
        return self._has(self._loaders, identifier, "loader")

    def list_loaders(self) -> tuple[str, ...]:
        return self._list(self._loaders)

    # ------------------------------------------------------------------
    # Transformations
    # ------------------------------------------------------------------

    def register_transformation(
        self,
        identifier: str,
        transformation: Any,
        *,
        replace: bool = False,
    ) -> None:
        identifier = self._validate_identifier(
            identifier,
            "transformation",
        )
        transformation = self._validate_component(
            transformation,
            "transformation",
        )

        self._register(
            self._transformations,
            identifier,
            transformation,
            "transformation",
            replace=replace,
        )

    def get_transformation(self, identifier: str) -> Any:
        return self._get(
            self._transformations,
            identifier,
            "transformation",
        )

    def has_transformation(self, identifier: str) -> bool:
        return self._has(
            self._transformations,
            identifier,
            "transformation",
        )

    def list_transformations(self) -> tuple[str, ...]:
        return self._list(self._transformations)

    # ------------------------------------------------------------------
    # Extensions
    # ------------------------------------------------------------------

    def register_extension(
        self,
        identifier: str,
        extension: Any,
        *,
        replace: bool = False,
    ) -> None:
        identifier = self._validate_identifier(
            identifier,
            "extension",
        )
        extension = self._validate_component(
            extension,
            "extension",
        )

        self._register(
            self._extensions,
            identifier,
            extension,
            "extension",
            replace=replace,
        )

    def get_extension(self, identifier: str) -> Any:
        return self._get(
            self._extensions,
            identifier,
            "extension",
        )

    def has_extension(self, identifier: str) -> bool:
        return self._has(
            self._extensions,
            identifier,
            "extension",
        )

    def list_extensions(self) -> tuple[str, ...]:
        return self._list(self._extensions)

    # ------------------------------------------------------------------
    # Object configuration helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _get_object_name(object_config: Any) -> str:
        if isinstance(object_config, Mapping):
            name = object_config.get("name")
        else:
            name = getattr(object_config, "name", None)

        if isinstance(name, str) and name.strip():
            return name.strip()

        return "<unknown>"
