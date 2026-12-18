
from uuid import uuid4

from scripts.gold.build.planner import GoldBuildPlanner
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
from scripts.gold.objects.dependency import order_gold_objects
from scripts.gold.source.discovery_models import (
    SourceDiscoveryContext,
    SourceDiscoveryPolicy,
    SourceDiscoveryResult,
)
from scripts.gold.source.source_resolver import ResolvedSource


class FakeSourceDiscovery:
    def __init__(self, result):
        self.result = result

    def discover(self, anchor_execution_id, policy):
        return self.result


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


def make_config():
    # Insertion volontairement inverse de l'ordre attendu.
    objects = {
        "commune": make_object("commune", "communes", 2),
        "parcelle": make_object("parcelle", "parcelles", 1),
    }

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


def make_discovery(config, anchor_id):
    executions = {}

    for obj in config.enabled_objects.values():
        layer = obj.source["layer"]
        executions[layer] = {
            "execution_id": uuid4(),
            "layer_name": layer,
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


def make_resolved_source(layer):
    return ResolvedSource(
        provider="postgres",
        source_layer=layer,
        silver_schema="silver",
        silver_table=f"silver_{layer}",
        columns={"id": {"type": "integer"}},
        reader_options={},
    )


def test_planner_uses_real_dependency_resolver_mapping():
    config = make_config()
    anchor_id = uuid4()

    # Vérifie d'abord le contrat réel du DependencyResolver.
    ordered = order_gold_objects(
        config.enabled_objects,
        config.objects,
    )

    assert isinstance(ordered, dict)
    assert tuple(ordered.keys()) == ("parcelle", "commune")
    assert all(
        isinstance(obj, GoldObjectConfig)
        for obj in ordered.values()
    )

    discovery = FakeSourceDiscovery(
        make_discovery(config, anchor_id)
    )

    planner = GoldBuildPlanner(
        dependency_orderer=order_gold_objects,
        source_resolver=lambda gold_config, obj: (
            make_resolved_source(obj.source["layer"])
        ),
        source_discovery=discovery,
        discovery_policy_builder=lambda gold_config, layers: (
            SourceDiscoveryPolicy(
                source_name="test_source",
                expected_scope_type="department",
                required_layers=layers,
                allowed_scope_codes=("34",),
            )
        ),
        definition_identity_calculator=lambda gold_config: (
            "definition-hash",
            {"definition_version": "1"},
        ),
        source_fingerprint_calculator=lambda executions: (
            "source-fingerprint"
        ),
    )

    plan = planner.create_plan(config, anchor_id)

    assert plan.object_names == ("parcelle", "commune")
    assert tuple(
        item.object_config.name for item in plan.objects
    ) == ("parcelle", "commune")
    assert set(plan.executions) == {"parcelles", "communes"}
