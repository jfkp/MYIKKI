
from contextlib import contextmanager
from uuid import uuid4
import uuid
import pytest

from scripts.gold.build.engine import (
    GoldBuildEngine,
    GoldBuildExecutionError,
)
from scripts.gold.build.models import (
    GoldBuildRequest,
    GoldBuildResult,
    GoldObjectLoadResult,
)
from scripts.gold.build.planner import (
    GoldBuildPlan,
    GoldObjectPlan,
)
from scripts.gold.models import (
    ContractConfig,
    DomainConfig,
    GoldConfig,
    GoldObjectConfig,
    PublicationConfig,
    QualityConfig,
    SourcesConfig,
    StorageConfig,
    TransformationConfig,
)
from scripts.gold.quality.models import (
    QualityCheckResult,
    QualityReport,
    QualitySeverity,
    QualityStatus,
)
from scripts.gold.source.discovery_models import (
    SourceDiscoveryContext,
    SourceDiscoveryResult,
)
from scripts.gold.source.source_resolver import ResolvedSource


# ---------------------------------------------------------------------
# Fixtures and builders
# ---------------------------------------------------------------------

def make_object(
    name="parcelle",
    layer="parcelles",
):
    return GoldObjectConfig(
        name=name,
        enabled=True,
        required=True,
        load_order=1,
        source={"layer": layer},
        target={
            "schema": "gold",
            "table": name,
        },
        columns={
            "id": {"type": "integer"},
        },
    )


def make_config(
    *,
    loader_generation="bundle_v2",
):
    obj = make_object()

    return GoldConfig(
        contract=ContractConfig(
            name="ingestion",
            version="2.0",
            loader_generation=loader_generation,
            definition_version="1",
        ),
        domain=DomainConfig(
            name="test",
            publication_name="test_department",
            scope={"scope_type": "department"},
        ),
        storage=StorageConfig(
            schemas={
                "silver": "silver",
                "gold": "gold",
                "metadata": "meta",
            }
        ),
        sources=SourcesConfig(
            provider="postgres",
            resolution={},
        ),
        objects={
            obj.name: obj,
        },
        transformations=TransformationConfig(),
        quality=QualityConfig(),
        publication=PublicationConfig(),
    )


def make_plan(config, anchor_id):
    obj = config.get_object("parcelle")

    source = ResolvedSource(
        provider="postgres",
        source_layer="parcelles",
        silver_schema="silver",
        silver_table="silver_parcelles",
        columns={"id": {"type": "integer"}},
        reader_options={},
    )

    execution = {
        "execution_id": uuid4(),
        "layer_name": "parcelles",
        "source_name": "test_source",
        "dataset_version_id": 1,
        "content_hash": "content-hash",
        "records_read": 10,
        "records_loaded": 10,
    }

    discovery = SourceDiscoveryResult(
        anchor_execution={
            "execution_id": anchor_id,
        },
        context=SourceDiscoveryContext(
            source_name="test_source",
            country_code="FR",
            scope_type="department",
            scope_code="34",
            scope_key="department:34",
            vintage="2026-09-01",
        ),
        executions={
            "parcelles": execution,
        },
    )

    return GoldBuildPlan(
        config=config,
        anchor_execution_id=anchor_id,
        discovery=discovery,
        objects=(
            GoldObjectPlan(
                object_config=obj,
                source=source,
                source_execution=execution,
            ),
        ),
        definition_hash="definition-hash",
        definition_config={
            "definition_version": "1",
        },
        source_fingerprint="source-fingerprint",
    )


# ---------------------------------------------------------------------
# Fake collaborators
# ---------------------------------------------------------------------

class FakePlanner:
    def __init__(self, plan):
        self.plan = plan
        self.calls = []

    def create_plan(self, config, anchor_execution_id):
        self.calls.append((config, anchor_execution_id))
        return self.plan


class FakeLoader:
    def __init__(
        self,
        result=None,
        error=None,
        events=None,
    ):
        self.result = result
        self.error = error
        self.events = events if events is not None else []
        self.requests = []

    def load(self, request):
        self.requests.append(request)
        self.events.append("loader")

        if self.error:
            raise self.error

        return self.result


class FakeLoaderResolver:
    def __init__(self, loader):
        self.loader = loader
        self.calls = []

    def resolve(self, object_config):
        self.calls.append(object_config)
        return self.loader



