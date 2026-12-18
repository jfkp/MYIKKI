
"""Adapter between the generic Gold BUILD engine and common snapshot manager."""

from __future__ import annotations

import uuid
from collections.abc import Mapping
from typing import Any

from scripts.common.snapshot_manager import (
    create_snapshot,
    finalize_snapshot_ready,
    mark_snapshot_failed,
    record_snapshot_object,
)
from scripts.gold.build.models import GoldObjectLoadResult
from scripts.gold.build.planner import GoldBuildPlan


class SnapshotLifecycleAdapter:
    """Delegate snapshot lifecycle operations to the shared manager."""

    def create(self, plan: GoldBuildPlan) -> uuid.UUID:
        settings = self._build_settings(plan)

        return create_snapshot(
            context=self._build_context(plan),
            executions={
                name: dict(execution)
                for name, execution in plan.executions.items()
            },
            settings=settings,
            definition_hash=plan.definition_hash,
            source_fingerprint=plan.source_fingerprint,
            definition_config=dict(plan.definition_config),
        )

    def record_object(
        self,
        cursor: Any,
        snapshot_id: uuid.UUID,
        result: GoldObjectLoadResult,
        plan: GoldBuildPlan,
    ) -> None:
        if not isinstance(result, GoldObjectLoadResult):
            raise TypeError("result must be a GoldObjectLoadResult.")

        if not isinstance(snapshot_id, uuid.UUID):
            raise TypeError("snapshot_id must be a UUID.")

        settings = self._build_settings(plan)

        expected_tables = {
            config.target["table"]
            for config in plan.config.enabled_objects.values()
        }

        if result.target_table not in expected_tables:
            raise ValueError(
                f"Unexpected Gold target table: {result.target_table!r}."
            )

        record_snapshot_object(
            cursor,
            snapshot_id=snapshot_id,
            object_name=result.target_table,
            metrics={
                "records_written": result.records_written,
                "records_rejected": result.records_rejected,
                "records_repaired": result.records_repaired,
            },
            settings=settings,
        )

    def finalize_ready(
        self,
        cursor: Any,
        snapshot_id: uuid.UUID,
        plan: GoldBuildPlan,
    ) -> None:
        if not isinstance(snapshot_id, uuid.UUID):
            raise TypeError("snapshot_id must be a UUID.")

        finalize_snapshot_ready(
            cursor,
            snapshot_id,
            self._build_settings(plan),
        )

    def mark_failed(
        self,
        snapshot_id: uuid.UUID,
        error_message: str,
        plan: GoldBuildPlan,
    ) -> None:
        if not isinstance(snapshot_id, uuid.UUID):
            raise TypeError("snapshot_id must be a UUID.")

        if not isinstance(error_message, str):
            raise TypeError("error_message must be a string.")

        mark_snapshot_failed(
            snapshot_id,
            error_message,
            self._build_settings(plan),
        )

    @staticmethod
    def _build_context(plan: GoldBuildPlan) -> dict[str, Any]:
        context = plan.context

        return {
            "source_name": context.source_name,
            "country_code": context.country_code,
            "scope_type": context.scope_type,
            "scope_code": context.scope_code,
            "scope_key": context.scope_key,
            "vintage": context.vintage,
            "anchor_acquisition_id": context.anchor_acquisition_id,
        }

    @staticmethod
    def _qualified_table(
        value: Any,
        default_schema: str,
        setting_name: str,
    ) -> tuple[str, str]:
        if not isinstance(default_schema, str) or not default_schema.strip():
            raise ValueError("A valid default metadata schema is required.")

        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                f"Missing or invalid publication snapshot setting "
                f"{setting_name!r}."
            )

        parts = value.split(".")

        if len(parts) == 1 and parts[0].strip():
            return default_schema.strip(), parts[0].strip()

        if len(parts) == 2 and all(part.strip() for part in parts):
            return parts[0].strip(), parts[1].strip()

        raise ValueError(
            f"Invalid qualified table name for {setting_name}: {value!r}."
        )

    @classmethod
    def _build_settings(
        cls,
        plan: GoldBuildPlan,
    ) -> dict[str, Any]:
        config = plan.config
        snapshot = config.publication.snapshot

        if not isinstance(snapshot, Mapping):
            raise ValueError(
                "Gold publication.snapshot must be a mapping."
            )

        if snapshot.get("enabled") is not True:
            raise ValueError(
                "Gold snapshot lifecycle is disabled: "
                "publication.snapshot.enabled must be true."
            )

        require_all = snapshot.get("require_all_enabled_objects", True)

        if not isinstance(require_all, bool):
            raise ValueError(
                "publication.snapshot.require_all_enabled_objects "
                "must be a boolean."
            )

        metadata_schema = config.storage.schemas.get("metadata")

        if not isinstance(metadata_schema, str) or not metadata_schema.strip():
            raise ValueError(
                "Gold storage schema 'metadata' is required."
            )

        gold_tables: dict[str, dict[str, Any]] = {}

        for object_name, object_config in config.enabled_objects.items():
            target = object_config.target

            if not isinstance(target, Mapping):
                raise ValueError(
                    f"Invalid target configuration for Gold object "
                    f"{object_name!r}."
                )

            target_table = target.get("table")

            if (
                not isinstance(target_table, str)
                or not target_table.strip()
            ):
                raise ValueError(
                    f"Missing target table for Gold object "
                    f"{object_name!r}."
                )

            if target_table in (
                entry["table"] for entry in gold_tables.values()
            ):
                raise ValueError(
                    f"Duplicate Gold target table: {target_table!r}."
                )

            gold_tables[object_name] = {
                "table": target_table.strip(),
                "enabled": True,
            }

        definition_version = (
            snapshot.get("definition_version")
            or config.contract.definition_version
        )

        settings = {
            "domain_name": config.domain.name,
            "publication_name": config.domain.publication_name,
            "scope_type": config.domain.scope.get("scope_type"),
            "snapshot_table": cls._qualified_table(
                snapshot.get("metadata_table"),
                metadata_schema,
                "metadata_table",
            ),
            "source_table": cls._qualified_table(
                snapshot.get("source_table"),
                metadata_schema,
                "source_table",
            ),
            "object_table": cls._qualified_table(
                snapshot.get("object_table"),
                metadata_schema,
                "object_table",
            ),
            "control_table": cls._qualified_table(
                snapshot.get("control_table"),
                metadata_schema,
                "control_table",
            ),
            "initial_status": snapshot.get("initial_status"),
            "ready_status": snapshot.get("ready_status"),
            "failed_status": snapshot.get("failed_status"),
            "definition_version": definition_version,
            "gold_tables": gold_tables,
            "require_all_enabled_objects": require_all,
        }

        required_strings = (
            "domain_name",
            "publication_name",
            "scope_type",
            "initial_status",
            "ready_status",
            "failed_status",
            "definition_version",
        )

        for key in required_strings:
            value = settings[key]

            if not isinstance(value, str) or not value.strip():
                raise ValueError(
                    f"Missing or invalid Gold snapshot setting: {key}."
                )

        if not gold_tables:
            raise ValueError(
                "At least one enabled Gold object is required."
            )

        return settings
