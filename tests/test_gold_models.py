
from dataclasses import FrozenInstanceError

import pytest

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


@pytest.fixture
def gold_config():
    objects = {
        "parcelles": GoldObjectConfig(
            name="parcelles",
            enabled=True,
            required=True,
            load_order=10,
            loader_type="geometry",
            depends_on=(),
            source={"table": "cad_parcelles"},
            target={"table": "parcelle"},
            columns={"id": {"source": "id"}},
        ),
        "communes": GoldObjectConfig(
            name="communes",
            enabled=True,
            required=True,
            load_order=20,
            loader_type="geometry",
            depends_on=(),
        ),
        "sections": GoldObjectConfig(
            name="sections",
            enabled=False,
            required=False,
            load_order=30,
        ),
    }

    return GoldConfig(
        contract=ContractConfig(
            name="gold",
            version="1.0",
            source_contract_version="2.0",
        ),
        domain=DomainConfig(
            name="cadastre",
            publication_name="cadastre_department",
            scope={"type": "department"},
        ),
        storage=StorageConfig(
            schemas={
                "silver": "silver",
                "gold": "gold",
                "metadata": "meta",
            }
        ),
        sources=SourcesConfig(
            provider="acquisition_dataset",
        ),
        objects=objects,
        transformations=TransformationConfig(),
        quality=QualityConfig(),
        publication=PublicationConfig(),
    )


def test_gold_config_contains_domain_and_contract(gold_config):
    assert gold_config.domain.name == "cadastre"
    assert gold_config.contract.version == "1.0"
    assert gold_config.contract.source_contract_version == "2.0"


def test_enabled_objects(gold_config):
    assert set(gold_config.enabled_objects) == {
        "parcelles",
        "communes",
    }


def test_required_objects(gold_config):
    assert set(gold_config.required_objects) == {
        "parcelles",
        "communes",
    }


def test_disabled_object_is_not_required(gold_config):
    assert "sections" not in gold_config.enabled_objects
    assert "sections" not in gold_config.required_objects


def test_get_object(gold_config):
    obj = gold_config.get_object("parcelles")

    assert obj.name == "parcelles"
    assert obj.loader_type == "geometry"
    assert obj.source["table"] == "cad_parcelles"


def test_get_unknown_object(gold_config):
    with pytest.raises(KeyError, match="Objet Gold inconnu"):
        gold_config.get_object("objet_inexistant")


def test_object_defaults():
    obj = GoldObjectConfig(name="test")

    assert obj.enabled is True
    assert obj.required is True
    assert obj.load_order is None
    assert obj.depends_on == ()
    assert obj.loader_type is None


def test_domain_keeps_custom_scope():
    domain = DomainConfig(
        name="bdtopo",
        publication_name="bdtopo_department",
        scope={
            "type": "department",
            "custom_scope_rule": "example",
        },
    )

    assert domain.scope["custom_scope_rule"] == "example"


def test_object_keeps_domain_extensions():
    obj = GoldObjectConfig(
        name="test",
        extensions={
            "validators": ["example.validator"],
            "hooks": ["example.before_publish"],
        },
    )

    assert obj.extensions["validators"] == ["example.validator"]
    assert obj.extensions["hooks"] == ["example.before_publish"]


def test_models_are_frozen():
    contract = ContractConfig(
        name="gold",
        version="1.0",
    )

    with pytest.raises(FrozenInstanceError):
        contract.name = "other"


def test_quality_and_publication_defaults():
    quality = QualityConfig()
    publication = PublicationConfig()

    assert quality.checks == ()
    assert publication.enabled is True
