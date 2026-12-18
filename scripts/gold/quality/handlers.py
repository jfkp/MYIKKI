
"""Read-only PostgreSQL quality check handlers."""

from __future__ import annotations

import uuid
from typing import Any

from psycopg import sql

from scripts.gold.quality.models import QualityRule


def _table(object_config: Any) -> sql.Composable:
    return sql.Identifier(
        object_config.target["schema"],
        object_config.target["table"],
    )


def _count(
    cursor: Any,
    statement: sql.Composable,
    parameters: tuple[Any, ...] = (),
) -> int:
    cursor.execute(statement, parameters)
    row = cursor.fetchone()

    if row is None:
        raise RuntimeError("Quality query returned no result.")

    value = next(iter(row.values())) if isinstance(row, dict) else row[0]
    return int(value or 0)


def not_null(
    cursor: Any,
    snapshot_id: uuid.UUID,
    object_config: Any,
    rule: QualityRule,
    objects: dict[str, Any],
) -> tuple[int, dict[str, Any]]:
    columns = rule.columns

    conditions = sql.SQL(" OR ").join(
        sql.SQL("{} IS NULL").format(sql.Identifier(column))
        for column in columns
    )

    statement = sql.SQL(
        "SELECT COUNT(*) FROM {} WHERE snapshot_id = %s AND ({})"
    ).format(_table(object_config), conditions)

    affected = _count(cursor, statement, (snapshot_id,))

    return affected, {
        "columns": list(columns),
        "snapshot_id": str(snapshot_id),
    }


def unique(
    cursor: Any,
    snapshot_id: uuid.UUID,
    object_config: Any,
    rule: QualityRule,
    objects: dict[str, Any],
) -> tuple[int, dict[str, Any]]:
    columns = rule.columns

    identifiers = [
        sql.Identifier(column)
        for column in columns
    ]

    non_null = sql.SQL(" AND ").join(
        sql.SQL("{} IS NOT NULL").format(identifier)
        for identifier in identifiers
    )

    grouped_columns = sql.SQL(", ").join(identifiers)

    statement = sql.SQL("""
        SELECT COALESCE(SUM(duplicate_group.group_size), 0)
        FROM (
            SELECT COUNT(*) AS group_size
            FROM {}
            WHERE snapshot_id = %s
              AND {}
            GROUP BY {}
            HAVING COUNT(*) > 1
        ) AS duplicate_group
    """).format(
        _table(object_config),
        non_null,
        grouped_columns,
    )

    affected = _count(cursor, statement, (snapshot_id,))

    return affected, {
        "columns": list(columns),
        "snapshot_id": str(snapshot_id),
        "count_semantics": "rows belonging to duplicate groups",
    }


def row_count(
    cursor: Any,
    snapshot_id: uuid.UUID,
    object_config: Any,
    rule: QualityRule,
    objects: dict[str, Any],
) -> tuple[int, dict[str, Any]]:
    statement = sql.SQL(
        "SELECT COUNT(*) FROM {} WHERE snapshot_id = %s"
    ).format(_table(object_config))

    total = _count(cursor, statement, (snapshot_id,))

    minimum = rule.parameters.get("min_rows")
    maximum = rule.parameters.get("max_rows")

    failed = (
        (minimum is not None and total < minimum)
        or (maximum is not None and total > maximum)
    )

    return int(failed), {
        "total_rows": total,
        "min_rows": minimum,
        "max_rows": maximum,
        "snapshot_id": str(snapshot_id),
    }


