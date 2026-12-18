
from unittest.mock import Mock, patch

import pytest

from scripts.gold.build.factory import GoldBuildFactory
from scripts.gold.build.loaders import InsertSelectLoader
from scripts.gold.build.validator import GoldObjectValidator
from scripts.gold.objects.object_registry import ObjectRegistry
from scripts.gold.models import (
    ContractConfig,
    DomainConfig,
    GoldConfig,
    PublicationConfig,
    QualityConfig,
    SourcesConfig,
    StorageConfig,
    TransformationConfig,
)


@pytest.fixture
def cursor_provider():
    return Mock(name="cursor_provider")


@pytest.fixture
def discovery_policy_builder():
    return Mock(name="discovery_policy_builder")


@pytest.fixture
def gold_config():
    return GoldConfig(
        contract=ContractConfig(
            name="gold",
            version="2",
        ),
        domain=DomainConfig(
            name="test_domain",
            publication_name="test_publication",
            scope={"scope_type": "department"},
        ),
        storage=StorageConfig(
            schemas={"metadata": "meta"},
            metadata_tables={
                "ingestion_execution": "ingestion_execution",
            },
        ),
        sources=SourcesConfig(
            provider="postgresql",
        ),
        objects={},
        transformations=TransformationConfig(),
        quality=QualityConfig(),
        publication=PublicationConfig(),
    )


def test_factory_registers_standard_loaders(
    cursor_provider,
    discovery_policy_builder,
):
    registry = ObjectRegistry()

    factory = GoldBuildFactory(
        discovery_policy_builder=discovery_policy_builder,
        registry=registry,
        cursor_provider=cursor_provider,
    )

    factory._register_loaders()

    relational = registry.get_loader("relational")
    geometry = registry.get_loader("geometry")

    assert isinstance(relational, InsertSelectLoader)
    assert relational is geometry


def test_factory_injects_gold_object_validator(
    cursor_provider,
    discovery_policy_builder,
):
    registry = ObjectRegistry()

    factory = GoldBuildFactory(
        discovery_policy_builder=discovery_policy_builder,
        registry=registry,
        cursor_provider=cursor_provider,
    )

    factory._register_loaders()

    loader = registry.get_loader("relational")

    assert isinstance(loader._validator, GoldObjectValidator)


def test_factory_preserves_custom_loaders(
    cursor_provider,
    discovery_policy_builder,
):
    registry = ObjectRegistry()

    custom_loader = Mock(name="custom_loader")

    registry.register_loader(
        "geometry",
        custom_loader,
    )

    factory = GoldBuildFactory(
        discovery_policy_builder=discovery_policy_builder,
        registry=registry,
        cursor_provider=cursor_provider,
    )

    factory._register_loaders()

    assert registry.get_loader("geometry") is custom_loader
    assert isinstance(
        registry.get_loader("relational"),
        InsertSelectLoader,
    )


def test_factory_uses_shared_cursor_provider(
    cursor_provider,
    discovery_policy_builder,
    gold_config,
):
    registry = ObjectRegistry()

    factory = GoldBuildFactory(
        discovery_policy_builder=discovery_policy_builder,
        registry=registry,
        cursor_provider=cursor_provider,
    )

    with (
        patch(
            "scripts.gold.build.factory.PostgresSourceRepository"
        ) as repository_class,
        patch(
            "scripts.gold.build.factory.SourceDiscovery"
        ) as discovery_class,
        patch(
            "scripts.gold.build.factory.GoldBuildPlanner"
        ),
        patch(
            "scripts.gold.build.factory.SnapshotLifecycleAdapter"
        ),
        patch(
            "scripts.gold.build.factory.QualityEngineBuild"
        ) as quality_class,
        patch(
            "scripts.gold.build.factory.PostgresAdvisoryBuildLock"
        ),
        patch(
            "scripts.gold.build.factory.GoldBuildEngine"
        ) as engine_class,
    ):
        repository_class.return_value = Mock()
        discovery_class.return_value = Mock()
        engine_class.return_value = Mock()

        factory.create(gold_config)

        loader = registry.get_loader("relational")

        assert loader._cursor_provider is cursor_provider

        quality_class.assert_called_once_with(
            cursor_provider=cursor_provider,
        )

        engine_class.assert_called_once()

        engine_kwargs = engine_class.call_args.kwargs

        assert engine_kwargs["transaction_provider"] is cursor_provider
        assert engine_kwargs["quality_runner"] is quality_class.return_value
