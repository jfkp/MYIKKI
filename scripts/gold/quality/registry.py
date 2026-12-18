
from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from typing import Any

from .models import QualityRule


class QualityRegistryError(ValueError):
    """Raised when a quality handler cannot be registered or resolved."""


QualityCheckHandler = Callable[..., Any]


class QualityRegistry:
    """
    Registry associating quality check types with their handlers.

    The registry is domain-independent and does not execute SQL.

    Handlers can be either:
    - callable functions;
    - objects exposing a callable execute() method.

    Registration of an existing type is rejected by default.
    Explicit replacement is available for specialized extensions.
    """

    def __init__(
        self,
        handlers: Mapping[str, QualityCheckHandler] | None = None,
    ) -> None:
        self._handlers: dict[str, QualityCheckHandler] = {}

        if handlers is not None:
            self.register_many(handlers.items())

    @staticmethod
    def _normalize_check_type(check_type: str) -> str:
        if not isinstance(check_type, str) or not check_type.strip():
            raise QualityRegistryError(
                "Le type de contrôle doit être une chaîne non vide."
            )

        return check_type.strip()

    @staticmethod
    def _validate_handler(
        handler: Any,
        check_type: str,
    ) -> None:
        if callable(handler):
            return

        execute = getattr(handler, "execute", None)

        if callable(execute):
            return

        raise QualityRegistryError(
            f"Le handler du contrôle {check_type!r} "
            "doit être callable ou exposer une méthode "
            "execute() callable."
        )

    def register(
        self,
        check_type: str,
        handler: QualityCheckHandler,
        *,
        replace: bool = False,
    ) -> None:
        """Register a handler for a quality check type."""

        normalized_type = self._normalize_check_type(check_type)

        self._validate_handler(handler, normalized_type)

        if normalized_type in self._handlers and not replace:
            raise QualityRegistryError(
                f"Un handler est déjà enregistré pour le contrôle "
                f"{normalized_type!r}. Utiliser replace=True "
                "pour autoriser son remplacement."
            )

        self._handlers[normalized_type] = handler

    def register_many(
        self,
        handlers: Iterable[tuple[str, QualityCheckHandler]],
        *,
        replace: bool = False,
    ) -> None:
        """
        Register several handlers.

        Validation is performed before modifying the registry.
        If one registration is invalid, no handler is registered.
        """

        normalized: list[tuple[str, QualityCheckHandler]] = []
        seen: set[str] = set()

        for check_type, handler in handlers:
            normalized_type = self._normalize_check_type(check_type)

            self._validate_handler(handler, normalized_type)

            if normalized_type in seen:
                raise QualityRegistryError(
                    f"Le type de contrôle {normalized_type!r} "
                    "est présent plusieurs fois dans le lot."
                )

            seen.add(normalized_type)
            normalized.append((normalized_type, handler))

        if not replace:
            duplicates = [
                check_type
                for check_type, _ in normalized
                if check_type in self._handlers
            ]

            if duplicates:
                names = ", ".join(sorted(duplicates))
                raise QualityRegistryError(
                    "Des handlers sont déjà enregistrés pour : "
                    f"{names}."
                )

        # Apply changes only after the entire batch is validated.
        for check_type, handler in normalized:
            self._handlers[check_type] = handler

    def get(
        self,
        check_type: str | QualityRule,
    ) -> QualityCheckHandler:
        """Return the handler associated with a check type or rule."""

        if isinstance(check_type, QualityRule):
            normalized_type = check_type.check_type
        else:
            normalized_type = self._normalize_check_type(check_type)

        try:
            return self._handlers[normalized_type]
        except KeyError as exc:
            raise QualityRegistryError(
                f"Aucun handler enregistré pour le contrôle "
                f"{normalized_type!r}."
            ) from exc

    def get_handler(
        self,
        check_type: str | QualityRule,
    ) -> QualityCheckHandler:
        """Backward-compatible explicit handler accessor."""

        return self.get(check_type)

    def supports(self, check_type: str) -> bool:
        """Return whether a check type has a registered handler."""

        normalized_type = self._normalize_check_type(check_type)
        return normalized_type in self._handlers

    @property
    def registered_types(self) -> tuple[str, ...]:
        """Return registered check types in registration order."""

        return tuple(self._handlers)

    def __contains__(self, check_type: object) -> bool:
        if not isinstance(check_type, str):
            return False

        return check_type.strip() in self._handlers

    def __len__(self) -> int:
        return len(self._handlers)
