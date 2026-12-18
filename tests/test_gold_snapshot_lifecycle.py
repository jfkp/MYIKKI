
from uuid import uuid4
import uuid

import pytest

from scripts.gold.build.models import GoldObjectLoadResult
from scripts.gold.build.planner import GoldBuildPlan, GoldObjectPlan
from scripts.gold.build.snapshot_lifecycle import SnapshotLifecycleAdapter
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
from scripts.gold.source.discovery_models import (
    SourceDiscoveryContext,
    SourceDiscoveryResult,
)
from scripts.gold.source.source_resolver import ResolvedSource


# ---------------------------------------------------------------------
# Fixtures and builders
# ---------------------------------------------------------------------

SNAPSHOT_CONFIG = {
    "enabled": True,
    "metadata_table": "meta.gold_snapshot",
    "source_table": "meta.gold_snapshot_source",
    "object_table": "meta.gold_snapshot_object",
    "control_table": "meta.gold_snapshot_control",
    "initial_status": "BUILDING",
    "ready_status": "READY",
    "published_status": "ACTIVE",
    "retired_status": "RETIRED",
    "failed_status": "FAILED",
    "require_all_enabled_objects": True,
    "definition_version": "test-gold-v1",
}


def make_object(
    name="parcelle",
    layer="parcelles",
    table=None,
):
    return GoldObjectConfig(
        name=name,
        enabled=True,
        required=True,
        load_order=1,
        source={"layer": layer},
        target={
            "schema": "gold",
            "table": table or name,
        },
        columns={
            "id": {"type": "integer"},
        },
    )


def make_config(
    *,
    snapshot=None,
    objects=None,
):
    if objects is None:
        obj = make_object()
        objects = {obj.name: obj}

    return GoldConfig(
        contract=ContractConfig(
            name="ingestion",
            version="2.0",
            loader_generation="bundle_v2",
            definition_version="contract-v1",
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
        objects=objects,
        transformations=TransformationConfig(),
        quality=QualityConfig(),
        publication=PublicationConfig(
            enabled=True,
            snapshot=(
                dict(SNAPSHOT_CONFIG)
                if snapshot is None
                else snapshot
            ),
        ),
    )



def make_plan(config=None):
    config = config or make_config()
    anchor_id = uuid4()

    executions = {}
    object_plans = []

    for obj in config.enabled_objects.values():
        layer = obj.source["layer"]

        execution = {
            "execution_id": uuid4(),
            "layer_name": layer,
            "source_name": "test_source",
            "dataset_version_id": 1,
            "content_hash": f"content-hash-{layer}",
            "records_read": 10,
            "records_loaded": 10,
        }

        executions[layer] = execution

        source = ResolvedSource(
            provider="postgres",
            source_layer=layer,
            silver_schema="silver",
            silver_table=f"silver_{layer}",
            columns={"id": {"type": "integer"}},
            reader_options={},
        )

        object_plans.append(
            GoldObjectPlan(
                object_config=obj,
                source=source,
                source_execution=execution,
            )
        )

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
        executions=executions,
    )

    return GoldBuildPlan(
        config=config,
        anchor_execution_id=anchor_id,
        discovery=discovery,
        objects=tuple(object_plans),
        definition_hash="definition-hash",
        definition_config={"definition_version": "test-gold-v1"},
        source_fingerprint="source-fingerprint",
    )


def make_load_result():
    return GoldObjectLoadResult(
        object_name="parcelle",
        target_schema="gold",
        target_table="parcelle",
        records_written=10,
        records_rejected=1,
        records_repaired=2,
        execution_seconds=0.1,
    )


# ---------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------

