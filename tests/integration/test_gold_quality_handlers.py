
"""PostgreSQL integration tests for Gold quality handlers.

Run explicitly with:
    $env:RUN_POSTGRES_INTEGRATION="1"
    python -m pytest -v tests/integration/test_gold_quality_handlers.py

Uses temporary PostgreSQL tables only.
No permanent schemas or business tables are modified.
"""

from __future__ import annotations

import os
from types import SimpleNamespace
from uuid import uuid4

import pytest
from psycopg.rows import dict_row

from scripts.common.database import get_connection
from scripts.gold.quality.handlers import (
    foreign_key,
    geometry_not_empty,
    geometry_srid,
    geometry_valid,
    not_null,
    row_count,
    unique,
)

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_POSTGRES_INTEGRATION") != "1",
    reason="PostgreSQL integration tests are disabled.",
)


def make_object(name, table):
    return SimpleNamespace(
        name=name,
        enabled=True,
        target={
            "schema": "pg_temp",
            "table": table,
        },
        columns={
            "id": {},
            "parent_id": {},
            "nullable_value": {},
            "geom": {},
        },
    )


def make_rule(
    *,
    columns=(),
    column=None,
    parameters=None,
):
    return SimpleNamespace(
        columns=tuple(columns),
        column=column,
        parameters=parameters or {},
    )


def create_tables(connection):
    with connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute("""
            CREATE TEMP TABLE quality_reference (
                snapshot_id UUID NOT NULL,
                id BIGINT NOT NULL
            ) ON COMMIT PRESERVE ROWS
        """)

        cursor.execute("""
            CREATE TEMP TABLE quality_source (
                snapshot_id UUID NOT NULL,
                id BIGINT NOT NULL,
                parent_id BIGINT,
                nullable_value TEXT,
                geom geometry(Geometry)
            ) ON COMMIT PRESERVE ROWS
        """)


def insert_test_data(connection, snapshot_a, snapshot_b):
    with connection.cursor(row_factory=dict_row) as cursor:
        # Snapshot A: deliberately contains several quality violations.
        cursor.execute("""
            INSERT INTO pg_temp.quality_reference
                (snapshot_id, id)
            VALUES
                (%s, 10)
        """, (snapshot_a,))

        cursor.execute("""
            INSERT INTO pg_temp.quality_source
                (snapshot_id, id, parent_id, nullable_value, geom)
            VALUES
                (
                    %s, 1, 10, NULL,
                    ST_GeomFromText(
                        'POLYGON((0 0, 1 1, 1 0, 0 1, 0 0))',
                        4326
                    )
                ),
                (
                    %s, 2, 999, 'present',
                    ST_GeomFromText('POINT EMPTY', 4326)
                ),
                (
                    %s, 1, 10, 'present',
                    ST_GeomFromText('POINT(0 0)', 2154)
                )
        """, (snapshot_a, snapshot_a, snapshot_a))

        # Snapshot B: same business identifier as A, but valid data.
        cursor.execute("""
            INSERT INTO pg_temp.quality_reference
                (snapshot_id, id)
            VALUES
                (%s, 20)
        """, (snapshot_b,))

        cursor.execute("""
            INSERT INTO pg_temp.quality_source
                (snapshot_id, id, parent_id, nullable_value, geom)
            VALUES (
                %s, 1, 20, 'present',
                ST_GeomFromText('POINT(2 2)', 4326)
            )
        """, (snapshot_b,))


def test_quality_handlers_are_isolated_by_snapshot():
    snapshot_a = uuid4()
    snapshot_b = uuid4()

    source = make_object("source", "quality_source")
    reference = make_object("reference", "quality_reference")

    objects = {
        "source": source,
        "reference": reference,
    }

    with get_connection() as connection:
        create_tables(connection)
        insert_test_data(connection, snapshot_a, snapshot_b)

        with connection.cursor(row_factory=dict_row) as cursor:
            # NOT NULL
            rule = make_rule(columns=("nullable_value",))

            affected_a, details_a = not_null(
                cursor, snapshot_a, source, rule, objects
            )
            affected_b, details_b = not_null(
                cursor, snapshot_b, source, rule, objects
            )

            assert affected_a == 1
            assert affected_b == 0
            assert details_a["snapshot_id"] == str(snapshot_a)
            assert details_b["snapshot_id"] == str(snapshot_b)

            # UNIQUE: duplicate group contains two rows in A.
            rule = make_rule(columns=("id",))

            affected_a, _ = unique(
                cursor, snapshot_a, source, rule, objects
            )
            affected_b, _ = unique(
                cursor, snapshot_b, source, rule, objects
            )

            assert affected_a == 2
            assert affected_b == 0

            # ROW COUNT: A has 3 rows, B has 1 row.
            rule = make_rule(
                parameters={
                    "min_rows": 2,
                    "max_rows": 3,
                }
            )

            affected_a, _ = row_count(
                cursor, snapshot_a, source, rule, objects
            )
            affected_b, _ = row_count(
                cursor, snapshot_b, source, rule, objects
            )

            assert affected_a == 0
            assert affected_b == 1

            # FOREIGN KEY: parent 999 exists in neither snapshot.
            # The other references must be resolved in their own snapshot.
            rule = make_rule(
                columns=("parent_id",),
                parameters={
                    "references": {
                        "object": "reference",
                        "columns": ("id",),
                    }
                },
            )

            affected_a, _ = foreign_key(
                cursor, snapshot_a, source, rule, objects
            )
            affected_b, _ = foreign_key(
                cursor, snapshot_b, source, rule, objects
            )

            assert affected_a == 1
            assert affected_b == 0

            # GEOMETRY VALID
            rule = make_rule(column="geom")

            affected_a, _ = geometry_valid(
                cursor, snapshot_a, source, rule, objects
            )
            affected_b, _ = geometry_valid(
                cursor, snapshot_b, source, rule, objects
            )

            assert affected_a == 1
            assert affected_b == 0

            # GEOMETRY NOT EMPTY
            rule = make_rule(column="geom")

            affected_a, _ = geometry_not_empty(
                cursor, snapshot_a, source, rule, objects
            )
            affected_b, _ = geometry_not_empty(
                cursor, snapshot_b, source, rule, objects
            )

            assert affected_a == 1
            assert affected_b == 0

            # GEOMETRY SRID
            rule = make_rule(
                column="geom",
                parameters={"srid": 4326},
            )

            affected_a, _ = geometry_srid(
                cursor, snapshot_a, source, rule, objects
            )
            affected_b, _ = geometry_srid(
                cursor, snapshot_b, source, rule, objects
            )

            assert affected_a == 1
            assert affected_b == 0
