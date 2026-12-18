
"""Unit tests for the generic Gold DML executor."""

from contextlib import contextmanager

import pytest
from psycopg import sql

from scripts.gold.sql.generator import DMLPlan
from scripts.gold.execution.dml_executor import (
    DMLExecutionError,
    DMLExecutionResult,
    DMLExecutor,
)


def make_plan():
    return DMLPlan(
        object_name="test_object",
        operation="INSERT",
        target_schema="gold",
        target_table="test_table",
        columns=("id", "label"),
        statement=sql.SQL(
            "INSERT INTO gold.test_table (id, label) VALUES (%s, %s)"
        ),
        parameters=(1, "test"),
    )


class FakeCursor:
    def __init__(self, rowcount=1, error=None):
        self.rowcount = rowcount
        self.error = error
        self.executed_statement = None
        self.executed_parameters = None

    def execute(self, statement, params=None):
        if self.error is not None:
            raise self.error

        self.executed_statement = statement
        self.executed_parameters = params


def make_provider(cursor):
    @contextmanager
    def provider():
        yield cursor

    return provider


def test_execute_successfully_returns_execution_result():
    cursor = FakeCursor(rowcount=2)

    executor = DMLExecutor(
        cursor_provider=make_provider(cursor),
    )

    result = executor.execute(make_plan())

    assert isinstance(result, DMLExecutionResult)
    assert result.object_name == "test_object"
    assert result.operation == "INSERT"
    assert result.affected_rows == 2
    assert result.execution_seconds >= 0


def test_execute_passes_statement_and_parameters_to_cursor():
    cursor = FakeCursor(rowcount=1)
    plan = make_plan()

    executor = DMLExecutor(
        cursor_provider=make_provider(cursor),
    )

    executor.execute(plan)

    assert cursor.executed_statement is plan.statement
    assert cursor.executed_parameters == plan.parameters


def test_execute_returns_none_when_rowcount_is_unknown():
    cursor = FakeCursor(rowcount=-1)

    executor = DMLExecutor(
        cursor_provider=make_provider(cursor),
    )

    result = executor.execute(make_plan())

    assert result.affected_rows is None


def test_execute_wraps_database_errors():
    cursor = FakeCursor(
        error=RuntimeError("Simulated database error")
    )

    executor = DMLExecutor(
        cursor_provider=make_provider(cursor),
    )

    with pytest.raises(
        DMLExecutionError,
        match="Simulated database error",
    ) as exc_info:
        executor.execute(make_plan())

    assert exc_info.value.object_name == "test_object"
    assert exc_info.value.operation == "INSERT"
    assert isinstance(exc_info.value.__cause__, RuntimeError)


def test_execute_rejects_invalid_plan():
    cursor = FakeCursor()

    executor = DMLExecutor(
        cursor_provider=make_provider(cursor),
    )

    with pytest.raises(TypeError, match="DMLPlan"):
        executor.execute("not a plan")


def test_constructor_rejects_invalid_cursor_provider():
    with pytest.raises(TypeError, match="cursor_provider"):
        DMLExecutor(cursor_provider=None)