class FakeSnapshotLifecycle:
    def __init__(
        self,
        *,
        snapshot_id=None,
        events=None,
        finalize_error=None,
    ):
        self.snapshot_id = snapshot_id or uuid.uuid4()
        self.events = events if events is not None else []
        self.finalize_error = finalize_error

        # Conserver les noms et structures attendus par les tests.
        self.created_plans = []
        self.recorded_objects = []
        self.finalized = []
        self.failed = []

    def create(self, plan):
        self.events.append("create")
        self.created_plans.append(plan)
        return self.snapshot_id

    def record_object(
        self,
        cursor,
        snapshot_id,
        result,
        plan,
    ):
        self.events.append("record_object")

        self.recorded_objects.append(
            (cursor, snapshot_id, result, plan)
        )

    def finalize_ready(
        self,
        cursor,
        snapshot_id,
        plan,
    ):
        self.events.append("finalize_ready")

        self.finalized.append(
            (cursor, snapshot_id, plan)
        )

        if self.finalize_error is not None:
            raise self.finalize_error

    def mark_failed(
        self,
        snapshot_id,
        error_message,
        plan,
    ):
        self.events.append("mark_failed")

        self.failed.append(
            (snapshot_id, error_message, plan)
        )

class FakeQualityRunner:
    def __init__(
        self,
        report=None,
        events=None,
    ):
        self.report = report or QualityReport()
        self.events = events if events is not None else []
        self.calls = []

    def run(self, config, cursor,snapshot_id):
        self.events.append("quality")
        self.calls.append((config, cursor))
        return self.report


class FakeTransactionProvider:
    def __init__(self, cursor=None):
        self.cursor = cursor if cursor is not None else object()
        self.entered = 0
        self.exited = 0
        self.rolled_back = False

    @contextmanager
    def __call__(self):
        self.entered += 1

        try:
            yield self.cursor
        except Exception:
            self.rolled_back = True
            raise
        finally:
            self.exited += 1


class FakeBuildLock:
    def __init__(self, events=None):
        self.events = events if events is not None else []
        self.entered = 0
        self.exited = 0

    @contextmanager
    def __call__(self, plan):
        self.entered += 1
        self.events.append("lock_enter")

        try:
            yield
        finally:
            self.events.append("lock_exit")
            self.exited += 1


# ---------------------------------------------------------------------
# Shared test factory
# ---------------------------------------------------------------------

def make_successful_loader_result():
    return GoldObjectLoadResult(
        object_name="parcelle",
        target_schema="gold",
        target_table="parcelle",
        records_written=10,
        records_rejected=0,
        records_repaired=0,
        execution_seconds=0.1,
    )


def make_blocking_quality_report():
    result = QualityCheckResult(
        rule_name="test_rule",
        object_name="parcelle",
        check_type="not_null",
        severity=QualitySeverity.ERROR,
        status=QualityStatus.ERROR,
        affected_rows=1,
        details={"message": "Test blocking rule"},
    )

    return QualityReport(results=(result,))


def make_engine(
    *,
    config=None,
    loader=None,
    quality_report=None,
    finalize_error=None,
    events=None,
):
    config = config or make_config()
    anchor_id = uuid4()
    plan = make_plan(config, anchor_id)

    events = events if events is not None else []

    planner = FakePlanner(plan)

    loader = loader or FakeLoader(
        result=make_successful_loader_result(),
        events=events,
    )

    loader_resolver = FakeLoaderResolver(loader)

    transaction = FakeTransactionProvider()

    lifecycle = FakeSnapshotLifecycle(
        finalize_error=finalize_error,
        events=events,
    )

    quality = FakeQualityRunner(
        report=quality_report,
        events=events,
    )

    lock = FakeBuildLock(events=events)

    engine = GoldBuildEngine(
        planner=planner,
        loader_resolver=loader_resolver,
        transaction_provider=transaction,
        snapshot_lifecycle=lifecycle,
        quality_runner=quality,
        build_lock=lock,
    )

    request = GoldBuildRequest(
        config=config,
        anchor_execution_id=anchor_id,
    )

    return {
        "engine": engine,
        "request": request,
        "plan": plan,
        "planner": planner,
        "loader": loader,
        "transaction": transaction,
        "lifecycle": lifecycle,
        "quality": quality,
        "lock": lock,
        "events": events,
    }


# ---------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------

def test_dry_run_does_not_create_snapshot_or_open_transaction():
    context = make_engine()

    request = GoldBuildRequest(
        config=context["request"].config,
        anchor_execution_id=context["request"].anchor_execution_id,
        dry_run=True,
    )

    result = context["engine"].run(request)

    assert isinstance(result, GoldBuildResult)
    assert result.status == "DRY_RUN"
    assert result.dry_run is True
    assert result.snapshot_id is None

    assert len(context["planner"].calls) == 1
    assert context["lifecycle"].created_plans == []
    assert context["transaction"].entered == 0
    assert context["loader"].requests == []
    assert context["quality"].calls == []