def test_build_settings_maps_configuration_to_snapshot_manager():
    plan = make_plan()

    settings = SnapshotLifecycleAdapter._build_settings(plan)

    assert settings["domain_name"] == "test"
    assert settings["publication_name"] == "test_department"
    assert settings["scope_type"] == "department"

    assert settings["snapshot_table"] == ("meta", "gold_snapshot")
    assert settings["source_table"] == ("meta", "gold_snapshot_source")
    assert settings["object_table"] == ("meta", "gold_snapshot_object")
    assert settings["control_table"] == ("meta", "gold_snapshot_control")

    assert settings["initial_status"] == "BUILDING"
    assert settings["ready_status"] == "READY"
    assert settings["failed_status"] == "FAILED"
    assert settings["definition_version"] == "test-gold-v1"

    assert settings["gold_tables"] == {
        "parcelle": {
            "table": "parcelle",
            "enabled": True,
        }
    }

    assert settings["require_all_enabled_objects"] is True


def test_build_settings_rejects_disabled_snapshot():
    snapshot = dict(SNAPSHOT_CONFIG)
    snapshot["enabled"] = False

    plan = make_plan(make_config(snapshot=snapshot))

    with pytest.raises(ValueError, match="must be true"):
        SnapshotLifecycleAdapter._build_settings(plan)


def test_build_settings_rejects_non_boolean_require_all():
    snapshot = dict(SNAPSHOT_CONFIG)
    snapshot["require_all_enabled_objects"] = "false"

    plan = make_plan(make_config(snapshot=snapshot))

    with pytest.raises(ValueError, match="must be a boolean"):
        SnapshotLifecycleAdapter._build_settings(plan)


def test_build_settings_rejects_duplicate_physical_tables():
    objects = {
        "parcelle": make_object(
            name="parcelle",
            table="shared_table",
        ),
        "adresse": make_object(
            name="adresse",
            layer="adresses",
            table="shared_table",
        ),
    }

    plan = make_plan(make_config(objects=objects))

    with pytest.raises(ValueError, match="Duplicate Gold target table"):
        SnapshotLifecycleAdapter._build_settings(plan)


def test_qualified_table_accepts_unqualified_name():
    assert SnapshotLifecycleAdapter._qualified_table(
        "gold_snapshot",
        "meta",
        "metadata_table",
    ) == ("meta", "gold_snapshot")


def test_qualified_table_accepts_qualified_name():
    assert SnapshotLifecycleAdapter._qualified_table(
        "custom.gold_snapshot",
        "meta",
        "metadata_table",
    ) == ("custom", "gold_snapshot")


def test_qualified_table_rejects_invalid_name():
    with pytest.raises(ValueError, match="Invalid qualified table name"):
        SnapshotLifecycleAdapter._qualified_table(
            "schema.table.extra",
            "meta",
            "metadata_table",
        )


# ---------------------------------------------------------------------
# Snapshot manager delegation
# ---------------------------------------------------------------------

def test_create_delegates_to_common_snapshot_manager(monkeypatch):
    plan = make_plan()
    adapter = SnapshotLifecycleAdapter()
    expected_snapshot_id = uuid.uuid4()
    calls = {}

    def fake_create_snapshot(**kwargs):
        calls.update(kwargs)
        return expected_snapshot_id

    monkeypatch.setattr(
        "scripts.gold.build.snapshot_lifecycle.create_snapshot",
        fake_create_snapshot,
    )

    result = adapter.create(plan)

    assert result == expected_snapshot_id

    assert calls["context"] == {
        "source_name": "test_source",
        "country_code": "FR",
        "scope_type": "department",
        "scope_code": "34",
        "scope_key": "department:34",
        "vintage": "2026-09-01",
        "anchor_acquisition_id": None,
    }

    assert list(calls["executions"]) == ["parcelles"]
    assert calls["executions"]["parcelles"]["source_name"] == "test_source"

    assert calls["settings"]["snapshot_table"] == (
        "meta",
        "gold_snapshot",
    )
    assert calls["definition_hash"] == plan.definition_hash
    assert calls["source_fingerprint"] == plan.source_fingerprint
    assert calls["definition_config"] == dict(plan.definition_config)


