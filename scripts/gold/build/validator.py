
"""Post-load validation for generic Gold objects."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Mapping
from uuid import UUID

from psycopg import sql

from scripts.gold.build.models import GoldObjectLoadRequest


class GoldObjectValidationError(RuntimeError):
    """Raised when a loaded Gold object fails validation."""


@dataclass(frozen=True, slots=True)
class GoldObjectValidationResult:
    records_written: int
    records_rejected: int = 0
    records_repaired: int = 0
    checks: Mapping[str, Any] = field(default_factory=dict)


class GoldObjectValidator:
    """Validate a Gold object inside the caller's transaction."""

    _GEOMETRY_TYPE = re.compile(
        r"^geometry\s*\(\s*([a-zA-Z]+)\s*,\s*(\d+)\s*\)$",
        re.IGNORECASE,
    )

    def validate(
        self,
        *,
        cursor: Any,
        request: GoldObjectLoadRequest,
        records_written: int,
    ) -> GoldObjectValidationResult:
        if cursor is None:
            raise ValueError("cursor is required.")

        if not isinstance(request, GoldObjectLoadRequest):
            raise TypeError("request must be a GoldObjectLoadRequest.")

        if (
            isinstance(records_written, bool)
            or not isinstance(records_written, int)
            or records_written < 0
        ):
            raise ValueError("records_written must be a non-negative integer.")

        obj = request.object_config
        target_schema = self._required_string(
            obj.target.get("schema"), "target.schema"
        )
        target_table = self._required_string(
            obj.target.get("table"), "target.table"
        )

        target = sql.Identifier(target_schema, target_table)
        columns = obj.columns

        checks: dict[str, Any] = {}

        key_columns = self._business_key(obj)
        self._validate_columns_exist(key_columns, columns, "business_key")

        required_columns = [
            name
            for name, cfg in columns.items()
            if cfg.get("nullable", True) is False
            and cfg.get("generation") != "identity"
            and "default" not in cfg
        ]

        self._validate_columns_exist(
            required_columns, columns, "required_columns"
        )

        # Build aggregate query for row count, business key uniqueness
        # and required-column NULL counts.
        key_expression = sql.SQL(", ").join(
            sql.Identifier(name) for name in key_columns
        )

        null_expressions = [
            sql.SQL(
                "COUNT(*) FILTER (WHERE {} IS NULL) AS {}"
            ).format(
                sql.Identifier(name),
                sql.Identifier(f"null_{index}"),
            )
            for index, name in enumerate(required_columns)
        ]

        null_select = (
            sql.SQL(", ") + sql.SQL(", ").join(null_expressions)
            if null_expressions
            else sql.SQL("")
        )

        query = sql.SQL(
            """
            SELECT
                COUNT(*) AS total_records,
                COUNT(DISTINCT ROW({})) AS distinct_business_keys
                {}
            FROM {}
            WHERE snapshot_id = %s
            """
        ).format(key_expression, null_select, target)

        cursor.execute(query, (request.snapshot_id,))
        stats = self._fetch_one(cursor)

        total_records = stats["total_records"]
        distinct_keys = stats["distinct_business_keys"]

        if total_records != records_written:
            raise GoldObjectValidationError(
                f"{obj.name}: {total_records} rows found for snapshot, "
                f"{records_written} inserted."
            )

        if distinct_keys != records_written:
            raise GoldObjectValidationError(
                f"{obj.name}: business key is not unique "
                "within the snapshot."
            )

        checks["row_count"] = total_records
        checks["business_key"] = {
            "columns": key_columns,
            "distinct": distinct_keys,
        }

        for index, column_name in enumerate(required_columns):
            null_count = stats[f"null_{index}"]
            if null_count:
                raise GoldObjectValidationError(
                    f"{obj.name}: {null_count} NULL values in "
                    f"required column {column_name!r}."
                )

        checks["required_columns"] = required_columns

        geometry_columns = {
            name: cfg
            for name, cfg in columns.items()
            if str(cfg.get("type", "")).lower().startswith("geometry(")
        }

        repaired = 0

        for geometry_column, geometry_config in geometry_columns.items():
            geometry_stats = self._validate_geometry(
                cursor=cursor,
                request=request,
                target=target,
                geometry_column=geometry_column,
                geometry_config=geometry_config,
                columns=columns,
                records_written=records_written,
            )

            repaired += geometry_stats["repaired_geometries"]
            checks[f"geometry:{geometry_column}"] = geometry_stats

        return GoldObjectValidationResult(
            records_written=records_written,
            records_rejected=0,
            records_repaired=repaired,
            checks=checks,
        )

    def _validate_geometry(
        self,
        *,
        cursor: Any,
        request: GoldObjectLoadRequest,
        target: sql.Identifier,
        geometry_column: str,
        geometry_config: Mapping[str, Any],
        columns: Mapping[str, Any],
        records_written: int,
    ) -> dict[str, int]:
        obj = request.object_config

        declared_type = str(geometry_config.get("type", ""))
        match = self._GEOMETRY_TYPE.fullmatch(declared_type)

        if match is None:
            raise GoldObjectValidationError(
                f"{obj.name}.{geometry_column}: unsupported geometry "
                f"type declaration {declared_type!r}."
            )

        expected_type = match.group(1).upper()
        expected_srid = int(match.group(2))

        repair_flag = self._transformation_column(
            columns, "geometry_was_repaired"
        )
        validity_reason = self._transformation_column(
            columns, "source_geometry_validity_reason"
        )

        select_parts = [
            sql.SQL(
                "COUNT(*) FILTER (WHERE {} IS NULL) AS null_geometries"
            ).format(sql.Identifier(geometry_column)),
            sql.SQL(
                "COUNT(*) FILTER (WHERE {} IS NOT NULL "
                "AND ST_IsEmpty({})) AS empty_geometries"
            ).format(
                sql.Identifier(geometry_column),
                sql.Identifier(geometry_column),
            ),
            sql.SQL(
                "COUNT(*) FILTER (WHERE {} IS NOT NULL "
                "AND NOT ST_IsValid({})) AS invalid_geometries"
            ).format(
                sql.Identifier(geometry_column),
                sql.Identifier(geometry_column),
            ),
            sql.SQL(
                "COUNT(*) FILTER (WHERE {} IS NOT NULL "
                "AND ST_SRID({}) <> %s) AS wrong_srid"
            ).format(
                sql.Identifier(geometry_column),
                sql.Identifier(geometry_column),
            ),
            sql.SQL(
                "COUNT(*) FILTER (WHERE {} IS NOT NULL "
                "AND GeometryType({}) <> %s) AS wrong_types"
            ).format(
                sql.Identifier(geometry_column),
                sql.Identifier(geometry_column),
            ),
        ]

        if repair_flag:
            select_parts.append(
                sql.SQL(
                    "COUNT(*) FILTER (WHERE {}) AS repaired_geometries"
                ).format(sql.Identifier(repair_flag))
            )

        if validity_reason:
            select_parts.append(
                sql.SQL(
                    "COUNT(*) FILTER (WHERE {} IS NOT NULL) "
                    "AS geometries_with_reason"
                ).format(sql.Identifier(validity_reason))
            )

        query = sql.SQL(
            "SELECT {} FROM {} WHERE snapshot_id = %s"
        ).format(
            sql.SQL(", ").join(select_parts),
            target,
        )

        cursor.execute(
            query,
            (expected_srid, expected_type, request.snapshot_id),
        )
        stats = self._fetch_one(cursor)

        failures = {
            key: stats[key]
            for key in (
                "null_geometries",
                "empty_geometries",
                "invalid_geometries",
                "wrong_srid",
                "wrong_types",
            )
            if stats[key] != 0
        }

        if failures:
            raise GoldObjectValidationError(
                f"{obj.name}.{geometry_column}: geometry validation "
                f"failed: {failures}."
            )

        repaired = stats.get("repaired_geometries", 0)
        reasons = stats.get("geometries_with_reason", 0)

        if repair_flag and validity_reason and repaired != reasons:
            raise GoldObjectValidationError(
                f"{obj.name}: repair traceability is inconsistent "
                f"({repaired} flags, {reasons} reasons)."
            )

        if repair_flag:
            source_geometry = self._source_geometry_column(
                geometry_config, geometry_column
            )
            source_schema = self._required_string(
                getattr(request.source, "silver_schema", None),
                "source.silver_schema",
            )
            source_table = self._required_string(
                getattr(request.source, "silver_table", None),
                "source.silver_table",
            )

            execution_id = request.source_execution.get("execution_id")
            if execution_id is None:
                execution_id = request.execution_id

            if execution_id is None:
                raise GoldObjectValidationError(
                    f"{obj.name}: source execution_id is required "
                    "to validate geometry repairs."
                )

            source_query = sql.SQL(
                """
                SELECT COUNT(*) FILTER (
                    WHERE {} IS NOT NULL AND NOT ST_IsValid({})
                ) AS invalid_source
                FROM {}.{}
                WHERE execution_id = %s
                """
            ).format(
                sql.Identifier(source_geometry),
                sql.Identifier(source_geometry),
                sql.Identifier(source_schema),
                sql.Identifier(source_table),
            )

            cursor.execute(source_query, (execution_id,))
            source_stats = self._fetch_one(cursor)
            invalid_source = source_stats["invalid_source"]

            if repaired != invalid_source:
                raise GoldObjectValidationError(
                    f"{obj.name}: {repaired} geometries repaired "
                    f"but {invalid_source} invalid geometries found "
                    "in Silver."
                )
        else:
            invalid_source = 0

        return {
            "records": records_written,
            "null_geometries": stats["null_geometries"],
            "empty_geometries": stats["empty_geometries"],
            "invalid_geometries": stats["invalid_geometries"],
            "wrong_srid": stats["wrong_srid"],
            "wrong_types": stats["wrong_types"],
            "repaired_geometries": repaired,
            "geometries_with_reason": reasons,
            "invalid_source_geometries": invalid_source,
        }

    @staticmethod
    def _business_key(obj: Any) -> tuple[str, ...]:
        if obj.business_key:
            return tuple(obj.business_key)

        constraints = obj.raw.get("constraints", {})
        candidates = (
            list(constraints.get("primary_key", []))
            + list(constraints.get("unique", []))
        )

        for candidate in candidates:
            if "snapshot_id" in candidate:
                key = tuple(
                    column for column in candidate
                    if column != "snapshot_id"
                )
                if key:
                    return key

        raise GoldObjectValidationError(
            f"{obj.name}: no business key declared. "
            "Declare business_key or a unique/primary key "
            "containing snapshot_id."
        )

    @staticmethod
    def _transformation_column(
        columns: Mapping[str, Any],
        transformation_name: str,
    ) -> str | None:
        matches = [
            name
            for name, config in columns.items()
            if config.get("transformation") == transformation_name
        ]

        if len(matches) > 1:
            raise GoldObjectValidationError(
                f"Transformation {transformation_name!r} "
                "is declared on multiple columns."
            )

        return matches[0] if matches else None

    @staticmethod
    def _source_geometry_column(
        geometry_config: Mapping[str, Any],
        target_column: str,
    ) -> str:
        source_ref = geometry_config.get("source")

        if not isinstance(source_ref, str) or not source_ref.startswith(
            "silver."
        ):
            raise GoldObjectValidationError(
                f"{target_column}: geometry source must use "
                "the 'silver.column' notation."
            )

        source_column = source_ref.split(".", 1)[1]
        if not source_column:
            raise GoldObjectValidationError(
                f"{target_column}: source geometry column is empty."
            )

        return source_column

    @staticmethod
    def _validate_columns_exist(
        names: list[str] | tuple[str, ...],
        columns: Mapping[str, Any],
        label: str,
    ) -> None:
        missing = [name for name in names if name not in columns]
        if missing:
            raise GoldObjectValidationError(
                f"{label}: undeclared columns: {missing}."
            )

    @staticmethod
    def _required_string(value: Any, path: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise GoldObjectValidationError(
                f"Missing or invalid configuration: {path}."
            )
        return value.strip()

    @staticmethod
    def _fetch_one(cursor: Any) -> Mapping[str, Any]:
        row = cursor.fetchone()
        if row is None:
            raise GoldObjectValidationError(
                "Validation query returned no result."
            )
        return row