def test_draft_contract_is_rejected_before_planning():
    config = make_config(
        loader_generation="configuration_only_draft"
    )

    context = make_engine(config=config)

    with pytest.raises(
        GoldBuildExecutionError,
        match="configuration_only_draft",
    ):
        context["engine"].run(context["request"])

    assert context["planner"].calls == []
    assert context["lifecycle"].created_plans == []
    assert context["transaction"].entered == 0


def test_successful_build_uses_one_shared_transaction_cursor():
    context = make_engine()

    result = context["engine"].run(context["request"])

    cursor = context["transaction"].cursor

    assert result.status == "READY"
    assert result.dry_run is False
    assert result.snapshot_id == context["lifecycle"].snapshot_id

    assert len(context["loader"].requests) == 1
    assert context["loader"].requests[0].cursor is cursor

    assert context["quality"].calls[0][1] is cursor

    assert context["lifecycle"].recorded_objects[0][0] is cursor
    assert context["lifecycle"].finalized[0][0] is cursor

    assert context["transaction"].entered == 1
    assert context["transaction"].exited == 1
    assert context["transaction"].rolled_back is False

    assert context["lifecycle"].failed == []
    assert context["lifecycle"].finalized

    assert context["lock"].entered == 1
    assert context["lock"].exited == 1


def test_successful_build_respects_operation_order():
    events = []
    context = make_engine(events=events)

    context["engine"].run(context["request"])

    assert events == [
        "lock_enter",
        "create",
        "loader",
        "record_object",
        "quality",
        "finalize_ready",
        "lock_exit",
    ]


def test_blocking_quality_report_rolls_back_and_marks_snapshot_failed():
    context = make_engine(
        quality_report=make_blocking_quality_report()
    )

    with pytest.raises(
        GoldBuildExecutionError,
        match="quality checks are blocking",
    ):
        context["engine"].run(context["request"])

    assert context["transaction"].rolled_back is True
    assert context["lifecycle"].finalized == []
    assert len(context["lifecycle"].failed) == 1

    assert context["lifecycle"].failed[0][0] == (
        context["lifecycle"].snapshot_id
    )


def test_loader_error_rolls_back_and_marks_snapshot_failed():
    context = make_engine(
        loader=FakeLoader(
            error=RuntimeError("Loader failure")
        )
    )

    with pytest.raises(
        RuntimeError,
        match="Loader failure",
    ):
        context["engine"].run(context["request"])

    assert context["transaction"].rolled_back is True
    assert context["quality"].calls == []
    assert context["lifecycle"].finalized == []
    assert len(context["lifecycle"].failed) == 1


def test_loader_cannot_return_an_unexpected_target():
    context = make_engine(
        loader=FakeLoader(
            result=GoldObjectLoadResult(
                object_name="parcelle",
                target_schema="other_schema",
                target_table="parcelle",
                records_written=10,
            )
        )
    )

    with pytest.raises(
        GoldBuildExecutionError,
        match="Unexpected target schema",
    ):
        context["engine"].run(context["request"])

    assert context["transaction"].rolled_back is True
    assert context["quality"].calls == []
    assert context["lifecycle"].finalized == []
    assert len(context["lifecycle"].failed) == 1


def test_finalize_ready_error_rolls_back_and_marks_snapshot_failed():
    context = make_engine(
        finalize_error=RuntimeError("Finalize failure")
    )

    with pytest.raises(
        RuntimeError,
        match="Finalize failure",
    ):
        context["engine"].run(context["request"])

    assert context["transaction"].rolled_back is True
    assert context["lifecycle"].finalized
    assert len(context["lifecycle"].failed) == 1


def test_warning_quality_report_does_not_block_build():
    warning = QualityCheckResult(
        rule_name="warning_rule",
        object_name="parcelle",
        check_type="not_null",
        severity=QualitySeverity.WARNING,
        status=QualityStatus.WARNING,
        affected_rows=1,
    )

    context = make_engine(
        quality_report=QualityReport(results=(warning,))
    )

    result = context["engine"].run(context["request"])

    assert result.status == "READY"
    assert result.quality_report.warning_checks == 1
    assert result.quality_report.is_blocking is False
    assert context["lifecycle"].finalized
    assert context["lifecycle"].failed == []
