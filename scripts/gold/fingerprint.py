
from __future__ import annotations

import hashlib
import json
from typing import Any


def remove_descriptions(value: Any) -> Any:
    """
    Supprime récursivement les champs description.

    Les modifications purement documentaires ne doivent pas
    déclencher une nouvelle construction Gold.
    """
    if isinstance(value, dict):
        return {
            key: remove_descriptions(item)
            for key, item in value.items()
            if key != "description"
        }

    if isinstance(value, list):
        return [remove_descriptions(item) for item in value]

    return value


def canonical_json(value: Any) -> str:
    """
    Sérialisation JSON déterministe pour le calcul des empreintes.
    """
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        default=str,
    )


def calculate_definition_identity(
    settings: dict[str, Any],
) -> tuple[str, dict[str, Any]]:
    """
    Calcule l'identité de la définition Gold.

    Inclut :
    - la version fonctionnelle ;
    - le domaine ;
    - la publication ;
    - le type de périmètre ;
    - la stratégie de chargement ;
    - les schémas Silver et Gold ;
    - les objets Gold activés ;
    - les définitions Silver utilisées.

    Contrat actuel : settings utilise encore gold_tables.
    """
    active_objects = {
        key: value
        for key, value in settings["gold_tables"].items()
        if value.get("enabled", True)
    }

    source_layers = sorted({
        object_config["source_layer"]
        for object_config in active_objects.values()
    })

    silver_definitions = {
        layer: settings["silver_tables"][layer]
        for layer in source_layers
    }

    definition_config = {
        "definition_version": settings["definition_version"],
        "domain_name": settings["domain_name"],
        "publication_name": settings["publication_name"],
        "scope_type": settings["scope_type"],
        "loading_strategy": settings["loading_strategy"],
        "silver_schema": settings["silver_schema"],
        "gold_schema": settings["gold_schema"],
        "silver_sources": silver_definitions,
        "gold_objects": active_objects,
    }

    definition_config = remove_descriptions(definition_config)

    serialized = canonical_json(definition_config)

    definition_hash = hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()

    return definition_hash, definition_config


def calculate_source_fingerprint(
    executions: dict[str, dict[str, Any]],
) -> str:
    """
    Calcule une empreinte stable des sources Silver utilisées.

    L'execution_id est exclu lorsque dataset_version_id
    ou content_hash fournit déjà une identité stable.
    """
    source_identity = []

    for layer_name, execution in sorted(executions.items()):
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

    serialized = canonical_json(source_identity)

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()
