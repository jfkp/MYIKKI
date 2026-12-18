
"""Deterministic identities and fingerprints for the Gold framework."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from typing import Any

from scripts.gold.models import GoldConfig, GoldObjectConfig


class FingerprintError(ValueError):
    """Raised when a Gold definition cannot be fingerprinted."""


def remove_descriptions(value: Any) -> Any:
    """Remove documentation-only description fields recursively."""

    if isinstance(value, Mapping):
        return {
            key: remove_descriptions(item)
            for key, item in value.items()
            if key != "description"
        }

    if isinstance(value, (list, tuple)):
        return [remove_descriptions(item) for item in value]

    return value


def canonical_json(value: Any) -> str:
    """Serialize a value deterministically as JSON."""

    return json.dumps(
        remove_descriptions(value),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        default=str,
    )


def _require_mapping(value: Any, path: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise FingerprintError(
            f"{path} must be a mapping."
        )
    return value

def _find_silver_definition(
    silver_tables: Mapping[str, Any],
    source_layer: str,
) -> Any:
    """Resolve a Silver definition using the SourceResolver convention."""

    if source_layer in silver_tables:
        entry = _require_mapping(
            silver_tables[source_layer],
            f"sources.resolution.silver_tables.{source_layer}",
        )

        if entry.get("source_layer") != source_layer:
            raise FingerprintError(
                f"Inconsistent Silver source layer for {source_layer!r}."
            )

        return dict(entry)

    matches = []

    for key, raw_entry in silver_tables.items():
        entry = _require_mapping(
            raw_entry,
            f"sources.resolution.silver_tables.{key}",
        )

        if entry.get("source_layer") == source_layer:
            matches.append((key, dict(entry)))

    if not matches:
        raise FingerprintError(
            f"No Silver definition found for source layer {source_layer!r}."
        )

    if len(matches) > 1:
        raise FingerprintError(
            f"Ambiguous Silver definitions for source layer {source_layer!r}."
        )

    return matches[0][1]


def _object_definition(
    object_config: GoldObjectConfig,
) -> dict[str, Any]:
    """Build the functional representation of one Gold object."""

    return {
        "name": object_config.name,
        "enabled": object_config.enabled,
        "required": object_config.required,
        "load_order": object_config.load_order,
        "depends_on": list(object_config.depends_on),
        "loader_type": object_config.loader_type,
        "source": dict(object_config.source),
        "target": dict(object_config.target),
        "columns": dict(object_config.columns),
        "business_key": list(object_config.business_key),
        "transformations": list(object_config.transformations),
        "geometry": dict(object_config.geometry),
        "quality": dict(object_config.quality),
        "extensions": dict(object_config.extensions),
    }


def calculate_definition_identity(
    config: GoldConfig,
) -> tuple[str, dict[str, Any]]:
    """Calculate the functional identity of a normalized GoldConfig.

    The identity includes:
    - contract and functional definition versions;
    - domain, publication and scope;
    - Silver and Gold schemas;
    - enabled Gold objects;
    - only Silver definitions used by enabled objects;
    - transformation definitions and geometry policies;
    - BUILD quality rules and rejection policy.

    Documentation-only fields are excluded.
    Database connection settings and technical metadata table names
    are deliberately excluded.
    """

    if not isinstance(config, GoldConfig):
        raise TypeError("config must be a GoldConfig.")

    active_objects = {
        name: object_config
        for name, object_config in config.objects.items()
        if object_config.enabled
    }

    if not active_objects:
        raise FingerprintError(
            "Cannot calculate a Gold definition identity "
            "without enabled Gold objects."
        )

    silver_tables = _require_mapping(
        config.sources.resolution.get("silver_tables"),
        "sources.resolution.silver_tables",
    )

    source_layers: set[str] = set()

    for name, object_config in active_objects.items():
        if not isinstance(object_config, GoldObjectConfig):
            raise FingerprintError(
                f"Gold object {name!r} is not a GoldObjectConfig."
            )

        source = _require_mapping(
            object_config.source,
            f"gold.objects.{name}.source",
        )

        source_layer = source.get("layer")

        if not isinstance(source_layer, str) or not source_layer.strip():
            raise FingerprintError(
                f"Gold object {name!r} has no valid source layer."
            )

        if source_layer not in silver_tables:
            raise FingerprintError(
                f"No Silver definition found for source layer "
                f"{source_layer!r} used by Gold object {name!r}."
            )

        source_layers.add(source_layer)

    silver_definitions = {
    layer: _find_silver_definition(silver_tables, layer)
    for layer in sorted(source_layers)
    }

    schemas = _require_mapping(
        config.storage.schemas,
        "storage.schemas",
    )

    definition_config = {
        "contract": {
            "name": config.contract.name,
            "version": config.contract.version,
            "source_contract_version": (
                config.contract.source_contract_version
            ),
            "definition_version": (
                config.contract.definition_version
            ),
        },
        "domain": {
            "name": config.domain.name,
            "publication_name": config.domain.publication_name,
            "scope": dict(config.domain.scope),
        },
        "storage": {
            "silver_schema": schemas.get("silver"),
            "gold_schema": schemas.get("gold"),
        },
        "sources": {
            "provider": config.sources.provider,
            "dataset_ref": config.sources.resolution.get("dataset_ref"),
            "source_contract": (
                config.sources.resolution.get("source_contract")
            ),
            "reader": config.sources.resolution.get("reader", {}),
            "silver_tables": silver_definitions,
        },
        "gold_objects": {
            name: _object_definition(active_objects[name])
            for name in sorted(active_objects)
        },
        "transformations": {
            "definitions": dict(config.transformations.definitions),
            "geometry_policy": dict(
                config.transformations.geometry_policy
            ),
        },
        "quality": {
            "global_rules": dict(config.quality.global_rules),
            "object_rules": dict(config.quality.object_rules),
            "checks": list(config.quality.checks),
            "rejection_policy": dict(
                config.quality.rejection_policy
            ),
        },
    }

    definition_config = remove_descriptions(definition_config)

    serialized = json.dumps(
        definition_config,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        default=str,
    )

    definition_hash = hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()

    return definition_hash, definition_config


def calculate_source_fingerprint(
    executions: Mapping[str, Mapping[str, Any]],
) -> str:
    """Calculate a stable fingerprint of selected Silver executions.

    execution_id is excluded when dataset_version_id or content_hash
    already provides a stable source identity.
    """

    if not isinstance(executions, Mapping):
        raise TypeError("executions must be a mapping.")

    source_identity = []

    for layer_name, execution in sorted(executions.items()):
        if not isinstance(layer_name, str) or not layer_name.strip():
            raise FingerprintError(
                "Execution layer names must be non-empty strings."
            )

        if not isinstance(execution, Mapping):
            raise FingerprintError(
                f"Execution for layer {layer_name!r} must be a mapping."
            )

        source = {
            "layer": layer_name,
            "source_name": execution.get("source_name"),
            "dataset_version_id": execution.get("dataset_version_id"),
            "content_hash": execution.get("content_hash"),
            "records_read": execution.get("records_read"),
            "records_loaded": execution.get("records_loaded"),
        }

        if (
            not execution.get("dataset_version_id")
            and not execution.get("content_hash")
        ):
            source["execution_id"] = execution.get("execution_id")

        source_identity.append(source)

    serialized = json.dumps(
        source_identity,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        default=str,
    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()
