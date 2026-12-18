
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping


class QualitySeverity(str, Enum):
    """Severity configured for a quality rule."""

    ERROR = "ERROR"
    WARNING = "WARNING"


class QualityStatus(str, Enum):
    """Execution status of a quality check or report."""

    PASS = "PASS"
    WARNING = "WARNING"
    ERROR = "ERROR"


@dataclass(frozen=True, slots=True)
class QualityRule:
    """
    Normalized quality rule.

    The resolver converts global and object-level YAML definitions
    into this common representation.
    """

    name: str
    object_name: str
    check_type: str
    severity: QualitySeverity
    enabled: bool = True

    columns: tuple[str, ...] = ()
    column: str | None = None

    parameters: Mapping[str, Any] = field(default_factory=dict)
    description: str | None = None


@dataclass(frozen=True, slots=True)
class QualityCheckResult:
    """Result returned by a quality check handler."""

    rule_name: str
    object_name: str
    check_type: str

    severity: QualitySeverity
    status: QualityStatus

    affected_rows: int
    details: Mapping[str, Any] = field(default_factory=dict)

    execution_seconds: float = 0.0


@dataclass(frozen=True, slots=True)
class QualityReport:
    """
    Aggregated quality report.

    Only executed checks are included in results.
    Disabled rules are not represented as PASS results.
    """

    results: tuple[QualityCheckResult, ...] = ()

    @property
    def checks_executed(self) -> int:
        return len(self.results)

    @property
    def passed_checks(self) -> int:
        return sum(
            result.status == QualityStatus.PASS
            for result in self.results
        )

    @property
    def warning_checks(self) -> int:
        return sum(
            result.status == QualityStatus.WARNING
            for result in self.results
        )

    @property
    def error_checks(self) -> int:
        return sum(
            result.status == QualityStatus.ERROR
            for result in self.results
        )

    @property
    def status(self) -> QualityStatus:
        if self.error_checks:
            return QualityStatus.ERROR

        if self.warning_checks:
            return QualityStatus.WARNING

        return QualityStatus.PASS

    @property
    def is_blocking(self) -> bool:
        return self.error_checks > 0

    @property
    def execution_seconds(self) -> float:
        return sum(
            result.execution_seconds
            for result in self.results
        )
