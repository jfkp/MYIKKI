
"""Integration tests for the generic Gold DML executor.

Run explicitly with:
    $env:RUN_POSTGRES_INTEGRATION="1"
    python -m pytest -v tests/integration/test_gold_dml_executor.py

The tests use PostgreSQL temporary tables and one connection per test.
No permanent schemas or business tables are created or modified.
"""

from __future__ import annotations

import os
from contextlib import contextmanager

import pytest
from psycopg import sql

from scripts.common.database import get_connection
from scripts.gold.execution.dml_executor import (
    DMLExecutionError,
    DMLExecutor,
)
from scripts.gold.sql.generator import DMLPlan
from psycopg.rows import dict_row

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_POSTGRES_INTEGRATION") != "1",
    reason="PostgreSQL integration tests are disabled.",
)


@contextmanager
def transactional_cursor_provider(connection):
    """Provide a cursor inside an isolated transaction/savepoint."""

    with connection.transaction():
        with connection.cursor(row_factory=dict_row) as cursor:
            yield cursor


def create_target_table(connection):
    """Create an isolated temporary target table."""

    with connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            """
            CREATE TEMP TABLE gold_dml_target (
                id BIGINT PRIMARY KEY,
                label TEXT NOT NULL
            ) ON COMMIT PRESERVE ROWS
            """
        )


def make_plan(statement, parameters):
    """Build a DML plan for the temporary target."""

    return DMLPlan(
        object_name="integration_test_object",
        operation="INSERT",
        target_schema="pg_temp",
        target_table="gold_dml_target",
        columns=("id", "label"),
        statement=statement,
        parameters=parameters,
    )


def test_dml_executor_commits_successful_execution():
    """Verify successful execution and transaction commit."""

    with get_connection() as connection:
        create_target_table(connection)

        statement = sql.SQL(
            """
            INSERT INTO pg_temp.gold_dml_target (id, label)
            VALUES (%s, %s)
            """
        )

        plan = make_plan(
            statement,
            (1, "cadastre"),
        )

        executor = DMLExecutor(
            cursor_provider=lambda: transactional_cursor_provider(
                connection
            )
        )

        result = executor.execute(plan)

        assert result.object_name == "integration_test_object"
        assert result.operation == "INSERT"
        assert result.affected_rows == 1
        assert result.execution_seconds >= 0

        # Explicitly commit the transaction.
        connection.commit()

        # Verify the committed data in the same PostgreSQL session.
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT id, label
                FROM pg_temp.gold_dml_target
                WHERE id = %s
                """,
                (1,),
            )
            row = cursor.fetchone()

        assert row == {
            "id": 1,
            "label": "cadastre",
        }


def test_dml_executor_rolls_back_failed_execution():
    """Verify a failed DML statement is rolled back."""

    with get_connection() as connection:
        create_target_table(connection)

        statement = sql.SQL(
            """
            INSERT INTO pg_temp.gold_dml_target (id, label)
            VALUES (%s, %s), (%s, %s)
            """
        )

        # The second row violates the primary key constraint.
        plan = make_plan(
            statement,
            (
                1,
                "first row",
                1,
                "duplicate row",
            ),
        )

        executor = DMLExecutor(
            cursor_provider=lambda: transactional_cursor_provider(
                connection
            )
        )

        with pytest.raises(DMLExecutionError) as exc_info:
            executor.execute(plan)

        assert (
            exc_info.value.object_name
            == "integration_test_object"
        )
        assert exc_info.value.operation == "INSERT"

        # The failed statement must have been rolled back
        # by the transaction/savepoint managed by the provider.
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT COUNT(*) AS total
                FROM pg_temp.gold_dml_target
                """
            )
            result = cursor.fetchone()

        assert result["total"] == 0