def test_record_object_delegates_with_physical_table_name(monkeypatch):
    plan = make_plan()
    adapter = SnapshotLifecycleAdapter()
    cursor = object()
    snapshot_id = uuid.uuid4()
    result = make_load_result()
    calls = {}

    def fake_record_snapshot_object(*args, **kwargs):
        calls["args"] = args
        calls["kwargs"] = kwargs

    monkeypatch.setattr(
        "scripts.gold.build.snapshot_lifecycle.record_snapshot_object",
        fake_record_snapshot_object,
    )

    adapter.record_object(
        cursor,
        snapshot_id,
        result,
        plan,
    )

    assert calls["args"] == (cursor,)
    assert calls["kwargs"]["snapshot_id"] == snapshot_id
    assert calls["kwargs"]["object_name"] == "parcelle"
    assert calls["kwargs"]["metrics"] == {
        "records_written": 10,
        "records_rejected": 1,
        "records_repaired": 2,
    }
    assert calls["kwargs"]["settings"]["object_table"] == (
        "meta",
        "gold_snapshot_object",
    )


def test_record_object_rejects_unexpected_table(monkeypatch):
    plan = make_plan()
    adapter = SnapshotLifecycleAdapter()
    calls = []

    monkeypatch.setattr(
        "scripts.gold.build.snapshot_lifecycle.record_snapshot_object",
        lambda *args, **kwargs: calls.append((args, kwargs)),
    )

    result = GoldObjectLoadResult(
        object_name="parcelle",
        target_schema="gold",
        target_table="unexpected_table",
        records_written=10,
    )

    with pytest.raises(ValueError, match="Unexpected Gold target table"):
        adapter.record_object(
            object(),
            uuid.uuid4(),
            result,
            plan,
        )

    assert calls == []


def test_record_object_rejects_invalid_result():
    with pytest.raises(TypeError, match="GoldObjectLoadResult"):
        SnapshotLifecycleAdapter().record_object(
            object(),
            uuid.uuid4(),
            object(),
            make_plan(),
        )


def test_finalize_ready_delegates_to_common_snapshot_manager(monkeypatch):
    plan = make_plan()
    adapter = SnapshotLifecycleAdapter()
    cursor = object()
    snapshot_id = uuid.uuid4()
    calls = {}

    def fake_finalize(cursor_arg, snapshot_id_arg, settings_arg):
        calls["cursor"] = cursor_arg
        calls["snapshot_id"] = snapshot_id_arg
        calls["settings"] = settings_arg

    monkeypatch.setattr(
        "scripts.gold.build.snapshot_lifecycle.finalize_snapshot_ready",
        fake_finalize,
    )

    adapter.finalize_ready(cursor, snapshot_id, plan)

    assert calls["cursor"] is cursor
    assert calls["snapshot_id"] == snapshot_id
    assert calls["settings"]["ready_status"] == "READY"
    assert calls["settings"]["gold_tables"]["parcelle"]["table"] == "parcelle"


def test_mark_failed_delegates_to_common_snapshot_manager(monkeypatch):
    plan = make_plan()
    adapter = SnapshotLifecycleAdapter()
    snapshot_id = uuid.uuid4()
    calls = {}

    def fake_mark_failed(snapshot_id_arg, error_message_arg, settings_arg):
        calls["snapshot_id"] = snapshot_id_arg
        calls["error_message"] = error_message_arg
        calls["settings"] = settings_arg

    monkeypatch.setattr(
        "scripts.gold.build.snapshot_lifecycle.mark_snapshot_failed",
        fake_mark_failed,
    )

    adapter.mark_failed(
        snapshot_id,
        "Test failure",
        plan,
    )

    assert calls["snapshot_id"] == snapshot_id
    assert calls["error_message"] == "Test failure"
    assert calls["settings"]["failed_status"] == "FAILED"


def test_mark_failed_rejects_non_string_error():
    with pytest.raises(TypeError, match="error_message must be a string"):
        SnapshotLifecycleAdapter().mark_failed(
            uuid.uuid4(),
            None,
            make_plan(),
        )
