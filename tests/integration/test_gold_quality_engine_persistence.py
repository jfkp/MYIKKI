
"""PostgreSQL integration tests for Gold quality result persistence.

Run explicitly with:
    $env:RUN_POSTGRES_INTEGRATION="1"
    python -m pytest -v tests/integration/test_gold_quality_engine_persistence.py
"""

from __future__ import annotations

import os
import uuid
from types import SimpleNamespace

import pytest
from psycopg.rows import dict_row

import scripts.gold.quality.engine as quality_engine_module
from scripts.common.database import get_connection
from scripts.gold.quality.engine import QualityEngineBuild
from scripts.gold.quality.models import (
    QualityRule,
    QualitySeverity,
)
from scripts.gold.quality.registry import QualityRegistry


pytestmark = pytest.mark.skipif(
    os.getenv("RUN_POSTGRES_INTEGRATION") != "1",
    reason="PostgreSQL integration tests are disabled.",
)

QUALITY_TABLE = "meta.gold_snapshot_quality_check"


def get_existing_snapshot_id():
    """Return an existing snapshot ID for the persistence FK."""

    with get_connection() as connection:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT snapshot_id
                FROM meta.gold_snapshot
                ORDER BY started_at DESC
                LIMIT 1
                """
            )
            row = cursor.fetchone()

    if row is None:
        pytest.fail(
            "No snapshot exists in meta.gold_snapshot. "
            "An existing snapshot is required for the FK."
        )

    return row["snapshot_id"]


def make_engine(monkeypatch, rule_name):
    """Build an isolated engine with one deterministic test rule."""

    rule = QualityRule(
        name=rule_name,
        object_name="integration_object",
        check_type="integration_check",
        severity=QualitySeverity.ERROR,
        enabled=True,
        parameters={},
    )

    monkeypatch.setattr(
        quality_engine_module,
        "resolve_rules_for_object",
        lambda config, object_name: (
            [rule] if object_name == "integration_object" else []
        ),
    )

    registry = QualityRegistry()

    def integration_handler(
        cursor,
        snapshot_id,
        object_config,
        resolved_rule,
        enabled_objects,
    ):
        return 0, {
            "integration_test": True,
            "message": "Persistence verified",
        }

    registry.register("integration_check", integration_handler)

    # The external cursor must be used. The provider must not be called.
    def forbidden_cursor_provider():
        raise AssertionError(
            "The engine opened another connection instead "
            "of reusing the caller cursor."
        )

    engine = QualityEngineBuild(
        cursor_provider=forbidden_cursor_provider,
        registry=registry,
    )

    config = SimpleNamespace(
        objects={
            "integration_object": SimpleNamespace(enabled=True),
        }
    )

    return engine, config


def fetch_quality_result(snapshot_id, rule_name):
    """Read one persisted quality result from PostgreSQL."""

    with get_connection() as connection:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT
                    snapshot_id,
                    object_name,
                    rule_name,
                    check_type,
                    severity,
                    status,
                    affected_rows,
                    details,
                    execution_seconds
                FROM meta.gold_snapshot_quality_check
                WHERE snapshot_id = %s
                  AND object_name = %s
                  AND rule_name = %s
                """,
                (
                    snapshot_id,
                    "integration_object",
                    rule_name,
                ),
            )
            return cursor.fetchone()


def delete_quality_result(snapshot_id, rule_name):
    """Remove the test row after a committed persistence test."""

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM meta.gold_snapshot_quality_check
                WHERE snapshot_id = %s
                  AND object_name = %s
                  AND rule_name = %s
                """,
                (
                    snapshot_id,
                    "integration_object",
                    rule_name,
                ),
            )


def test_quality_engine_persists_results_in_postgres(monkeypatch):
    """Verify persisted values and commit visibility."""

    snapshot_id = get_existing_snapshot_id()
    rule_name = f"it_persist_{uuid.uuid4().hex}"

    engine, config = make_engine(monkeypatch, rule_name)

    try:
        with get_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                report = engine.run(
                    config,
                    cursor=cursor,
                    snapshot_id=snapshot_id,
                )

                assert report.checks_executed == 1
                assert report.passed_checks == 1

                # The row must already be visible in the same transaction.
                cursor.execute(
                    """
                    SELECT
                        snapshot_id,
                        object_name,
                        rule_name,
                        check_type,
                        severity,
                        status,
                        affected_rows,
                        details,
                        execution_seconds
                    FROM meta.gold_snapshot_quality_check
                    WHERE snapshot_id = %s
                      AND object_name = %s
                      AND rule_name = %s
                    """,
                    (
                        snapshot_id,
                        "integration_object",
                        rule_name,
                    ),
                )
                row = cursor.fetchone()

                assert row is not None
                assert row["snapshot_id"] == snapshot_id
                assert row["object_name"] == "integration_object"
                assert row["rule_name"] == rule_name
                assert row["check_type"] == "integration_check"
                assert row["severity"] == "ERROR"
                assert row["status"] == "PASS"
                assert row["affected_rows"] == 0
                assert row["details"] == {
                    "integration_test": True,
                    "message": "Persistence verified",
                }
                assert row["execution_seconds"] >= 0

        # The connection context has committed. Verify from a new connection.
        committed_row = fetch_quality_result(snapshot_id, rule_name)
        assert committed_row is not None
        assert committed_row["status"] == "PASS"

    finally:
        delete_quality_result(snapshot_id, rule_name)


def test_quality_engine_persistence_is_rolled_back(monkeypatch):
    """Verify quality result insertion follows the caller rollback."""

    snapshot_id = get_existing_snapshot_id()
    rule_name = f"it_rollback_{uuid.uuid4().hex}"

    engine, config = make_engine(monkeypatch, rule_name)

    with pytest.raises(RuntimeError, match="force transaction rollback"):
        with get_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                report = engine.run(
                    config,
                    cursor=cursor,
                    snapshot_id=snapshot_id,
                )

                assert report.checks_executed == 1

                # Confirm insertion before forcing the rollback.
                cursor.execute(
                    """
                    SELECT COUNT(*) AS row_count
                    FROM meta.gold_snapshot_quality_check
                    WHERE snapshot_id = %s
                      AND object_name = %s
                      AND rule_name = %s
                    """,
                    (
                        snapshot_id,
                        "integration_object",
                        rule_name,
                    ),
                )
                assert cursor.fetchone()["row_count"] == 1

                raise RuntimeError("force transaction rollback")

    # A new connection must not see the rolled-back insertion.
    rolled_back_row = fetch_quality_result(snapshot_id, rule_name)
    assert rolled_back_row is None
