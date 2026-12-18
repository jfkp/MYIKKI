
from contextlib import contextmanager
from types import SimpleNamespace
import uuid
import pytest

from scripts.gold.quality import engine
from scripts.gold.quality.engine import (
    QualityEngineBuild,
    QualityExecutionError,
)
from scripts.gold.quality.models import (
    QualityRule,
    QualitySeverity,
    QualityStatus,
)


class FakeCursor:
    def __init__(self):
        self.executed = []

    def execute(self, query, params=None):
        self.executed.append((query, params))


class FakeRegistry:
    def __init__(self, handlers):
        self.handlers = handlers

    def get(self, identifier):
        return self.handlers[identifier]


def make_rule(
    *,
    name="check_test",
    check_type="test_check",
    severity=QualitySeverity.ERROR,
):
    return QualityRule(
        name=name,
        object_name="parcelles",
        check_type=check_type,
        severity=severity,
    )


def make_config(*, enabled=True):
    return SimpleNamespace(
        objects={
            "parcelles": SimpleNamespace(enabled=enabled),
        }
    )


def make_engine(monkeypatch, rules, handler):
    cursor = FakeCursor()
    provider_calls = []

    @contextmanager
    def cursor_provider():
        provider_calls.append(True)
        yield cursor

    registry = FakeRegistry({"test_check": handler})

    monkeypatch.setattr(
        engine,
        "resolve_rules_for_object",
        lambda config, name: rules,
    )

    quality_engine = QualityEngineBuild(
        cursor_provider=cursor_provider,
        registry=registry,
    )

    return quality_engine, provider_calls


def test_run_returns_pass_report_when_check_has_no_violations(
    monkeypatch,
):
    rule = make_rule()

    def handler(cursor, snapshot_id,object_config, rule, enabled_objects):
        return 0, {"message": "No violation"}

    quality_engine, provider_calls = make_engine(
        monkeypatch,
        [rule],
        handler,
    )

    report = quality_engine.run(make_config(),snapshot_id=uuid.uuid4(),)

    assert report.status == QualityStatus.PASS
    assert report.is_blocking is False
    assert report.checks_executed == 1
    assert report.passed_checks == 1
    assert report.error_checks == 0

    result = report.results[0]
    assert result.rule_name == "check_test"
    assert result.object_name == "parcelles"
    assert result.status == QualityStatus.PASS
    assert result.affected_rows == 0
    assert result.details == {"message": "No violation"}

    assert len(provider_calls) == 1


def test_run_returns_warning_report_when_warning_rule_has_violations(
    monkeypatch,
):
    rule = make_rule(severity=QualitySeverity.WARNING)

    def handler(cursor, snapshot_id,object_config, rule, enabled_objects):
        return 3, {"invalid_rows": 3}

    quality_engine, _ = make_engine(
        monkeypatch,
        [rule],
        handler,
    )

    report = quality_engine.run(make_config(),snapshot_id=uuid.uuid4(),)

    assert report.status == QualityStatus.WARNING
    assert report.is_blocking is False
    assert report.warning_checks == 1
    assert report.error_checks == 0
    assert report.results[0].status == QualityStatus.WARNING
    assert report.results[0].affected_rows == 3


def test_run_returns_error_report_when_error_rule_has_violations(
    monkeypatch,
):
    rule = make_rule(severity=QualitySeverity.ERROR)

    def handler(cursor, snapshot_id,object_config, rule, enabled_objects):
        return 2, {"invalid_rows": 2}

    quality_engine, _ = make_engine(
        monkeypatch,
        [rule],
        handler,
    )

    report = quality_engine.run(make_config(),snapshot_id=uuid.uuid4(),)

    assert report.status == QualityStatus.ERROR
    assert report.is_blocking is True
    assert report.error_checks == 1
    assert report.results[0].status == QualityStatus.ERROR


def test_run_returns_empty_report_without_opening_cursor(
    monkeypatch,
):
    quality_engine, provider_calls = make_engine(
        monkeypatch,
        [],
        lambda *args: (0, {}),
    )

    report = quality_engine.run(make_config(),snapshot_id=uuid.uuid4(),)

    assert report.checks_executed == 0
    assert report.results == ()
    assert report.status == QualityStatus.PASS
    assert provider_calls == []


def test_run_skips_disabled_objects(monkeypatch):
    resolver_calls = []

    monkeypatch.setattr(
        engine,
        "resolve_rules_for_object",
        lambda config, name: resolver_calls.append(name) or [],
    )

    provider_calls = []

    @contextmanager
    def cursor_provider():
        provider_calls.append(True)
        yield FakeCursor()

    quality_engine = QualityEngineBuild(
        cursor_provider=cursor_provider,
        registry=FakeRegistry({}),
    )

    report = quality_engine.run(make_config(enabled=False),snapshot_id=uuid.uuid4(),)

    assert resolver_calls == []
    assert provider_calls == []
    assert report.checks_executed == 0


def test_run_wraps_handler_exception_in_quality_execution_error(
    monkeypatch,
):
    rule = make_rule()

    def handler(cursor, snapshot_id,object_config, rule, enabled_objects):
        raise ValueError("Simulated handler failure")

    quality_engine, _ = make_engine(
        monkeypatch,
        [rule],
        handler,
    )

    with pytest.raises(QualityExecutionError) as exc_info:
        quality_engine.run(make_config(),snapshot_id=uuid.uuid4(),)

    assert exc_info.value.object_name == "parcelles"
    assert exc_info.value.rule_name == "check_test"
    assert isinstance(exc_info.value.__cause__, ValueError)


def test_run_rejects_negative_affected_rows(monkeypatch):
    rule = make_rule()

    def handler(cursor, snapshot_id,object_config, rule, enabled_objects):
        return -1, {}

    quality_engine, _ = make_engine(
        monkeypatch,
        [rule],
        handler,
    )

    with pytest.raises(QualityExecutionError) as exc_info:
        quality_engine.run(make_config(),snapshot_id=uuid.uuid4(),)

    assert exc_info.value.object_name == "parcelles"
    assert exc_info.value.rule_name == "check_test"
    assert isinstance(exc_info.value.__cause__, ValueError)


def test_run_rejects_non_integer_affected_rows(monkeypatch):
    rule = make_rule()

    def handler(cursor, snapshot_id,object_config, rule, enabled_objects):
        return None, {}

    quality_engine, _ = make_engine(
        monkeypatch,
        [rule],
        handler,
    )

    with pytest.raises(QualityExecutionError):
        
        quality_engine.run(
                        make_config(),
                        snapshot_id = uuid.uuid4(),
                    )
