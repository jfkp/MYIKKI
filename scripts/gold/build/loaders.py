
"""Generic Gold object loaders."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, ContextManager

from scripts.gold.build.models import (
    GoldObjectLoadRequest,
    GoldObjectLoadResult,
)
from scripts.gold.build.validator import (
    GoldObjectValidationError,
    GoldObjectValidator,
)
from scripts.gold.execution.dml_executor import DMLExecutor
from scripts.gold.objects.object_registry import ObjectRegistry
from scripts.gold.sql.generator import build_insert_select


class GoldLoaderError(RuntimeError):
    """Raised when a Gold object loader cannot complete its operation."""


class InsertSelectLoader:
    """Generic loader based on INSERT ... SELECT."""

    def __init__(
        self,
        cursor_provider: Callable[[], ContextManager[Any]],
        registry: ObjectRegistry | None = None,
        validator: GoldObjectValidator | None = None,
    ) -> None:
        if not callable(cursor_provider):
            raise TypeError("cursor_provider must be callable.")

        self._cursor_provider = cursor_provider
        self._registry = registry
        self._validator = validator

        self._executor = DMLExecutor(
            cursor_provider=self._cursor_provider,
        )

    def load(
        self,
        request: GoldObjectLoadRequest,
    ) -> GoldObjectLoadResult:
        """Load and optionally validate one Gold object."""

        if not isinstance(request, GoldObjectLoadRequest):
            raise TypeError(
                "request must be a GoldObjectLoadRequest."
            )

        plan = build_insert_select(
            object_config=request.object_config,
            source=request.source,
            snapshot_id=request.snapshot_id,
            execution_id=request.execution_id,
            registry=self._registry,
        )

        try:
            execution = self._executor.execute(
                plan,
                cursor=request.cursor,
            )
        except Exception as exc:
            raise GoldLoaderError(
                f"Failed to load Gold object "
                f"{request.object_config.name!r}."
            ) from exc

        affected_rows = execution.affected_rows

        if affected_rows is None:
            raise GoldLoaderError(
                f"Cannot determine the number of rows loaded "
                f"for Gold object {request.object_config.name!r}."
            )

        if (
            isinstance(affected_rows, bool)
            or not isinstance(affected_rows, int)
            or affected_rows < 0
        ):
            raise GoldLoaderError(
                f"Invalid affected_rows returned for Gold object "
                f"{request.object_config.name!r}: {affected_rows!r}."
            )

        records_written = affected_rows
        records_rejected = 0
        records_repaired = 0
        details = {
            "operation": plan.operation,
            "columns": plan.columns,
        }

        if self._validator is not None:
            try:
                validation = self._validator.validate(
                    cursor=request.cursor,
                    request=request,
                    records_written=affected_rows,
                )
            except GoldObjectValidationError:
                raise
            except Exception as exc:
                raise GoldLoaderError(
                    f"Unexpected post-load validation error for "
                    f"Gold object {request.object_config.name!r}."
                ) from exc

            if validation.records_written != affected_rows:
                raise GoldLoaderError(
                    f"Validator returned an inconsistent row count "
                    f"for {request.object_config.name!r}: "
                    f"{validation.records_written} validated, "
                    f"{affected_rows} inserted."
                )

            records_written = validation.records_written
            records_rejected = validation.records_rejected
            records_repaired = validation.records_repaired
            details["validation"] = dict(validation.checks)

        return GoldObjectLoadResult(
            object_name=plan.object_name,
            target_schema=plan.target_schema,
            target_table=plan.target_table,
            records_written=records_written,
            records_rejected=records_rejected,
            records_repaired=records_repaired,
            execution_seconds=execution.execution_seconds,
            details=details,
        )
