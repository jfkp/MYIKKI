
"""Contracts for Silver source discovery."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping
from uuid import UUID


@dataclass(frozen=True, slots=True)
class SourceDiscoveryPolicy:
    """Domain-independent rules used to discover eligible executions."""

    source_name: str
    expected_scope_type: str
    required_layers: tuple[str, ...]
    allowed_scope_codes: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.source_name.strip():
            raise ValueError("source_name cannot be empty.")

        if not self.expected_scope_type.strip():
            raise ValueError("expected_scope_type cannot be empty.")

        if not self.required_layers:
            raise ValueError("At least one required source layer is expected.")

        if any(not layer.strip() for layer in self.required_layers):
            raise ValueError("required_layers contains an empty value.")

        if len(self.required_layers) != len(set(self.required_layers)):
            raise ValueError("required_layers contains duplicates.")

        if any(not code.strip() for code in self.allowed_scope_codes):
            raise ValueError("allowed_scope_codes contains an empty value.")


@dataclass(frozen=True, slots=True)
class SourceDiscoveryContext:
    """Common provenance context shared by selected executions."""

    source_name: str
    country_code: str
    scope_type: str
    scope_code: str
    scope_key: str
    vintage: Any

    anchor_acquisition_id: UUID | str | None = None

    def __post_init__(self) -> None:
        for name in (
            "source_name",
            "country_code",
            "scope_type",
            "scope_code",
            "scope_key",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} cannot be empty.")

        if self.vintage is None:
            raise ValueError("vintage is required.")


@dataclass(frozen=True, slots=True)
class SourceDiscoveryResult:
    """Validated Silver executions selected for a Gold build."""

    anchor_execution: Mapping[str, Any]
    context: SourceDiscoveryContext
    executions: Mapping[str, Mapping[str, Any]]

    def __post_init__(self) -> None:
        if not self.anchor_execution:
            raise ValueError("anchor_execution cannot be empty.")

        if not self.executions:
            raise ValueError("No Silver execution was selected.")

        for layer, execution in self.executions.items():
            if not isinstance(layer, str) or not layer.strip():
                raise ValueError("An execution has an invalid source layer.")

            if not execution:
                raise ValueError(
                    f"Execution for source layer {layer!r} cannot be empty."
                )

            if execution.get("layer_name") != layer:
                raise ValueError(
                    f"Execution layer mismatch for {layer!r}."
                )

        if len(self.executions) != len(set(self.executions)):
            raise ValueError("Duplicate source layers in discovery result.")

    @property
    def execution_ids(self) -> Mapping[str, Any]:
        """Return selected execution identifiers by source layer."""
        return {
            layer: execution["execution_id"]
            for layer, execution in self.executions.items()
        }
