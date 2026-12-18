
"""PostgreSQL repository for Silver execution provenance."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from psycopg import sql
from psycopg.rows import dict_row

from scripts.common.database import get_connection


class SourceRepositoryError(RuntimeError):
    """Raised when source provenance cannot be retrieved unambiguously."""


@dataclass(frozen=True, slots=True)
class SourceRepositoryConfig:
    """Physical metadata relations used by the PostgreSQL repository."""

    schema: str
    execution_table: str = "ingestion_execution"
    acquisition_dataset_table: str = "acquisition_dataset"
    acquisition_table: str = "acquisition"
    dataset_version_table: str = "dataset_version"

    def __post_init__(self) -> None:
        for field_name in (
            "schema",
            "execution_table",
            "acquisition_dataset_table",
            "acquisition_table",
            "dataset_version_table",
        ):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(
                    f"Repository configuration {field_name!r} "
                    "must be a non-empty string."
                )


class PostgresSourceRepository:
    """Read normalized Silver execution provenance from PostgreSQL."""

    def __init__(
        self,
        config: SourceRepositoryConfig,
        connection_factory: Callable[[], Any] | None = None,
    ) -> None:
        if not isinstance(config, SourceRepositoryConfig):
            raise TypeError("config must be a SourceRepositoryConfig.")

        self.config = config
        self._connection_factory = connection_factory or get_connection

    def get_execution(self, execution_id: UUID) -> dict[str, Any]:
        """Retrieve exactly one execution and its acquisition provenance."""

        if execution_id is None:
            raise ValueError("execution_id is required.")

        query = self._provenance_query(
            "WHERE ie.execution_id = %s"
        )

        rows = self._fetch_all(query, (execution_id,))

        if len(rows) != 1:
            raise SourceRepositoryError(
                "Silver execution not found or provenance is not unique: "
                f"{execution_id} (rows={len(rows)})."
            )

        return rows[0]

    def get_scope_executions(
        self,
        anchor: Mapping[str, Any],
    ) -> list[dict[str, Any]]:
        """Retrieve executions matching the anchor's source identity."""

        if not isinstance(anchor, Mapping):
            raise TypeError("anchor must be a Mapping.")

        required_fields = (
            "country_code",
            "scope_type",
            "scope_code",
            "acquisition_source_name",
            "vintage",
        )

        missing = [
            field
            for field in required_fields
            if field not in anchor or anchor[field] is None
        ]

        if missing:
            raise ValueError(
                "Anchor is missing required fields: "
                + ", ".join(missing)
            )

        for field in required_fields:
            value = anchor[field]
            if not isinstance(value, str) or not value.strip():
                raise ValueError(
                    f"Anchor field {field!r} must be a non-empty string."
                )

        query = self._provenance_query(
            """
            WHERE ad.country_code = %s
              AND ad.scope_type = %s
              AND ad.scope_code = %s
              AND a.source_name = %s
              AND a.vintage = %s
            ORDER BY
                ad.resource_name,
                ie.completed_at DESC NULLS LAST,
                ie.started_at DESC,
                ie.execution_id DESC
            """
        )

        params = (
            anchor["country_code"],
            anchor["scope_type"],
            anchor["scope_code"],
            anchor["acquisition_source_name"],
            anchor["vintage"],
        )

        return self._fetch_all(query, params)

    def _fetch_all(
        self,
        query: sql.Composable,
        params: tuple[Any, ...],
    ) -> list[dict[str, Any]]:
        """Execute a read query and return dictionary rows."""

        with self._connection_factory() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(query, params)
                rows = cursor.fetchall()

        return [dict(row) for row in rows]

    def _provenance_query(self, suffix: str) -> sql.Composable:
        """Build the shared provenance query with safe SQL identifiers."""

        config = self.config

        execution_table = self._relation(
            config.schema,
            config.execution_table,
        )
        acquisition_dataset_table = self._relation(
            config.schema,
            config.acquisition_dataset_table,
        )
        acquisition_table = self._relation(
            config.schema,
            config.acquisition_table,
        )
        dataset_version_table = self._relation(
            config.schema,
            config.dataset_version_table,
        )

        select = sql.SQL(
            """
            SELECT
                ie.execution_id,
                ie.status,
                ad.resource_name AS layer_name,
                ad.scope_code AS scope_code,
                ad.country_code,
                ad.scope_type,
                ie.records_read,
                ie.records_loaded,
                ie.started_at,
                ie.completed_at,
                ad.acquisition_dataset_id,
                ad.acquisition_id,
                a.source_name AS acquisition_source_name,
                a.vintage AS acquisition_vintage,
                a.scope_type AS acquisition_scope_type,
                a.scope_codes AS acquisition_scope_codes,
                a.acquisition_status AS global_acquisition_status,
                ad.acquisition_status AS resource_acquisition_status,
                ad.sha256 AS acquisition_sha256,
                ad.dataset_version_id,
                dv.source_name,
                dv.vintage,
                dv.content_hash,
                dv.file_format,
                dv.compression
            FROM {} ie
            JOIN {} ad
              ON ad.acquisition_dataset_id = ie.acquisition_dataset_id
            JOIN {} a
              ON a.acquisition_id = ad.acquisition_id
            LEFT JOIN {} dv
              ON dv.dataset_version_id = ad.dataset_version_id
            """
        ).format(
            execution_table,
            acquisition_dataset_table,
            acquisition_table,
            dataset_version_table,
        )

        return select + sql.SQL(suffix)

    @staticmethod
    def _relation(schema: str, table: str) -> sql.Composed:
        """Build a safely quoted schema-qualified SQL relation."""

        return sql.SQL("{}.{}").format(
            sql.Identifier(schema),
            sql.Identifier(table),
        )
