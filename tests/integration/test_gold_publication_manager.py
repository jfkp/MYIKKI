
"""PostgreSQL integration tests for Gold PublicationManager.

Run with:
    $env:RUN_POSTGRES_INTEGRATION="1"
    python -m pytest -v tests/integration/test_gold_publication_manager.py

Uses temporary tables and the application's configured database user.
"""

from __future__ import annotations

import os
import uuid
from contextlib import contextmanager

import pytest
from psycopg import sql
from psycopg.rows import dict_row

from scripts.common.database import get_connection
import scripts.common.publication_manager as publication_manager


pytestmark = pytest.mark.skipif(
    os.getenv("RUN_POSTGRES_INTEGRATION") != "1",
    reason="PostgreSQL integration tests are disabled.",
)


IDENTITY = (
    "integration_test",
    "integration_publication",
    "department",
    "department:99",
)


@pytest.fixture
def publication_context(monkeypatch):
    """Create isolated temporary tables and reuse one PostgreSQL session."""

    connection_context = get_connection()
    connection = connection_context.__enter__()

    settings = {
        "snapshot_table": ("pg_temp", "gold_snapshot"),
        "control_table": ("pg_temp", "gold_snapshot_control"),
        "ready_status": "READY",
        "published_status": "ACTIVE",
        "retired_status": "RETIRED",
    }

    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                CREATE TEMP TABLE gold_snapshot (
                    snapshot_id UUID PRIMARY KEY,
                    domain_name VARCHAR(100) NOT NULL,
                    publication_name VARCHAR(150) NOT NULL,
                    scope_type VARCHAR(50) NOT NULL,
                    scope_key VARCHAR(250) NOT NULL,
                    status VARCHAR(20) NOT NULL,
                    published_at TIMESTAMPTZ NULL,
                    error_message TEXT NULL,

                    UNIQUE (
                        snapshot_id,
                        domain_name,
                        publication_name,
                        scope_type,
                        scope_key
                    ),

                    CHECK (
                        status IN (
                            'BUILDING',
                            'READY',
                            'ACTIVE',
                            'RETIRED',
                            'FAILED'
                        )
                    )
                ) ON COMMIT PRESERVE ROWS
            """)

            cursor.execute("""
                CREATE TEMP TABLE gold_snapshot_control (
                    domain_name VARCHAR(100) NOT NULL,
                    publication_name VARCHAR(150) NOT NULL,
                    scope_type VARCHAR(50) NOT NULL,
                    scope_key VARCHAR(250) NOT NULL,
                    active_snapshot_id UUID NULL,
                    updated_at TIMESTAMPTZ NOT NULL
                        DEFAULT CURRENT_TIMESTAMP,

                    PRIMARY KEY (
                        domain_name,
                        publication_name,
                        scope_type,
                        scope_key
                    ),

                    FOREIGN KEY (
                        active_snapshot_id,
                        domain_name,
                        publication_name,
                        scope_type,
                        scope_key
                    )
                    REFERENCES pg_temp.gold_snapshot (
                        snapshot_id,
                        domain_name,
                        publication_name,
                        scope_type,
                        scope_key
                    )
                ) ON COMMIT PRESERVE ROWS
            """)

        @contextmanager
        def reuse_connection():
            """Reuse the test connection without committing or closing it."""
            with connection.transaction():
                yield connection

        monkeypatch.setattr(
            publication_manager,
            "get_connection",
            reuse_connection,
        )

        yield {
            "connection": connection,
            "settings": settings,
            "identity": IDENTITY,
        }

    finally:
        connection_context.__exit__(None, None, None)


def insert_snapshot(context, status="READY"):
    snapshot_id = uuid.uuid4()

    with context["connection"].cursor() as cursor:
        cursor.execute(
            """
            INSERT INTO pg_temp.gold_snapshot (
                snapshot_id,
                domain_name,
                publication_name,
                scope_type,
                scope_key,
                status
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (snapshot_id, *context["identity"], status),
        )

    return snapshot_id


def read_snapshot(context, snapshot_id):
    with context["connection"].cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            """
            SELECT snapshot_id, status, published_at
            FROM pg_temp.gold_snapshot
            WHERE snapshot_id = %s
            """,
            (snapshot_id,),
        )
        return cursor.fetchone()


def read_control(context):
    with context["connection"].cursor(row_factory=dict_row) as cursor:
        cursor.execute("""
            SELECT active_snapshot_id, updated_at
            FROM pg_temp.gold_snapshot_control
        """)
        return cursor.fetchone()


def test_first_publication_activates_ready_snapshot(publication_context):
    context = publication_context
    snapshot_id = insert_snapshot(context)

    publication_manager.publish_snapshot(
        snapshot_id,
        context["settings"],
    )

    snapshot = read_snapshot(context, snapshot_id)
    control = read_control(context)

    assert snapshot["status"] == "ACTIVE"
    assert snapshot["published_at"] is not None
    assert control["active_snapshot_id"] == snapshot_id
    assert control["updated_at"] is not None


def test_repeated_publication_is_idempotent(publication_context):
    context = publication_context
    snapshot_id = insert_snapshot(context)

    publication_manager.publish_snapshot(
        snapshot_id,
        context["settings"],
    )

    first_snapshot = read_snapshot(context, snapshot_id)
    first_control = read_control(context)

    publication_manager.publish_snapshot(
        snapshot_id,
        context["settings"],
    )

    second_snapshot = read_snapshot(context, snapshot_id)
    second_control = read_control(context)

    assert second_snapshot["status"] == "ACTIVE"
    assert second_snapshot["published_at"] == first_snapshot["published_at"]
    assert second_control["active_snapshot_id"] == snapshot_id
    assert second_control["updated_at"] == first_control["updated_at"]


def test_publication_replaces_previous_active_snapshot(publication_context):
    context = publication_context

    first_id = insert_snapshot(context)
    second_id = insert_snapshot(context)

    publication_manager.publish_snapshot(first_id, context["settings"])
    publication_manager.publish_snapshot(second_id, context["settings"])

    assert read_snapshot(context, first_id)["status"] == "RETIRED"
    assert read_snapshot(context, second_id)["status"] == "ACTIVE"
    assert read_control(context)["active_snapshot_id"] == second_id


def test_publication_failure_rolls_back_all_changes(publication_context):
    context = publication_context
    connection = context["connection"]

    first_id = insert_snapshot(context)
    second_id = insert_snapshot(context)

    publication_manager.publish_snapshot(first_id, context["settings"])

    with connection.cursor() as cursor:
        cursor.execute("""
            CREATE FUNCTION pg_temp.reject_snapshot_activation()
            RETURNS trigger
            LANGUAGE plpgsql
            AS $$
            BEGIN
                IF OLD.status = 'READY'
                   AND NEW.status = 'ACTIVE' THEN
                    RAISE EXCEPTION 'forced publication failure';
                END IF;

                RETURN NEW;
            END;
            $$
        """)

        cursor.execute("""
            CREATE TRIGGER trg_reject_snapshot_activation
            BEFORE UPDATE OF status
            ON pg_temp.gold_snapshot
            FOR EACH ROW
            EXECUTE FUNCTION pg_temp.reject_snapshot_activation()
        """)

    with pytest.raises(Exception, match="forced publication failure"):
        publication_manager.publish_snapshot(second_id, context["settings"])

    assert read_snapshot(context, first_id)["status"] == "ACTIVE"
    assert read_snapshot(context, second_id)["status"] == "READY"
    assert read_snapshot(context, second_id)["published_at"] is None
    assert read_control(context)["active_snapshot_id"] == first_id
