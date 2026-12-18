
"""Gold Quality Engine - BUILD mode."""

from __future__ import annotations

import uuid
from contextlib import nullcontext
from time import perf_counter
from typing import Any, Callable, ContextManager, Protocol

from psycopg import sql
from psycopg.types.json import Jsonb

from scripts.gold.quality.handlers import (
    foreign_key,
    geometry_not_empty,
    geometry_srid,
    geometry_valid,
    not_null,
    row_count,
    unique,
)
from scripts.gold.quality.models import (
    QualityCheckResult,
    QualityReport,
    QualityStatus,
)
from scripts.gold.quality.registry import QualityRegistry
from scripts.gold.quality.resolver import resolve_rules_for_object


class QualityCursorProtocol(Protocol):
    def execute(
        self,
        query: Any,
        params: tuple[Any, ...] | None = None,
    ) -> Any:
        ...

    def fetchone(self) -> Any:
        ...


QualityCursorProvider = Callable[
    [],
    ContextManager[QualityCursorProtocol],
]


class QualityExecutionError(RuntimeError):
    """Raised when a quality check cannot be executed."""

    def __init__(
        self,
        message: str,
        *,
        object_name: str,
        rule_name: str,
    ) -> None:
        super().__init__(message)
        self.object_name = object_name
        self.rule_name = rule_name


def build_default_registry() -> QualityRegistry:
    """Build the registry containing the standard quality handlers."""

    registry = QualityRegistry()

    registry.register("not_null", not_null)
    registry.register("unique", unique)
    registry.register("row_count", row_count)
    registry.register("foreign_key", foreign_key)
    registry.register("geometry_valid", geometry_valid)
    registry.register("geometry_not_empty", geometry_not_empty)
    registry.register("geometry_srid", geometry_srid)

    return registry


class QualityEngineBuild:
    """Execute quality rules on Gold tables during BUILD."""

    MODE = "BUILD"

    def __init__(
        self,
        cursor_provider: QualityCursorProvider,
        registry: QualityRegistry | None = None,
    ) -> None:
        if not callable(cursor_provider):
            raise TypeError("cursor_provider must be callable.")

        self._cursor_provider = cursor_provider
        self._registry = (
            registry if registry is not None else build_default_registry()
        )

    def run(
        self,
        config: Any,
        cursor: QualityCursorProtocol | None = None,
        snapshot_id: uuid.UUID | None = None,
    ) -> QualityReport:
        """
        Execute enabled quality rules and persist their results.

        If cursor is supplied, it is reused without opening another
        connection. Quality checks and result persistence therefore
        participate in the caller's transaction.
        """

        enabled_objects = {
            name: object_config
            for name, object_config in config.objects.items()
            if object_config.enabled
        }

        # Resolve all rules before accessing PostgreSQL.
        resolved_rules = {
            name: resolve_rules_for_object(config, name)
            for name in enabled_objects
        }

        # No enabled rule means no database access is necessary.
        if not any(resolved_rules.values()):
            return QualityReport()

        if not isinstance(snapshot_id, uuid.UUID):
            raise ValueError(
                "snapshot_id must be a UUID when executing "
                "Gold BUILD quality checks."
            )

        results: list[QualityCheckResult] = []

        cursor_context = (
            nullcontext(cursor)
            if cursor is not None
            else self._cursor_provider()
        )

        try:
            with cursor_context as active_cursor:
                for object_name, rules in resolved_rules.items():
                    object_config = enabled_objects[object_name]

                    for rule in rules:
                        check_started = perf_counter()

                        try:
                            handler = self._registry.get(rule.check_type)

                            affected_rows, details = handler(
                                active_cursor,
                                snapshot_id,
                                object_config,
                                rule,
                                enabled_objects,
                            )

                            if (
                                isinstance(affected_rows, bool)
                                or not isinstance(affected_rows, int)
                                or affected_rows < 0
                            ):
                                raise ValueError(
                                    "A quality handler must return a "
                                    "non-negative integer affected_rows."
                                )

                            status = (
                                QualityStatus.PASS
                                if affected_rows == 0
                                else QualityStatus(rule.severity.value)
                            )

                        except Exception as exc:
                            raise QualityExecutionError(
                                (
                                    f"Quality check {rule.name!r} failed "
                                    f"for object {object_name!r}: {exc}"
                                ),
                                object_name=object_name,
                                rule_name=rule.name,
                            ) from exc

                        results.append(
                            QualityCheckResult(
                                rule_name=rule.name,
                                object_name=object_name,
                                check_type=rule.check_type,
                                severity=rule.severity,
                                status=status,
                                affected_rows=affected_rows,
                                execution_seconds=(
                                    perf_counter() - check_started
                                ),
                                details=details,
                            )
                        )

                # Persist all executed checks in the BUILD transaction.
                if results:
                    self._persist_results(
                        active_cursor,
                        snapshot_id,
                        results,
                    )

        except QualityExecutionError:
            raise

        except Exception as exc:
            raise RuntimeError(
                f"Unable to execute Gold BUILD quality checks: {exc}"
            ) from exc

        return QualityReport(results=tuple(results))

    @staticmethod
    def _persist_results(
        cursor: QualityCursorProtocol,
        snapshot_id: uuid.UUID,
        results: list[QualityCheckResult],
    ) -> None:
        """Persist quality results using the current transaction cursor."""

        statement = sql.SQL(
            """
            INSERT INTO {} (
                snapshot_id,
                object_name,
                rule_name,
                check_type,
                severity,
                status,
                affected_rows,
                details,
                execution_seconds
            )
            VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s
            )
            """
        ).format(
            sql.Identifier("meta", "gold_snapshot_quality_check")
        )

        for result in results:
            cursor.execute(
                statement,
                (
                    snapshot_id,
                    result.object_name,
                    result.rule_name,
                    result.check_type,
                    result.severity.value,
                    result.status.value,
                    result.affected_rows,
                    Jsonb(dict(result.details)),
                    result.execution_seconds,
                ),
            )
