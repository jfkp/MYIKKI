
"""Generic Gold BUILD engine.

The engine orchestrates planning, object loading, quality checks and
snapshot lifecycle. Domain-specific behavior is provided by injected
collaborators.
"""

from __future__ import annotations

import uuid

from contextlib import AbstractContextManager
from typing import Any, Protocol

from scripts.gold.build.models import (
    GoldBuildRequest,
    GoldBuildResult,
    GoldObjectLoadRequest,
    GoldObjectLoadResult,
    GoldObjectLoader,
)
from scripts.gold.build.planner import GoldBuildPlan
from scripts.gold.models import GoldConfig, GoldObjectConfig
from scripts.gold.quality.models import QualityReport


class GoldBuildExecutionError(RuntimeError):
    """Raised when a Gold BUILD cannot be completed."""


class GoldBuildPlannerProtocol(Protocol):
    def create_plan(
        self,
        config: GoldConfig,
        anchor_execution_id: uuid.UUID,
    ) -> GoldBuildPlan:
        ...


class GoldObjectLoaderResolver(Protocol):
    """Resolve the loader strategy for a Gold object."""

    def resolve(
        self,
        object_config: GoldObjectConfig,
    ) -> GoldObjectLoader:
        ...


class TransactionProvider(Protocol):
    """Provide one transaction and its cursor."""

    def __call__(self) -> AbstractContextManager[Any]:
        ...


class SnapshotLifecycle(Protocol):
    """Abstract the common snapshot lifecycle."""

    def create(self, plan: GoldBuildPlan) -> uuid.UUID:
        ...

    def record_object(
        self,
        cursor: Any,
        snapshot_id: uuid.UUID,
        result: GoldObjectLoadResult,
        plan: GoldBuildPlan,
    ) -> None:
        ...

    def finalize_ready(
        self,
        cursor: Any,
        snapshot_id: uuid.UUID,
        plan: GoldBuildPlan,
    ) -> None:
        ...

    def mark_failed(
        self,
        snapshot_id: uuid.UUID,
        error_message: str,
        plan: GoldBuildPlan,
    ) -> None:
        ...


class QualityRunner(Protocol):
    """Execute BUILD quality checks using the caller's cursor."""

    def run(
        self,
        config: GoldConfig,
        cursor: Any,
        snapshot_id: uuid.UUID,
    ) -> QualityReport:
        ...


class BuildLock(Protocol):
    """Acquire the lock protecting one publication build."""

    def __call__(
        self,
        plan: GoldBuildPlan,
    ) -> AbstractContextManager[Any]:
        ...


