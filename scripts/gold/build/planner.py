
"""Planning contracts and orchestration for generic Gold builds."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from scripts.gold.models import GoldConfig, GoldObjectConfig
from scripts.gold.source.discovery import SourceDiscovery
from scripts.gold.source.discovery_models import (
    SourceDiscoveryPolicy,
    SourceDiscoveryResult,
)
from scripts.gold.source.source_resolver import ResolvedSource


class GoldBuildPlanningError(RuntimeError):
    """Raised when a Gold build plan cannot be prepared."""


@dataclass(frozen=True, slots=True)
class GoldObjectPlan:
    """Resolved execution information for one Gold object."""

    object_config: GoldObjectConfig
    source: ResolvedSource
    source_execution: Mapping[str, Any]

    def __post_init__(self) -> None:
        if not isinstance(self.object_config, GoldObjectConfig):
            raise TypeError(
                "object_config must be a GoldObjectConfig."
            )

        if not isinstance(self.source, ResolvedSource):
            raise TypeError("source must be a ResolvedSource.")

        if self.source_execution is None:
            raise ValueError("source_execution is required.")

        if not self.object_config.name.strip():
            raise ValueError("Gold object name cannot be empty.")

        expected_layer = self.object_config.source.get("layer")

        if expected_layer != self.source.source_layer:
            raise ValueError(
                f"Source layer mismatch for Gold object "
                f"{self.object_config.name!r}."
            )

        if self.source_execution.get("layer_name") != expected_layer:
            raise ValueError(
                f"Source execution mismatch for Gold object "
                f"{self.object_config.name!r}."
            )


@dataclass(frozen=True, slots=True)
class GoldBuildPlan:
    """Immutable logical plan prepared before any snapshot creation."""

    config: GoldConfig
    anchor_execution_id: UUID
    discovery: SourceDiscoveryResult
    objects: tuple[GoldObjectPlan, ...]
    definition_hash: str
    definition_config: Mapping[str, Any]
    source_fingerprint: str

    def __post_init__(self) -> None:
        if not isinstance(self.config, GoldConfig):
            raise TypeError("config must be a GoldConfig.")

        if self.anchor_execution_id is None:
            raise ValueError("anchor_execution_id is required.")

        if not isinstance(self.discovery, SourceDiscoveryResult):
            raise TypeError(
                "discovery must be a SourceDiscoveryResult."
            )

        if not self.objects:
            raise ValueError("A build plan must contain Gold objects.")

        if not self.definition_hash.strip():
            raise ValueError("definition_hash cannot be empty.")

        if not self.source_fingerprint.strip():
            raise ValueError("source_fingerprint cannot be empty.")

        names = [item.object_config.name for item in self.objects]

        if len(names) != len(set(names)):
            raise ValueError("Duplicate Gold objects in build plan.")

        if len(names) != len(self.config.enabled_objects):
            raise ValueError(
                "Build plan does not contain every enabled Gold object."
            )

        expected_names = set(self.config.enabled_objects)
        actual_names = set(names)

        if expected_names != actual_names:
            raise ValueError(
                "Build plan objects do not match enabled Gold objects."
            )

    @property
    def context(self):
        """Return the common source discovery context."""
        return self.discovery.context

    @property
    def executions(self) -> Mapping[str, Mapping[str, Any]]:
        """Return selected Silver executions by source layer."""
        return self.discovery.executions

    @property
    def object_names(self) -> tuple[str, ...]:
        """Return Gold object names in execution order."""
        return tuple(
            item.object_config.name
            for item in self.objects
        )


# Collaborator contracts. Implementations remain outside the planner.

OrderedObjects = Mapping[str, GoldObjectConfig] | Sequence[GoldObjectConfig]

OrderObjects = Callable[
    [
        Mapping[str, GoldObjectConfig],
        Mapping[str, GoldObjectConfig],
    ],
    OrderedObjects,
]

ResolveObjectSource = Callable[
    [GoldConfig, GoldObjectConfig],
    ResolvedSource,
]

BuildDiscoveryPolicy = Callable[
    [GoldConfig, tuple[str, ...]],
    SourceDiscoveryPolicy,
]

CalculateDefinitionIdentity = Callable[
    [GoldConfig],
    tuple[str, Mapping[str, Any]],
]

CalculateSourceFingerprint = Callable[
    [Mapping[str, Mapping[str, Any]]],
    str,
]


class GoldBuildPlanner:
    """Prepare a complete Gold build plan without writing to PostgreSQL."""

    def __init__(
        self,
        *,
        dependency_orderer: OrderObjects,
        source_resolver: ResolveObjectSource,
        source_discovery: SourceDiscovery,
        discovery_policy_builder: BuildDiscoveryPolicy,
        definition_identity_calculator: CalculateDefinitionIdentity,
        source_fingerprint_calculator: CalculateSourceFingerprint,
    ) -> None:
        collaborators = {
            "dependency_orderer": dependency_orderer,
            "source_resolver": source_resolver,
            "source_discovery": source_discovery,
            "discovery_policy_builder": discovery_policy_builder,
            "definition_identity_calculator": (
                definition_identity_calculator
            ),
            "source_fingerprint_calculator": (
                source_fingerprint_calculator
            ),
        }

        for name, collaborator in collaborators.items():
            if collaborator is None or (
                not callable(collaborator)
                and name != "source_discovery"
            ):
                raise ValueError(f"{name} is required.")

        self.dependency_orderer = dependency_orderer
        self.source_resolver = source_resolver
        self.source_discovery = source_discovery
        self.discovery_policy_builder = discovery_policy_builder
        self.definition_identity_calculator = (
            definition_identity_calculator
        )
        self.source_fingerprint_calculator = (
            source_fingerprint_calculator
        )

    def create_plan(
        self,
        config: GoldConfig,
        anchor_execution_id: UUID,
    ) -> GoldBuildPlan:
        """Resolve configuration, dependencies and Silver executions."""

        if not isinstance(config, GoldConfig):
            raise TypeError("config must be a GoldConfig.")

        if anchor_execution_id is None:
            raise ValueError("anchor_execution_id is required.")

        active_objects = config.enabled_objects

        if not active_objects:
            raise GoldBuildPlanningError(
                "No enabled Gold object is configured."
            )

        try:
            ordered_result = self.dependency_orderer(
                active_objects,
                config.objects,
            )

            ordered_objects = self._normalize_ordered_objects(
                ordered_result,
                active_objects,
            )

            self._validate_ordered_objects(
                ordered_objects,
                active_objects,
            )

            required_layers = tuple(
                dict.fromkeys(
                    self._get_source_layer(obj)
                    for obj in ordered_objects
                )
            )

            policy = self.discovery_policy_builder(
                config,
                required_layers,
            )

            if not isinstance(policy, SourceDiscoveryPolicy):
                raise TypeError(
                    "discovery_policy_builder must return "
                    "a SourceDiscoveryPolicy."
                )

            if set(policy.required_layers) != set(required_layers):
                raise ValueError(
                    "Discovery policy layers do not match "
                    "the active Gold object source layers."
                )

            discovery = self.source_discovery.discover(
                anchor_execution_id,
                policy,
            )

            object_plans = []

            for object_config in ordered_objects:
                source_layer = self._get_source_layer(object_config)

                execution = discovery.executions.get(source_layer)

                if execution is None:
                    raise GoldBuildPlanningError(
                        f"No selected Silver execution for "
                        f"Gold object {object_config.name!r}, "
                        f"source layer {source_layer!r}."
                    )

                resolved_source = self.source_resolver(
                    config,
                    object_config,
                )

                if resolved_source.source_layer != source_layer:
                    raise GoldBuildPlanningError(
                        f"Resolved source layer mismatch for "
                        f"Gold object {object_config.name!r}."
                    )

                object_plans.append(
                    GoldObjectPlan(
                        object_config=object_config,
                        source=resolved_source,
                        source_execution=execution,
                    )
                )

            definition_hash, definition_config = (
                self.definition_identity_calculator(config)
            )

            source_fingerprint = (
                self.source_fingerprint_calculator(
                    discovery.executions
                )
            )

            return GoldBuildPlan(
                config=config,
                anchor_execution_id=anchor_execution_id,
                discovery=discovery,
                objects=tuple(object_plans),
                definition_hash=definition_hash,
                definition_config=definition_config,
                source_fingerprint=source_fingerprint,
            )

        except GoldBuildPlanningError:
            raise
        except Exception as exc:
            raise GoldBuildPlanningError(
                f"Unable to prepare Gold build plan: {exc}"
            ) from exc

    @staticmethod
    def _normalize_ordered_objects(
        ordered_result: Any,
        active_objects: Mapping[str, GoldObjectConfig],
    ) -> tuple[GoldObjectConfig, ...]:
        """Normalize dependency ordering without losing object values."""

        if isinstance(ordered_result, Mapping):
            ordered_objects = []

            for key, obj in ordered_result.items():
                if not isinstance(key, str):
                    raise TypeError(
                        "Dependency resolver mapping keys must be strings."
                    )

                if not isinstance(obj, GoldObjectConfig):
                    raise TypeError(
                        "Dependency resolver mapping values must be "
                        "GoldObjectConfig items."
                    )

                if key != obj.name:
                    raise GoldBuildPlanningError(
                        f"Dependency resolver key {key!r} does not match "
                        f"Gold object name {obj.name!r}."
                    )

                ordered_objects.append(obj)

            return tuple(ordered_objects)

        if isinstance(ordered_result, Sequence) and not isinstance(
            ordered_result, (str, bytes)
        ):
            return tuple(ordered_result)

        raise TypeError(
            "Dependency resolver must return a mapping of "
            "GoldObjectConfig items or a sequence of GoldObjectConfig items."
        )

    @staticmethod
    def _get_source_layer(
        object_config: GoldObjectConfig,
    ) -> str:
        source_layer = object_config.source.get("layer")

        if (
            not isinstance(source_layer, str)
            or not source_layer.strip()
        ):
            raise GoldBuildPlanningError(
                f"Missing source layer for Gold object "
                f"{object_config.name!r}."
            )

        return source_layer

    @staticmethod
    def _validate_ordered_objects(
        ordered_objects: Sequence[GoldObjectConfig],
        active_objects: Mapping[str, GoldObjectConfig],
    ) -> None:
        if not ordered_objects:
            raise GoldBuildPlanningError(
                "Dependency resolver returned no Gold objects."
            )

        names = [
            item.name
            for item in ordered_objects
            if isinstance(item, GoldObjectConfig)
        ]

        if len(names) != len(ordered_objects):
            raise TypeError(
                "Dependency resolver must return GoldObjectConfig items."
            )

        if len(names) != len(set(names)):
            raise GoldBuildPlanningError(
                "Dependency resolver returned duplicate Gold objects."
            )

        if set(names) != set(active_objects):
            raise GoldBuildPlanningError(
                "Dependency resolver returned an incomplete or "
                "unexpected set of Gold objects."
            )
