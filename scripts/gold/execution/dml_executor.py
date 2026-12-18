
"""Generic DML execution engine for Gold.

The executor is independent from a specific database connection provider.
Transaction management is delegated to the injected cursor context manager
unless an external cursor is supplied by the caller.
"""

from __future__ import annotations

from dataclasses import dataclass
from time import perf_counter
from typing import Any, Callable, ContextManager, Protocol

from scripts.gold.sql.generator import DMLPlan


class CursorProtocol(Protocol):
    """Minimal cursor interface required by the DML executor."""

    rowcount: int

    def execute(
        self,
        query: Any,
        params: tuple[Any, ...] | None = None,
    ) -> Any:
        ...


CursorProvider = Callable[[], ContextManager[CursorProtocol]]


class DMLExecutionError(RuntimeError):
    """Raised when a DML plan cannot be executed."""

    def __init__(
        self,
        message: str,
        *,
        object_name: str,
        operation: str,
    ) -> None:
        super().__init__(message)
        self.object_name = object_name
        self.operation = operation


@dataclass(frozen=True, slots=True)
class DMLExecutionResult:
    """Result of a successfully executed DML plan."""

    object_name: str
    operation: str
    affected_rows: int | None
    execution_seconds: float


class DMLExecutor:
    """Execute DML plans using an injected transactional cursor provider.

    When an external cursor is supplied, the executor reuses it and
    does not manage its lifecycle or transaction.
    """

    def __init__(
        self,
        cursor_provider: CursorProvider,
    ) -> None:
        if not callable(cursor_provider):
            raise TypeError(
                "cursor_provider must be callable."
            )

        self._cursor_provider = cursor_provider

    def execute(
        self,
        plan: DMLPlan,
        *,
        cursor: CursorProtocol | None = None,
    ) -> DMLExecutionResult:
        """Execute a DML plan.

        If cursor is supplied, it is used directly.
        Otherwise, a cursor is obtained from the configured provider.
        """

        if not isinstance(plan, DMLPlan):
            raise TypeError(
                "plan must be an instance of DMLPlan."
            )

        if not plan.object_name.strip():
            raise ValueError("DMLPlan.object_name cannot be empty.")

        if not plan.operation.strip():
            raise ValueError("DMLPlan.operation cannot be empty.")

        if plan.statement is None:
            raise ValueError("DMLPlan.statement cannot be None.")

        started_at = perf_counter()

        try:
            if cursor is not None:
                cursor.execute(
                    plan.statement,
                    plan.parameters,
                )
                rowcount = cursor.rowcount
            else:
                with self._cursor_provider() as managed_cursor:
                    managed_cursor.execute(
                        plan.statement,
                        plan.parameters,
                    )
                    rowcount = managed_cursor.rowcount

        except Exception as exc:
            raise DMLExecutionError(
                (
                    f"Failed to execute {plan.operation} "
                    f"for Gold object '{plan.object_name}': {exc}"
                ),
                object_name=plan.object_name,
                operation=plan.operation,
            ) from exc

        execution_seconds = perf_counter() - started_at

        affected_rows = (
            rowcount
            if isinstance(rowcount, int) and rowcount >= 0
            else None
        )

        return DMLExecutionResult(
            object_name=plan.object_name,
            operation=plan.operation,
            affected_rows=affected_rows,
            execution_seconds=execution_seconds,
        )