class GoldBuildEngine:
    """Orchestrate a domain-independent Gold snapshot build."""

    DRAFT_GENERATION = "configuration_only_draft"

    def __init__(
        self,
        *,
        planner: GoldBuildPlannerProtocol,
        loader_resolver: GoldObjectLoaderResolver,
        transaction_provider: TransactionProvider,
        snapshot_lifecycle: SnapshotLifecycle,
        quality_runner: QualityRunner,
        build_lock: BuildLock,
    ) -> None:
        collaborators = {
            "planner": planner,
            "loader_resolver": loader_resolver,
            "transaction_provider": transaction_provider,
            "snapshot_lifecycle": snapshot_lifecycle,
            "quality_runner": quality_runner,
            "build_lock": build_lock,
        }

        for name, collaborator in collaborators.items():
            if collaborator is None:
                raise ValueError(f"{name} is required.")

        if not callable(getattr(planner, "create_plan", None)):
            raise TypeError("planner must expose create_plan().")

        if not callable(getattr(loader_resolver, "resolve", None)):
            raise TypeError("loader_resolver must expose resolve().")

        if not callable(transaction_provider):
            raise TypeError("transaction_provider must be callable.")

        for method_name in (
            "create",
            "record_object",
            "finalize_ready",
            "mark_failed",
        ):
            if not callable(
                getattr(snapshot_lifecycle, method_name, None)
            ):
                raise TypeError(
                    f"snapshot_lifecycle must expose {method_name}()."
                )

        if not callable(getattr(quality_runner, "run", None)):
            raise TypeError("quality_runner must expose run().")

        if not callable(build_lock):
            raise TypeError("build_lock must be callable.")

        self._planner = planner
        self._loader_resolver = loader_resolver
        self._transaction_provider = transaction_provider
        self._snapshot_lifecycle = snapshot_lifecycle
        self._quality_runner = quality_runner
        self._build_lock = build_lock

    def run(self, request: GoldBuildRequest) -> GoldBuildResult:
        """Execute a Gold BUILD or return a non-writing dry-run result."""

        self._validate_request(request)

        # A draft contract must not trigger source discovery or planning
        # during a real BUILD. Dry-run remains available for inspection.
        if not request.dry_run:
            self._ensure_executable(request.config)

        plan = self._planner.create_plan(
            request.config,
            request.anchor_execution_id,
        )

        self._validate_plan(plan, request)

        if request.dry_run:
            return self._build_dry_run_result(plan)

        return self._execute_plan(plan)

    @staticmethod
    def _validate_request(request: GoldBuildRequest) -> None:
        if not isinstance(request, GoldBuildRequest):
            raise TypeError("request must be a GoldBuildRequest.")

        if not isinstance(request.config, GoldConfig):
            raise TypeError("request.config must be a GoldConfig.")

        if not isinstance(request.anchor_execution_id, uuid.UUID):
            raise TypeError(
                "anchor_execution_id must be a UUID."
            )

        if not isinstance(request.dry_run, bool):
            raise TypeError("dry_run must be a boolean.")

    @staticmethod
    def _validate_plan(
        plan: GoldBuildPlan,
        request: GoldBuildRequest,
    ) -> None:
        if not isinstance(plan, GoldBuildPlan):
            raise TypeError(
                "planner.create_plan() must return a GoldBuildPlan."
            )

        if plan.config is not request.config:
            raise GoldBuildExecutionError(
                "The generated plan does not reference the requested config."
            )

        if plan.anchor_execution_id != request.anchor_execution_id:
            raise GoldBuildExecutionError(
                "The generated plan has an unexpected anchor execution."
            )

    @staticmethod
    def _ensure_executable(config: GoldConfig) -> None:
        generation = config.contract.loader_generation

        if generation == GoldBuildEngine.DRAFT_GENERATION:
            raise GoldBuildExecutionError(
                "BUILD execution is forbidden for a "
                "configuration_only_draft contract."
            )

    @staticmethod
    def _build_dry_run_result(
        plan: GoldBuildPlan,
    ) -> GoldBuildResult:
        objects = {
            item.object_config.name: {
                "source_layer": item.source.source_layer,
                "target_schema": item.object_config.target.get("schema"),
                "target_table": item.object_config.target.get("table"),
            }
            for item in plan.objects
        }

        return GoldBuildResult(
            status="DRY_RUN",
            source_executions=plan.executions,
            objects=objects,
            definition_hash=plan.definition_hash,
            source_fingerprint=plan.source_fingerprint,
            dry_run=True,
        )

    def _execute_plan(
        self,
        plan: GoldBuildPlan,
    ) -> GoldBuildResult:
        snapshot_id: uuid.UUID | None = None
        loaded_objects: dict[str, dict[str, Any]] = {}
        quality_report: QualityReport | None = None

        # The lock covers snapshot creation, loading and READY transition.
        with self._build_lock(plan):
            # Snapshot creation is intentionally outside the data
            # transaction, as in the existing lifecycle implementation.
            snapshot_id = self._snapshot_lifecycle.create(plan)

            if not isinstance(snapshot_id, uuid.UUID):
                raise TypeError(
                    "snapshot_lifecycle.create() must return a UUID."
                )

            try:
                with self._transaction_provider() as cursor:
                    for object_plan in plan.objects:
                        load_result = self._load_object(
                            object_plan=object_plan,
                            snapshot_id=snapshot_id,
                            cursor=cursor,
                        )

                        self._snapshot_lifecycle.record_object(
                            cursor,
                            snapshot_id,
                            load_result,
                            plan,
                        )

                        loaded_objects[load_result.object_name] = {
                            "target_schema": load_result.target_schema,
                            "target_table": load_result.target_table,
                            "records_written": load_result.records_written,
                            "records_rejected": load_result.records_rejected,
                            "records_repaired": load_result.records_repaired,
                            "execution_seconds": load_result.execution_seconds,
                            "details": load_result.details,
                        }

                    # Loaders, quality checks and snapshot finalization
                    # share the same transaction cursor.
                    quality_report = self._quality_runner.run(
                        plan.config,
                        cursor,
                        snapshot_id,
                    )

                    if not isinstance(quality_report, QualityReport):
                        raise TypeError(
                            "quality_runner.run() must return a QualityReport."
                        )

                    if quality_report.is_blocking:
                        raise GoldBuildExecutionError(
                            "Gold BUILD quality checks are blocking; "
                            "snapshot cannot transition to READY."
                        )

                    self._snapshot_lifecycle.finalize_ready(
                        cursor,
                        snapshot_id,
                        plan,
                    )

            except Exception as exc:
                self._mark_failed(
                    snapshot_id,
                    exc,
                    plan,
                )
                raise

        return GoldBuildResult(
            status="READY",
            snapshot_id=snapshot_id,
            source_executions=plan.executions,
            objects=loaded_objects,
            quality_report=quality_report,
            definition_hash=plan.definition_hash,
            source_fingerprint=plan.source_fingerprint,
            dry_run=False,
        )

    def _load_object(
        self,
        *,
        object_plan: Any,
        snapshot_id: uuid.UUID,
        cursor: Any,
    ) -> GoldObjectLoadResult:
        object_config = object_plan.object_config

        loader = self._loader_resolver.resolve(object_config)

        if not callable(getattr(loader, "load", None)):
            raise TypeError(
                f"Loader for {object_config.name!r} must expose load()."
            )

        source_execution = object_plan.source_execution

        request = GoldObjectLoadRequest(
            object_config=object_config,
            source=object_plan.source,
            snapshot_id=snapshot_id,
            cursor=cursor,
            execution_id=source_execution.get("execution_id"),
            source_execution=source_execution,
        )

        result = loader.load(request)

        if not isinstance(result, GoldObjectLoadResult):
            raise TypeError(
                f"Loader for {object_config.name!r} must return "
                "a GoldObjectLoadResult."
            )

        expected_schema = object_config.target.get("schema")
        expected_table = object_config.target.get("table")

        if result.object_name != object_config.name:
            raise GoldBuildExecutionError(
                f"Loader returned object {result.object_name!r}; "
                f"expected {object_config.name!r}."
            )

        if result.target_schema != expected_schema:
            raise GoldBuildExecutionError(
                f"Unexpected target schema for {object_config.name!r}: "
                f"{result.target_schema!r}; expected {expected_schema!r}."
            )

        if result.target_table != expected_table:
            raise GoldBuildExecutionError(
                f"Unexpected target table for {object_config.name!r}: "
                f"{result.target_table!r}; expected {expected_table!r}."
            )

        return result

    def _mark_failed(
        self,
        snapshot_id: uuid.UUID,
        original_error: Exception,
        plan: GoldBuildPlan,
    ) -> None:
        try:
            self._snapshot_lifecycle.mark_failed(
                snapshot_id,
                str(original_error),
                plan,
            )
        except Exception as lifecycle_error:
            raise GoldBuildExecutionError(
                f"BUILD failed ({original_error}); marking snapshot "
                f"{snapshot_id} as FAILED also failed "
                f"({lifecycle_error})."
            ) from original_error
