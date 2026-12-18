
"""Integration tests for the PostgreSQL Gold SQL generator.

Run explicitly with:
    $env:RUN_POSTGRES_INTEGRATION="1"
    python -m pytest -v tests/integration/test_gold_generate_sql_postgres.py

The test uses PostgreSQL temporary tables only.
It never modifies business tables or existing Silver data.
"""

from __future__ import annotations

import os

from types import SimpleNamespace

import pytest
from psycopg import sql

from scripts.common.database import get_cursor
from scripts.gold.sql.generator import build_insert_select
from scripts.gold.objects.object_registry import ObjectRegistry


pytestmark = pytest.mark.skipif(
    os.getenv("RUN_POSTGRES_INTEGRATION") != "1",
    reason="PostgreSQL integration tests are disabled.",
)


SNAPSHOT_ID = "gold-integration-snapshot"
EXECUTION_ID = "gold-integration-execution-001"
OTHER_EXECUTION_ID = "gold-integration-execution-002"


def make_object():
    """Build a minimal Gold object configuration."""

    return SimpleNamespace(
        name="integration_test_object",
        target={
            "schema": "pg_temp",
            "table": "gold_generate_sql_target",
        },
        columns={
            "snapshot_id": {
                "type": "TEXT",
                "nullable": False,
                "source": "snapshot_id",
            },
            "id": {
                "type": "BIGINT",
                "nullable": False,
                "source": "silver.silver_id",
            },
            "label_upper": {
                "type": "TEXT",
                "nullable": False,
                "transformation": "uppercase_label",
            },
        },
    )


def make_source():
    """Build the resolved temporary Silver source."""

    return SimpleNamespace(
        silver_schema="pg_temp",
        silver_table="gold_generate_sql_source",
        columns={
            "silver_id",
            "label",
            "execution_id",
        },
    )


def test_postgres_generate_sql_executes_insert_select():
    """Execute generated SQL and verify isolation and data integrity."""

    with get_cursor() as cursor:

        # ---------------------------------------------------------
        # 1. Create isolated PostgreSQL temporary tables.
        # ---------------------------------------------------------

        cursor.execute(
            """
            CREATE TEMP TABLE gold_generate_sql_source (
                silver_id BIGINT NOT NULL,
                label TEXT NOT NULL,
                execution_id TEXT NOT NULL
            ) ON COMMIT DROP
            """
        )

        cursor.execute(
            """
            CREATE TEMP TABLE gold_generate_sql_target (
                snapshot_id TEXT NOT NULL,
                id BIGINT NOT NULL,
                label_upper TEXT NOT NULL
            ) ON COMMIT DROP
            """
        )

        # ---------------------------------------------------------
        # 2. Insert synthetic source data.
        # ---------------------------------------------------------

        cursor.executemany(
            """
            INSERT INTO pg_temp.gold_generate_sql_source (
                silver_id,
                label,
                execution_id
            )
            VALUES (%s, %s, %s)
            """,
            [
                (1, "cadastre", EXECUTION_ID),
                (2, "batiment", EXECUTION_ID),
                (3, "route", OTHER_EXECUTION_ID),
            ],
        )

        # ---------------------------------------------------------
        # 3. Capture source reference before execution.
        # ---------------------------------------------------------

        cursor.execute(
            """
            SELECT silver_id, label, execution_id
            FROM pg_temp.gold_generate_sql_source
            ORDER BY silver_id
            """
        )

        source_before = cursor.fetchall()

        assert len(source_before) == 3

        # ---------------------------------------------------------
        # 4. Register the SQL transformation.
        # ---------------------------------------------------------

        registry = ObjectRegistry()

        registry.register_transformation(
            "uppercase_label",
            sql.SQL("UPPER(source.{})").format(
                sql.Identifier("label")
            ),
        )

        # ---------------------------------------------------------
        # 5. Generate the DML plan.
        # ---------------------------------------------------------

        plan = build_insert_select(
            object_config=make_object(),
            source=make_source(),
            snapshot_id=SNAPSHOT_ID,
            execution_id=EXECUTION_ID,
            registry=registry,
        )

        assert plan.operation == "INSERT"

        assert plan.columns == (
            "snapshot_id",
            "id",
            "label_upper",
        )

        assert plan.parameters == (
            SNAPSHOT_ID,
            EXECUTION_ID,
        )

        # ---------------------------------------------------------
        # 6. Execute the generated SQL.
        # ---------------------------------------------------------

        cursor.execute(
            plan.statement,
            plan.parameters,
        )

        assert cursor.rowcount == 2

        # ---------------------------------------------------------
        # 7. Verify Gold target data.
        # ---------------------------------------------------------

        cursor.execute(
            """
            SELECT snapshot_id, id, label_upper
            FROM pg_temp.gold_generate_sql_target
            ORDER BY id
            """
        )

        target_rows = cursor.fetchall()

        assert target_rows == [
            {
                "snapshot_id": SNAPSHOT_ID,
                "id": 1,
                "label_upper": "CADASTRE",
            },
            {
                "snapshot_id": SNAPSHOT_ID,
                "id": 2,
                "label_upper": "BATIMENT",
            },
        ]

        # ---------------------------------------------------------
        # 8. Verify Silver source was not modified.
        # ---------------------------------------------------------

        cursor.execute(
            """
            SELECT silver_id, label, execution_id
            FROM pg_temp.gold_generate_sql_source
            ORDER BY silver_id
            """
        )

        source_after = cursor.fetchall()

        assert source_after == source_before

        assert len(source_after) == 3
