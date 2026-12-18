
"""Execution contracts for the generic Gold build framework."""

from __future__ import annotations

import uuid

from dataclasses import dataclass, field
from typing import Any, Mapping, Protocol, runtime_checkable

from scripts.gold.models import GoldConfig, GoldObjectConfig
from scripts.gold.quality.models import QualityReport


@dataclass(frozen=True, slots=True)
class GoldBuildRequest:
    """Domain-independent request to build a Gold snapshot."""

    config: GoldConfig
    anchor_execution_id: uuid.UUID
    dry_run: bool = False


@dataclass(frozen=True, slots=True)
class GoldBuildResult:
    """Result returned by the generic Gold build engine."""

    status: str
    snapshot_id: uuid.UUID | None = None

    source_executions: Mapping[str, Mapping[str, Any]] = field(
        default_factory=dict
    )
    objects: Mapping[str, Mapping[str, Any]] = field(
        default_factory=dict
    )

    quality_report: QualityReport | None = None

    definition_hash: str | None = None
    source_fingerprint: str | None = None

    dry_run: bool = False


@dataclass(frozen=True, slots=True)
class GoldObjectLoadRequest:
    """Input contract for loading one Gold object."""

    object_config: GoldObjectConfig
    source: Any
    snapshot_id: uuid.UUID
    cursor: Any = field(repr=False, compare=False)
    execution_id: uuid.UUID | None = None
    source_execution: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.object_config, GoldObjectConfig):
            raise TypeError(
                "object_config must be a GoldObjectConfig."
            )

        if self.snapshot_id is None:
            raise ValueError("snapshot_id is required.")

        if not isinstance(self.snapshot_id, uuid.UUID):
            raise TypeError("snapshot_id must be a UUID.")

        if not self.object_config.name.strip():
            raise ValueError("Gold object name cannot be empty.")

        if self.source is None:
            raise ValueError("Resolved source is required.")

        if self.cursor is None:
            raise ValueError("Transaction cursor is required.")

        if not isinstance(self.source_execution, Mapping):
            raise TypeError("source_execution must be a mapping.")

        if self.execution_id is not None and not isinstance(
            self.execution_id, uuid.UUID
        ):
            raise TypeError("execution_id must be a UUID or None.")


@dataclass(frozen=True, slots=True)
class GoldObjectLoadResult:
    """Normalized result returned after loading one Gold object."""

    object_name: str
    target_schema: str
    target_table: str

    records_written: int
    records_rejected: int = 0
    records_repaired: int = 0

    execution_seconds: float = 0.0

    details: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.object_name.strip():
            raise ValueError("object_name cannot be empty.")

        if not self.target_schema.strip():
            raise ValueError("target_schema cannot be empty.")

        if not self.target_table.strip():
            raise ValueError("target_table cannot be empty.")

        metrics = {
            "records_written": self.records_written,
            "records_rejected": self.records_rejected,
            "records_repaired": self.records_repaired,
        }

        for name, value in metrics.items():
            if isinstance(value, bool) or not isinstance(value, int):
                raise TypeError(f"{name} must be an integer.")

            if value < 0:
                raise ValueError(f"{name} cannot be negative.")

        if (
            isinstance(self.execution_seconds, bool)
            or not isinstance(self.execution_seconds, (int, float))
        ):
            raise TypeError("execution_seconds must be numeric.")

        if self.execution_seconds < 0:
            raise ValueError("execution_seconds cannot be negative.")


@runtime_checkable
class GoldObjectLoader(Protocol):
    """Common interface implemented by Gold object loaders."""

    def load(
        self,
        request: GoldObjectLoadRequest,
    ) -> GoldObjectLoadResult:
        """Load one Gold object and return normalized metrics."""
        ...
