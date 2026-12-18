
from uuid import uuid4

import pytest

from scripts.gold.build.planner import (
    GoldBuildPlan,
    GoldBuildPlanner,
    GoldBuildPlanningError,
)
from scripts.gold.models import (
    GoldConfig,
    GoldObjectConfig,
)
from scripts.gold.source.discovery_models import (
    SourceDiscoveryContext,
    SourceDiscoveryPolicy,
    SourceDiscoveryResult,
)
from scripts.gold.source.source_resolver import ResolvedSource


def make_object(name, layer, load_order):
    return GoldObjectConfig(
        name=name,
        enabled=True,
        required=True,
        load_order=load_order,
        source={"layer": layer},
        target={"schema": "gold", "table": name},
        columns={"id": {"type": "integer"}},
    )


def make_config(objects):
    from scripts.gold.models import (
        ContractConfig,
        DomainConfig,
        StorageConfig,
        SourcesConfig,
        TransformationConfig,
        QualityConfig,
        PublicationConfig,
    )

    return GoldConfig(
        contract=ContractConfig(
            name="ingestion",
            version="2.0",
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
        objects=objects,
        transformations=TransformationConfig(),
        quality=QualityConfig(),
        publication=PublicationConfig(),
    )


def make_execution(layer):
    return {
        "execution_id": uuid4(),
        "layer_name": layer,
        "source_name": "test_source",
        "dataset_version_id": 1,
        "content_hash": f"hash-{layer}",
        "records_read": 10,
        "records_loaded": 10,
    }


def make_discovery(objects, anchor_id):
    layers = {
        obj.source["layer"]
        for obj in objects.values()
    }

    executions = {
        layer: make_execution(layer)
        for layer in layers
    }

    return SourceDiscoveryResult(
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


class FakeSourceDiscovery:
    def __init__(self, result):
        self.result = result
        self.calls = []

    def discover(self, anchor_execution_id, policy):
        self.calls.append((anchor_execution_id, policy))
        return self.result


def make_resolved_source(layer):
    return ResolvedSource(
        provider="postgres",
        source_layer=layer,
        silver_schema="silver",
        silver_table=f"silver_{layer}",
        columns={"id": {"type": "integer"}},
        reader_options={},
    )


def make_planner(config, anchor_id):
    discovery_result = make_discovery(config.objects, anchor_id)
    discovery = FakeSourceDiscovery(discovery_result)

    def order_objects(active, all_objects):
        return sorted(
            active.values(),
            key=lambda item: item.load_order,
        )

    def resolve_source(gold_config, object_config):
        return make_resolved_source(
            object_config.source["layer"]
        )

    def build_policy(gold_config, required_layers):
        return SourceDiscoveryPolicy(
            source_name="test_source",
            expected_scope_type="department",
            required_layers=required_layers,
            allowed_scope_codes=("34",),
        )

    def calculate_definition(gold_config):
        return "definition-hash", {
            "definition_version": "1",
        }

    def calculate_fingerprint(executions):
        return "source-fingerprint"

    planner = GoldBuildPlanner(
        dependency_orderer=order_objects,
        source_resolver=resolve_source,
        source_discovery=discovery,
        discovery_policy_builder=build_policy,
        definition_identity_calculator=calculate_definition,
        source_fingerprint_calculator=calculate_fingerprint,
    )

    return planner, discovery


def test_planner_creates_complete_plan():
    objects = {
        "parcelle": make_object("parcelle", "parcelles", 1),
        "commune": make_object("commune", "communes", 2),
    }
    config = make_config(objects)
    anchor_id = uuid4()

    planner, discovery = make_planner(config, anchor_id)

    plan = planner.create_plan(config, anchor_id)

    assert isinstance(plan, GoldBuildPlan)
    assert plan.anchor_execution_id == anchor_id
    assert plan.object_names == ("parcelle", "commune")
    assert set(plan.executions) == {"parcelles", "communes"}
    assert plan.definition_hash == "definition-hash"
    assert plan.source_fingerprint == "source-fingerprint"
    assert len(discovery.calls) == 1


def test_planner_deduplicates_required_source_layers():
    objects = {
        "parcelle": make_object("parcelle", "parcelles", 1),
        "parcelle_secondaire": make_object(
            "parcelle_secondaire",
            "parcelles",
            2,
        ),
    }
    config = make_config(objects)

    planner, discovery = make_planner(config, uuid4())

    planner.create_plan(config, uuid4())

    policy = discovery.calls[0][1]
    assert policy.required_layers == ("parcelles",)


def test_planner_preserves_dependency_order():
    objects = {
        "second": make_object("second", "layer_b", 2),
        "first": make_object("first", "layer_a", 1),
    }
    config = make_config(objects)

    planner, _ = make_planner(config, uuid4())

    plan = planner.create_plan(config, uuid4())

    assert plan.object_names == ("first", "second")


def test_planner_rejects_empty_enabled_objects():
    config = make_config({
        "disabled": GoldObjectConfig(
            name="disabled",
            enabled=False,
            source={"layer": "parcelles"},
        )
    })

    planner, _ = make_planner(config, uuid4())

    with pytest.raises(
        GoldBuildPlanningError,
        match="No enabled Gold object",
    ):
        planner.create_plan(config, uuid4())


def test_planner_rejects_missing_source_execution():
    objects = {
        "parcelle": make_object("parcelle", "parcelles", 1),
    }
    config = make_config(objects)
    anchor_id = uuid4()

    planner, _ = make_planner(config, anchor_id)

    # La découverte retourne une autre couche que celle requise.
    # Le résultat reste valide structurellement, mais incomplet
    # pour le plan Gold demandé.
    discovery_result = SourceDiscoveryResult(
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
            "communes": make_execution("communes"),
        },
    )

    planner.source_discovery = FakeSourceDiscovery(
        discovery_result
    )

    with pytest.raises(
        GoldBuildPlanningError,
        match="No selected Silver execution",
    ):
        planner.create_plan(config, anchor_id)


def test_planner_rejects_resolved_source_layer_mismatch():
    objects = {
        "parcelle": make_object("parcelle", "parcelles", 1),
    }
    config = make_config(objects)
    anchor_id = uuid4()

    planner, _ = make_planner(config, anchor_id)

    # L'exécution Silver correcte existe, mais le résolveur
    # retourne une source physique d'une autre couche.
    planner.source_resolver = (
        lambda gold_config, object_config:
        make_resolved_source("another_layer")
    )

    with pytest.raises(
        GoldBuildPlanningError,
        match="Resolved source layer mismatch",
    ):
        planner.create_plan(config, anchor_id)


def test_planner_rejects_incomplete_dependency_order():
    objects = {
        "parcelle": make_object("parcelle", "parcelles", 1),
        "commune": make_object("commune", "communes", 2),
    }
    config = make_config(objects)
    planner, _ = make_planner(config, uuid4())

    planner.dependency_orderer = (
        lambda active, all_objects: [active["parcelle"]]
    )

    with pytest.raises(
        GoldBuildPlanningError,
        match="incomplete",
    ):
        planner.create_plan(config, uuid4())


def test_planner_rejects_policy_with_wrong_required_layers():
    objects = {
        "parcelle": make_object("parcelle", "parcelles", 1),
    }
    config = make_config(objects)
    planner, _ = make_planner(config, uuid4())

    planner.discovery_policy_builder = (
        lambda config, layers: SourceDiscoveryPolicy(
            source_name="test_source",
            expected_scope_type="department",
            required_layers=("communes",),
        )
    )

    with pytest.raises(
        GoldBuildPlanningError,
        match="policy layers",
    ):
        planner.create_plan(config, uuid4())


def test_build_plan_rejects_duplicate_object_names():
    objects = {
        "parcelle": make_object("parcelle", "parcelles", 1),
    }
    config = make_config(objects)
    anchor_id = uuid4()
    planner, _ = make_planner(config, anchor_id)

    plan = planner.create_plan(config, anchor_id)

    with pytest.raises(ValueError, match="Duplicate Gold objects"):
        GoldBuildPlan(
            config=config,
            anchor_execution_id=anchor_id,
            discovery=plan.discovery,
            objects=(plan.objects[0], plan.objects[0]),
            definition_hash="definition-hash",
            definition_config={},
            source_fingerprint="source-fingerprint",
        )
