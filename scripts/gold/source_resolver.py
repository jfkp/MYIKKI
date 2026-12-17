
"""Resolution of Silver sources for the Gold engine.

This module resolves source declarations from normalized Gold configuration.
It does not connect to a database, execute SQL or read source records.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from scripts.gold.models import GoldConfig, GoldObjectConfig


class SourceResolutionError(ValueError):
    """Raised when a Gold object source cannot be resolved."""


@dataclass(frozen=True, slots=True)
class ResolvedSource:
    """Normalized description of a Silver source."""

    provider: str
    source_layer: str
    silver_schema: str
    silver_table: str
    columns: Mapping[str, Any]
    reader_options: Mapping[str, Any]
    dataset_ref: str | None = None
    source_contract: Any = None

    @property
    def qualified_table(self) -> str:
        """Return the qualified Silver table name.

        This is a descriptive value, not an SQL-escaped identifier.
        """
        return f"{self.silver_schema}.{self.silver_table}"


def _require_mapping(value: Any, path: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise SourceResolutionError(
            f"{path} doit être un mapping."
        )
    return value


def _require_string(value: Any, path: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise SourceResolutionError(
            f"{path} doit être une chaîne non vide."
        )

    # Do not silently normalize physical identifiers.
    if value != value.strip():
        raise SourceResolutionError(
            f"{path} contient des espaces en début ou fin : {value!r}."
        )

    return value


def _get_source_layer(object_config: GoldObjectConfig) -> str:
    source = _require_mapping(
        object_config.source,
        f"gold.objects.{object_config.name}.source",
    )

    return _require_string(
        source.get("layer"),
        f"gold.objects.{object_config.name}.source.layer",
    )


def _get_silver_schema(config: GoldConfig) -> str:
    schemas = _require_mapping(
        config.storage.schemas,
        "target.schemas",
    )

    return _require_string(
        schemas.get("silver"),
        "target.silver_schema",
    )


def _get_reader_options(config: GoldConfig) -> Mapping[str, Any]:
    resolution = _require_mapping(
        config.sources.resolution,
        "sources.resolution",
    )

    reader = _require_mapping(
        resolution.get("reader"),
        "silver.reader",
    )

    return dict(reader)


def _find_silver_table(
    silver_tables: Mapping[str, Any],
    source_layer: str,
) -> tuple[str, Mapping[str, Any]]:
    """Find one Silver table matching a logical source layer.

    The logical mapping key is preferred. If it does not match, the
    source_layer property is used as a fallback.

    Multiple matches are rejected to prevent ambiguous resolution.
    """
    if source_layer in silver_tables:
        entry = _require_mapping(
            silver_tables[source_layer],
            f"silver.tables.{source_layer}",
        )

        declared_layer = _require_string(
            entry.get("source_layer"),
            f"silver.tables.{source_layer}.source_layer",
        )

        if declared_layer != source_layer:
            raise SourceResolutionError(
                f"Incohérence de source : la clé Silver "
                f"{source_layer!r} déclare source_layer="
                f"{declared_layer!r}."
            )

        return source_layer, entry

    matches: list[tuple[str, Mapping[str, Any]]] = []

    for table_key, raw_entry in silver_tables.items():
        entry = _require_mapping(
            raw_entry,
            f"silver.tables.{table_key}",
        )

        declared_layer = entry.get("source_layer")

        if declared_layer == source_layer:
            matches.append((table_key, entry))

    if not matches:
        raise SourceResolutionError(
            f"Aucune table Silver ne correspond à la couche "
            f"source {source_layer!r}."
        )

    if len(matches) > 1:
        keys = sorted(key for key, _ in matches)
        raise SourceResolutionError(
            f"Résolution ambiguë pour la couche {source_layer!r} : "
            f"plusieurs tables Silver correspondent : {keys!r}."
        )

    return matches[0]


def resolve_source_layer(
    config: GoldConfig,
    source_layer: str,
) -> ResolvedSource:
    """Resolve a logical Silver layer from a normalized Gold config."""
    source_layer = _require_string(
        source_layer,
        "source_layer",
    )

    resolution = _require_mapping(
        config.sources.resolution,
        "sources.resolution",
    )

    silver_tables = _require_mapping(
        resolution.get("silver_tables"),
        "silver.tables",
    )

    if not silver_tables:
        raise SourceResolutionError(
            "Aucune table Silver n'est déclarée dans la configuration."
        )

    table_key, table_config = _find_silver_table(
        silver_tables,
        source_layer,
    )

    silver_table = _require_string(
        table_config.get("table"),
        f"silver.tables.{table_key}.table",
    )

    columns = _require_mapping(
        table_config.get("columns"),
        f"silver.tables.{table_key}.columns",
    )

    if not columns:
        raise SourceResolutionError(
            f"Aucune colonne déclarée pour la table Silver "
            f"{table_key!r}."
        )

    provider = _require_string(
        config.sources.provider,
        "silver.reader.adapter",
    )

    silver_schema = _get_silver_schema(config)
    reader_options = _get_reader_options(config)

    dataset_ref = resolution.get("dataset_ref")
    if dataset_ref is not None:
        dataset_ref = _require_string(
            dataset_ref,
            "dataset_ref",
        )

    return ResolvedSource(
        provider=provider,
        source_layer=source_layer,
        silver_schema=silver_schema,
        silver_table=silver_table,
        columns=dict(columns),
        reader_options=dict(reader_options),
        dataset_ref=dataset_ref,
        source_contract=resolution.get("source_contract"),
    )


def resolve_object_source(
    gold_config: GoldConfig,
    object_config: GoldObjectConfig,
) -> ResolvedSource:
    """Resolve the Silver source declared by a Gold object.

    The object source layer is explicit. No source is inferred from the
    Gold object name or target table name.
    """
    if not isinstance(gold_config, GoldConfig):
        raise SourceResolutionError(
            "gold_config doit être une instance de GoldConfig."
        )

    if not isinstance(object_config, GoldObjectConfig):
        raise SourceResolutionError(
            "object_config doit être une instance de GoldObjectConfig."
        )

    configured_object = gold_config.objects.get(object_config.name)

    if configured_object is None:
        raise SourceResolutionError(
            f"Objet Gold {object_config.name!r} absent de la configuration."
        )

    if configured_object != object_config:
        raise SourceResolutionError(
            f"L'objet Gold {object_config.name!r} fourni ne correspond "
            "pas à sa définition dans GoldConfig."
        )

    source_layer = _get_source_layer(object_config)

    return resolve_source_layer(
        gold_config,
        source_layer,
    )
