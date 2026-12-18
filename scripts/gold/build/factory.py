
"""Composition root for the generic Gold BUILD engine."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from scripts.common.database import get_cursor
from scripts.gold.build.engine import GoldBuildEngine
from scripts.gold.build.loaders import InsertSelectLoader
from scripts.gold.build.lock import PostgresAdvisoryBuildLock
from scripts.gold.build.planner import GoldBuildPlanner
from scripts.gold.build.snapshot_lifecycle import SnapshotLifecycleAdapter
from scripts.gold.build.validator import GoldObjectValidator
from scripts.gold.objects.dependency import order_gold_objects
from scripts.gold.objects.object_registry import ObjectRegistry
from scripts.gold.quality.engine import QualityEngineBuild
from scripts.gold.source.discovery import SourceDiscovery
from scripts.gold.source.fingerprint import (
    calculate_definition_identity,
    calculate_source_fingerprint,
)
from scripts.gold.source.repository import (
    PostgresSourceRepository,
    SourceRepositoryConfig,
)
from scripts.gold.source.source_resolver import resolve_object_source
from scripts.gold.sql.generator import (
    geometry_normalization_expression,
    geometry_was_repaired_expression,
    source_geometry_validity_reason_expression,
)


class ObjectRegistryLoaderResolver:
    """Resolve the loader declared by a Gold object."""

    def __init__(self, registry: ObjectRegistry) -> None:
        if not isinstance(registry, ObjectRegistry):
            raise TypeError("registry must be an ObjectRegistry.")

        self._registry = registry

    def resolve(self, object_config: Any) -> Any:
        return self._registry.get_loader_for_object(object_config)


DiscoveryPolicyBuilder = Callable[
    [Any, tuple[str, ...]],
    Any,
]


class GoldBuildFactory:
    """Assemble the domain-independent Gold BUILD engine."""

    def __init__(
        self,
        *,
        discovery_policy_builder: DiscoveryPolicyBuilder,
        registry: ObjectRegistry | None = None,
        connection_factory: Callable[[], Any] | None = None,
        cursor_provider: Callable[..., Any] = get_cursor,
        register_standard_loaders: bool = True,
    ) -> None:
        if not callable(discovery_policy_builder):
            raise TypeError(
                "discovery_policy_builder must be callable."
            )

        if not callable(cursor_provider):
            raise TypeError(
                "cursor_provider must be callable."
            )

        if (
            connection_factory is not None
            and not callable(connection_factory)
        ):
            raise TypeError(
                "connection_factory must be callable."
            )

        if not isinstance(register_standard_loaders, bool):
            raise TypeError(
                "register_standard_loaders must be a bool."
            )

        self._discovery_policy_builder = discovery_policy_builder
        self._registry = (
            registry
            if registry is not None
            else ObjectRegistry()
        )
        self._connection_factory = connection_factory
        self._cursor_provider = cursor_provider
        self._register_standard_loaders = register_standard_loaders

    @property
    def registry(self) -> ObjectRegistry:
        """Expose the registry for explicit transformation/extension registration."""
        return self._registry

    def create(self, config: Any) -> GoldBuildEngine:
        """Build and return a configured GoldBuildEngine."""

        self._validate_config(config)

        repository_config = self._build_repository_config(config)

        repository = PostgresSourceRepository(
            config=repository_config,
            connection_factory=self._connection_factory,
        )

        source_discovery = SourceDiscovery(
            repository=repository,
        )

        planner = GoldBuildPlanner(
            dependency_orderer=order_gold_objects,
            source_resolver=resolve_object_source,
            source_discovery=source_discovery,
            discovery_policy_builder=self._discovery_policy_builder,
            definition_identity_calculator=calculate_definition_identity,
            source_fingerprint_calculator=calculate_source_fingerprint,
        )

        # Les transformations SQL standard sont toujours enregistrées.
        self._register_standard_transformations()

        # Les loaders standard restent conditionnés par le paramètre existant.
        if self._register_standard_loaders:
            self._register_loaders()

        loader_resolver = ObjectRegistryLoaderResolver(
            self._registry,
        )

        snapshot_lifecycle = SnapshotLifecycleAdapter()

        quality_runner = QualityEngineBuild(
            cursor_provider=self._cursor_provider,
        )

        build_lock = PostgresAdvisoryBuildLock(
            connection_factory=self._connection_factory,
        )

        return GoldBuildEngine(
            planner=planner,
            loader_resolver=loader_resolver,
            transaction_provider=self._cursor_provider,
            snapshot_lifecycle=snapshot_lifecycle,
            quality_runner=quality_runner,
            build_lock=build_lock,
        )

    def _register_standard_transformations(self) -> None:
        """Register reusable SQL transformations."""

        transformations = {
            "normalize_polygonal_geometry": (
                geometry_normalization_expression
            ),
            "geometry_was_repaired": (
                geometry_was_repaired_expression
            ),
            "source_geometry_validity_reason": (
                source_geometry_validity_reason_expression
            ),
        }

        for name, expression_factory in transformations.items():
            if not self._registry.has_transformation(name):
                self._registry.register_transformation(
                    name,
                    expression_factory(),
                )

    def _register_loaders(self) -> None:
        """Register the standard INSERT ... SELECT loader strategies."""

        loader = InsertSelectLoader(
            cursor_provider=self._cursor_provider,
            registry=self._registry,
            validator=GoldObjectValidator(),
        )

        for loader_type in ("relational", "geometry"):
            if not self._registry.has_loader(loader_type):
                self._registry.register_loader(
                    loader_type,
                    loader,
                )

    @staticmethod
    def _validate_config(config: Any) -> None:
        from scripts.gold.models import GoldConfig

        if not isinstance(config, GoldConfig):
            raise TypeError(
                "config must be a GoldConfig."
            )

        if not config.storage.schemas.get("metadata"):
            raise ValueError(
                "Gold configuration must declare storage.schemas.metadata."
            )

        if not config.storage.metadata_tables.get("ingestion_execution"):
            raise ValueError(
                "Gold configuration must declare the ingestion_execution table."
            )

    @staticmethod
    def _build_repository_config(
        config: Any,
    ) -> SourceRepositoryConfig:
        metadata_schema = config.storage.schemas["metadata"]
        metadata_tables = config.storage.metadata_tables

        return SourceRepositoryConfig(
            schema=metadata_schema,
            execution_table=metadata_tables["ingestion_execution"],
            acquisition_dataset_table=metadata_tables.get(
                "acquisition_dataset",
                "acquisition_dataset",
            ),
            acquisition_table=metadata_tables.get(
                "acquisition",
                "acquisition",
            ),
            dataset_version_table=metadata_tables.get(
                "dataset_version",
                "dataset_version",
            ),
        )