def foreign_key(
    cursor: Any,
    snapshot_id: uuid.UUID,
    object_config: Any,
    rule: QualityRule,
    objects: dict[str, Any],
) -> tuple[int, dict[str, Any]]:
    source_columns = rule.columns
    references = rule.parameters["references"]

    target_name = references["object"]
    target_columns = references["columns"]

    if target_name not in objects:
        raise ValueError(
            f"Foreign key references unknown object {target_name!r}."
        )

    target_config = objects[target_name]

    if not target_config.enabled:
        raise ValueError(
            f"Foreign key references disabled object {target_name!r}."
        )

    if len(source_columns) != len(target_columns):
        raise ValueError(
            "Foreign key source and reference columns must have "
            "the same number of elements."
        )

    if not source_columns:
        raise ValueError("Foreign key columns cannot be empty.")

    unknown = set(target_columns) - set(target_config.columns)

    if unknown:
        raise ValueError(
            f"Unknown reference columns in {target_name!r}: "
            f"{sorted(unknown)}."
        )

    non_null = sql.SQL(" AND ").join(
        sql.SQL("source.{} IS NOT NULL").format(
            sql.Identifier(column)
        )
        for column in source_columns
    )

    comparisons = sql.SQL(" AND ").join(
        sql.SQL("source.{} = reference.{}").format(
            sql.Identifier(source_column),
            sql.Identifier(target_column),
        )
        for source_column, target_column in zip(
            source_columns,
            target_columns,
        )
    )

    statement = sql.SQL("""
        SELECT COUNT(*)
        FROM {} AS source
        WHERE source.snapshot_id = %s
          AND {}
          AND NOT EXISTS (
              SELECT 1
              FROM {} AS reference
              WHERE reference.snapshot_id = %s
                AND {}
          )
    """).format(
        _table(object_config),
        non_null,
        _table(target_config),
        comparisons,
    )

    affected = _count(
        cursor,
        statement,
        (snapshot_id, snapshot_id),
    )

    return affected, {
        "source_columns": list(source_columns),
        "reference_object": target_name,
        "reference_columns": list(target_columns),
        "snapshot_id": str(snapshot_id),
    }


def geometry_valid(
    cursor: Any,
    snapshot_id: uuid.UUID,
    object_config: Any,
    rule: QualityRule,
    objects: dict[str, Any],
) -> tuple[int, dict[str, Any]]:
    column = rule.column

    statement = sql.SQL("""
        SELECT COUNT(*)
        FROM {}
        WHERE snapshot_id = %s
          AND {} IS NOT NULL
          AND NOT ST_IsValid({})
    """).format(
        _table(object_config),
        sql.Identifier(column),
        sql.Identifier(column),
    )

    affected = _count(cursor, statement, (snapshot_id,))

    return affected, {
        "column": column,
        "snapshot_id": str(snapshot_id),
    }


def geometry_not_empty(
    cursor: Any,
    snapshot_id: uuid.UUID,
    object_config: Any,
    rule: QualityRule,
    objects: dict[str, Any],
) -> tuple[int, dict[str, Any]]:
    column = rule.column

    statement = sql.SQL("""
        SELECT COUNT(*)
        FROM {}
        WHERE snapshot_id = %s
          AND (
              {} IS NULL
              OR ST_IsEmpty({})
          )
    """).format(
        _table(object_config),
        sql.Identifier(column),
        sql.Identifier(column),
    )

    affected = _count(cursor, statement, (snapshot_id,))

    return affected, {
        "column": column,
        "snapshot_id": str(snapshot_id),
    }


def geometry_srid(
    cursor: Any,
    snapshot_id: uuid.UUID,
    object_config: Any,
    rule: QualityRule,
    objects: dict[str, Any],
) -> tuple[int, dict[str, Any]]:
    column = rule.column
    expected_srid = rule.parameters["srid"]

    statement = sql.SQL("""
        SELECT COUNT(*)
        FROM {}
        WHERE snapshot_id = %s
          AND {} IS NOT NULL
          AND ST_SRID({}) <> %s
    """).format(
        _table(object_config),
        sql.Identifier(column),
        sql.Identifier(column),
    )

    affected = _count(
        cursor,
        statement,
        (snapshot_id, expected_srid),
    )

    return affected, {
        "column": column,
        "expected_srid": expected_srid,
        "snapshot_id": str(snapshot_id),
    }
