
from contextlib import contextmanager
from types import SimpleNamespace

import pytest

from scripts.gold.build.lock import (
    GoldBuildLockError,
    PostgresAdvisoryBuildLock,
)


# ---------------------------------------------------------------------
# Fake PostgreSQL connection
# ---------------------------------------------------------------------

class FakeCursor:
    def __init__(self, connection):
        self.connection = connection

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def execute(self, query, params=None):
        self.connection.calls.append((query, params))

    def fetchone(self):
        return (self.connection.unlock_result,)


class FakeConnection:
    def __init__(self, unlock_result=True):
        self.autocommit = False
        self.unlock_result = unlock_result
        self.calls = []
        self.closed = False

    def cursor(self):
        return FakeCursor(self)


class FakeConnectionFactory:
    def __init__(self, connection=None):
        self.connection = connection or FakeConnection()
        self.calls = 0

    @contextmanager
    def __call__(self):
        self.calls += 1

        try:
            yield self.connection
        finally:
            self.connection.closed = True


# ---------------------------------------------------------------------
# Plan builder
# ---------------------------------------------------------------------

def make_plan(
    *,
    domain="cadastre",
    publication="cadastre_department",
    scope_type="department",
    scope_key="department:34",
):
    return SimpleNamespace(
        config=SimpleNamespace(
            domain=SimpleNamespace(
                name=domain,
                publication_name=publication,
                scope={"scope_type": scope_type},
            )
        ),
        context=SimpleNamespace(
            scope_key=scope_key,
        ),
    )


# ---------------------------------------------------------------------
# Key generation
# ---------------------------------------------------------------------

def test_publication_lock_key_is_deterministic():
    plan = make_plan()

    first = PostgresAdvisoryBuildLock.publication_lock_key(plan)
    second = PostgresAdvisoryBuildLock.publication_lock_key(plan)

    assert first == second
    assert isinstance(first, int)
    assert -(2**63) <= first < 2**63


@pytest.mark.parametrize(
    "changes",
    [
        {"domain": "bdtopo"},
        {"publication": "another_publication"},
        {"scope_type": "commune"},
        {"scope_key": "department:30"},
    ],
)
def test_publication_lock_key_changes_with_publication_identity(changes):
    original = PostgresAdvisoryBuildLock.publication_lock_key(
        make_plan()
    )

    modified = PostgresAdvisoryBuildLock.publication_lock_key(
        make_plan(**changes)
    )

    assert original != modified


@pytest.mark.parametrize(
    "changes",
    [
        {"domain": ""},
        {"publication": ""},
        {"scope_type": ""},
        {"scope_key": ""},
    ],
)
def test_publication_lock_key_rejects_incomplete_identity(changes):
    plan = make_plan(**changes)

    with pytest.raises(ValueError, match="Incomplete"):
        PostgresAdvisoryBuildLock.publication_lock_key(plan)


# ---------------------------------------------------------------------
# Lock lifecycle
# ---------------------------------------------------------------------

def test_lock_acquires_and_releases_advisory_lock():
    plan = make_plan()
    connection = FakeConnection()
    factory = FakeConnectionFactory(connection)
    lock = PostgresAdvisoryBuildLock(factory)

    with lock(plan):
        assert connection.autocommit is True
        assert factory.calls == 1
        assert connection.closed is False
        assert len(connection.calls) == 1
        assert connection.calls[0][0] == (
            "SELECT pg_advisory_lock(%s)"
        )

    assert len(connection.calls) == 2
    assert connection.calls[1][0] == (
        "SELECT pg_advisory_unlock(%s)"
    )

    assert connection.calls[0][1] == connection.calls[1][1]
    assert connection.closed is True


def test_lock_releases_even_when_build_fails():
    connection = FakeConnection()
    factory = FakeConnectionFactory(connection)
    lock = PostgresAdvisoryBuildLock(factory)

    with pytest.raises(RuntimeError, match="Build failure"):
        with lock(make_plan()):
            raise RuntimeError("Build failure")

    assert len(connection.calls) == 2
    assert connection.calls[1][0] == (
        "SELECT pg_advisory_unlock(%s)"
    )


def test_lock_raises_when_unlock_returns_false():
    connection = FakeConnection(unlock_result=False)
    factory = FakeConnectionFactory(connection)
    lock = PostgresAdvisoryBuildLock(factory)

    with pytest.raises(
        GoldBuildLockError,
        match="was not held",
    ):
        with lock(make_plan()):
            pass

    assert len(connection.calls) == 2
    assert connection.closed is True


def test_lock_uses_one_dedicated_connection():
    connection = FakeConnection()
    factory = FakeConnectionFactory(connection)
    lock = PostgresAdvisoryBuildLock(factory)

    with lock(make_plan()):
        pass

    assert factory.calls == 1
    assert connection.autocommit is True
