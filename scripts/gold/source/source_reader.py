
"""PostgreSQL/PostGIS reader for Silver sources consumed by Gold."""

from __future__ import annotations

import logging
import uuid

from abc import ABC, abstractmethod
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from typing import Any

from psycopg import sql
from psycopg.rows import dict_row

from scripts.common.database import get_connection
from scripts.gold.source.source_resolver import ResolvedSource


logger = logging.getLogger(__name__)


class SourceReadError(RuntimeError):
    """Raised when a Silver source cannot be read."""


@dataclass(frozen=True, slots=True)
class SourceBatch:
    """A batch of rows read from a Silver source."""

    rows: tuple[dict[str, Any], ...]
    batch_number: int

    @property
    def row_count(self) -> int:
        return len(self.rows)

    @property
    def is_empty(self) -> bool:
        return not self.rows


class SourceReader(ABC):
    """Abstract contract for reading resolved Silver sources."""

    @abstractmethod
    def read_batches(
        self,
        source: ResolvedSource,
        batch_size: int = 5000,
    ) -> Iterator[SourceBatch]:
        """Read a source and yield batches of rows."""
        raise NotImplementedError


class PostgresSourceReader(SourceReader):
    """Read Silver tables from PostgreSQL/PostGIS."""

    def read_batches(
        self,
        source: ResolvedSource,
        batch_size: int = 5000,
    ) -> Iterator[SourceBatch]:
        """Read a Silver table using a server-side cursor.

        The database transaction is explicitly read-only.
        The source table is never modified.
        """

        self._validate_source(source)
        self._validate_batch_size(batch_size)

        query = self._build_query(source)
        cursor_name = f"gold_source_{uuid.uuid4().hex}"

        logger.info(
            "Lecture Silver : %s.%s | source_layer=%s | batch_size=%s",
            source.silver_schema,
            source.silver_table,
            source.source_layer,
            batch_size,
        )

        try:
            with get_connection() as connection:
                # The transaction must remain read-only.
                connection.execute(
                    "SET TRANSACTION READ ONLY"
                )

                with connection.cursor(
                    name=cursor_name,
                    row_factory=dict_row,
                ) as cursor:
                    cursor.execute(query)

                    batch_number = 0

                    # First fetch is needed to handle empty tables.
                    current_rows = cursor.fetchmany(batch_size)

                    while current_rows:
                        batch_number += 1

                        # Look ahead to identify the final batch.
                        next_rows = cursor.fetchmany(batch_size)

                        yield SourceBatch(
                            rows=tuple(dict(row) for row in current_rows),
                            batch_number=batch_number,
                        )

                        current_rows = next_rows

            logger.info(
                "Lecture Silver terminée : %s.%s",
                source.silver_schema,
                source.silver_table,
            )

        except Exception as exc:
            logger.exception(
                "Erreur de lecture Silver : %s.%s",
                source.silver_schema,
                source.silver_table,
            )

            raise SourceReadError(
                "Impossible de lire la source Silver "
                f"{source.silver_schema}.{source.silver_table} "
                f"(source_layer={source.source_layer})."
            ) from exc

    @staticmethod
    def _validate_source(source: ResolvedSource) -> None:
        if not isinstance(source, ResolvedSource):
            raise SourceReadError(
                "source doit être une instance de ResolvedSource."
            )

        for field_name in ("silver_schema", "silver_table"):
            value = getattr(source, field_name)

            if not isinstance(value, str) or not value:
                raise SourceReadError(
                    f"Identifiant SQL invalide : {field_name}."
                )

        if not isinstance(source.columns, Mapping):
            raise SourceReadError(
                "ResolvedSource.columns doit être un mapping."
            )

        if not source.columns:
            raise SourceReadError(
                "Aucune colonne déclarée pour la source Silver."
            )

        for column_name in source.columns:
            if not isinstance(column_name, str) or not column_name:
                raise SourceReadError(
                    f"Nom de colonne invalide : {column_name!r}."
                )

    @staticmethod
    def _validate_batch_size(batch_size: int) -> None:
        if (
            isinstance(batch_size, bool)
            or not isinstance(batch_size, int)
            or batch_size <= 0
        ):
            raise SourceReadError(
                "batch_size doit être un entier strictement positif."
            )

    @staticmethod
    def _build_query(source: ResolvedSource) -> sql.Composed:
        """Build a safe SELECT using SQL identifiers."""

        columns = [
            sql.Identifier(column_name)
            for column_name in source.columns
        ]

        return sql.SQL("SELECT {} FROM {}.{}").format(
            sql.SQL(", ").join(columns),
            sql.Identifier(source.silver_schema),
            sql.Identifier(source.silver_table),
        )
