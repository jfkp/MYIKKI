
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
from scripts.gold.source.source_resolver import (
    ResolvedSource,
    SourceResolutionError,
    resolve_object_source,
    resolve_source_layer,
)


def make_config(
    *,
    silver_tables=None,
    object_source_layer="parcelles",
    object_name="parcelles",
    provider="geojson",
    silver_schema="silver",
    reader=None,
    dataset_ref="cadastre_etalab",
):
    if silver_tables is None:
        silver_tables = {
            "parcelles": {
                "table": "cad_parcelles",
                "source_layer": "parcelles",
                "columns": {
                    "silver_id": {"type": "BIGINT"},
                    "execution_id": {"type": "UUID"},
                    "id": {"type": "VARCHAR(14)"},
                    "geom": {"type": "geometry(Polygon,4326)"},
                },
            }
        }

    if reader is None:
        reader = {
            "adapter": provider,
            "streaming": True,
            "compression": "gzip",
        }

    object_config = GoldObjectConfig(
        name=object_name,
        source={"layer": object_source_layer},
        target={"schema": "gold", "table": object_name},
        columns={"id": {"type": "VARCHAR"}},
    )

    config = GoldConfig(
        contract=ContractConfig(
            name="ingestion",
            version="2.0",
        ),
        domain=DomainConfig(
            name="cadastre",
            publication_name="cadastre_department",
        ),
        storage=StorageConfig(
            schemas={
                "silver": silver_schema,
                "gold": "gold",
                "metadata": "meta",
            },
        ),
        sources=SourcesConfig(
            provider=provider,
            resolution={
                "dataset_ref": dataset_ref,
                "source_contract": "ingestion",
                "reader": reader,
                "silver_tables": silver_tables,
            },
        ),
        objects={
            object_name: object_config,
        },
        transformations=TransformationConfig(),
        quality=QualityConfig(),
        publication=PublicationConfig(),
    )

    return config, object_config


# ---------------------------------------------------------------------
# Standard resolution
# ---------------------------------------------------------------------


def test_resolve_object_source_returns_resolved_source():
    config, object_config = make_config()

    resolved = resolve_object_source(config, object_config)

    assert isinstance(resolved, ResolvedSource)
    assert resolved.provider == "geojson"
    assert resolved.source_layer == "parcelles"
    assert resolved.silver_schema == "silver"
    assert resolved.silver_table == "cad_parcelles"
    assert resolved.qualified_table == "silver.cad_parcelles"
    assert "silver_id" in resolved.columns
    assert resolved.dataset_ref == "cadastre_etalab"
    assert resolved.source_contract == "ingestion"


def test_resolve_source_layer_directly():
    config, _ = make_config()

    resolved = resolve_source_layer(config, "parcelles")

    assert resolved.source_layer == "parcelles"
    assert resolved.silver_table == "cad_parcelles"


def test_resolved_source_preserves_reader_options():
    config, object_config = make_config()

    resolved = resolve_object_source(config, object_config)

    assert resolved.reader_options == {
        "adapter": "geojson",
        "streaming": True,
        "compression": "gzip",
    }


def test_resolved_source_preserves_column_definitions():
    config, object_config = make_config()

    resolved = resolve_object_source(config, object_config)

    assert resolved.columns["id"] == {"type": "VARCHAR(14)"}
    assert resolved.columns["geom"] == {
        "type": "geometry(Polygon,4326)"
    }


def test_resolved_source_uses_configured_silver_schema():
    config, object_config = make_config(
        silver_schema="silver_cadastre",
    )

    resolved = resolve_object_source(config, object_config)

    assert resolved.silver_schema == "silver_cadastre"
    assert resolved.qualified_table == (
        "silver_cadastre.cad_parcelles"
    )


def test_resolved_source_uses_configured_provider():
    config, object_config = make_config(provider="geopackage")

    resolved = resolve_object_source(config, object_config)

    assert resolved.provider == "geopackage"


# ---------------------------------------------------------------------
# Logical layer mapping
# ---------------------------------------------------------------------


def test_resolve_source_when_table_key_differs_from_source_layer():
    tables = {
        "parcelles_table": {
            "table": "cad_parcelles",
            "source_layer": "parcelles",
            "columns": {
                "silver_id": {"type": "BIGINT"},
            },
        }
    }

    config, _ = make_config(silver_tables=tables)

    resolved = resolve_source_layer(config, "parcelles")

    assert resolved.silver_table == "cad_parcelles"
    assert resolved.source_layer == "parcelles"


def test_logical_key_is_preferred_over_other_entries():
    tables = {
        "parcelles": {
            "table": "cad_parcelles",
            "source_layer": "parcelles",
            "columns": {"id": {"type": "VARCHAR"}},
        },
        "another_layer": {
            "table": "cad_parcelles_archive",
            "source_layer": "archive",
            "columns": {"id": {"type": "VARCHAR"}},
        },
    }

    config, _ = make_config(silver_tables=tables)

    resolved = resolve_source_layer(config, "parcelles")

    assert resolved.silver_table == "cad_parcelles"


def test_multiple_source_layer_matches_are_rejected():
    tables = {
        "parcelles_a": {
            "table": "cad_parcelles_a",
            "source_layer": "parcelles",
            "columns": {"id": {"type": "VARCHAR"}},
        },
        "parcelles_b": {
            "table": "cad_parcelles_b",
            "source_layer": "parcelles",
            "columns": {"id": {"type": "VARCHAR"}},
        },
    }

    config, _ = make_config(silver_tables=tables)

    with pytest.raises(
        SourceResolutionError,
        match="Résolution ambiguë",
    ):
        resolve_source_layer(config, "parcelles")


def test_logical_key_and_source_layer_inconsistency_is_rejected():
    tables = {
        "parcelles": {
            "table": "cad_parcelles",
            "source_layer": "communes",
            "columns": {"id": {"type": "VARCHAR"}},
        }
    }

    config, _ = make_config(silver_tables=tables)

    with pytest.raises(
        SourceResolutionError,
        match="Incohérence de source",
    ):
        resolve_source_layer(config, "parcelles")


# ---------------------------------------------------------------------
# Missing or invalid source declarations
# ---------------------------------------------------------------------


def test_unknown_source_layer_is_rejected():
    config, _ = make_config()

    with pytest.raises(
        SourceResolutionError,
        match="Aucune table Silver",
    ):
        resolve_source_layer(config, "unknown_layer")


def test_empty_source_layer_is_rejected():
    config, _ = make_config()

    with pytest.raises(
        SourceResolutionError,
        match="source_layer doit être une chaîne non vide",
    ):
        resolve_source_layer(config, "")


def test_missing_source_layer_on_object_is_rejected():
    config, object_config = make_config(
        object_source_layer=None,
    )

    with pytest.raises(
        SourceResolutionError,
        match="source.layer doit être une chaîne non vide",
    ):
        resolve_object_source(config, object_config)


def test_object_name_is_not_used_to_infer_source_layer():
    config, object_config = make_config(
        object_name="parcelles",
        object_source_layer=None,
    )

    with pytest.raises(SourceResolutionError):
        resolve_object_source(config, object_config)


def test_object_not_declared_in_gold_config_is_rejected():
    config, _ = make_config()

    unknown_object = GoldObjectConfig(
        name="unknown",
        source={"layer": "parcelles"},
    )

    with pytest.raises(
        SourceResolutionError,
        match="absent de la configuration",
    ):
        resolve_object_source(config, unknown_object)


def test_different_object_definition_is_rejected():
    config, object_config = make_config()

    altered_object = GoldObjectConfig(
        name=object_config.name,
        source={"layer": "communes"},
        target=object_config.target,
        columns=object_config.columns,
    )

    with pytest.raises(
        SourceResolutionError,
        match="ne correspond pas",
    ):
        resolve_object_source(config, altered_object)


# ---------------------------------------------------------------------
# Physical table and columns validation
# ---------------------------------------------------------------------


def test_missing_physical_table_name_is_rejected():
    tables = {
        "parcelles": {
            "source_layer": "parcelles",
            "columns": {"id": {"type": "VARCHAR"}},
        }
    }

    config, _ = make_config(silver_tables=tables)

    with pytest.raises(
        SourceResolutionError,
        match="silver.tables.parcelles.table",
    ):
        resolve_source_layer(config, "parcelles")


def test_empty_columns_are_rejected():
    tables = {
        "parcelles": {
            "table": "cad_parcelles",
            "source_layer": "parcelles",
            "columns": {},
        }
    }

    config, _ = make_config(silver_tables=tables)

    with pytest.raises(
        SourceResolutionError,
        match="Aucune colonne déclarée",
    ):
        resolve_source_layer(config, "parcelles")


def test_invalid_columns_mapping_is_rejected():
    tables = {
        "parcelles": {
            "table": "cad_parcelles",
            "source_layer": "parcelles",
            "columns": ["id", "geom"],
        }
    }

    config, _ = make_config(silver_tables=tables)

    with pytest.raises(
        SourceResolutionError,
        match="columns doit être un mapping",
    ):
        resolve_source_layer(config, "parcelles")


def test_missing_silver_schema_is_rejected():
    config, object_config = make_config(silver_schema=None)

    with pytest.raises(
        SourceResolutionError,
        match="target.silver_schema",
    ):
        resolve_object_source(config, object_config)


def test_invalid_reader_configuration_is_rejected():
    config, _ = make_config(reader=None)
    config.sources.resolution["reader"] = None

    with pytest.raises(
        SourceResolutionError,
        match="silver.reader doit être un mapping",
    ):
        resolve_source_layer(config, "parcelles")


def test_invalid_silver_tables_configuration_is_rejected():
    config, _ = make_config()
    config.sources.resolution["silver_tables"] = None

    with pytest.raises(
        SourceResolutionError,
        match="silver.tables doit être un mapping",
    ):
        resolve_source_layer(config, "parcelles")


# ---------------------------------------------------------------------
# Argument validation
# ---------------------------------------------------------------------


def test_invalid_gold_config_argument_is_rejected():
    _, object_config = make_config()

    with pytest.raises(
        SourceResolutionError,
        match="GoldConfig",
    ):
        resolve_object_source({}, object_config)


def test_invalid_object_config_argument_is_rejected():
    config, _ = make_config()

    with pytest.raises(
        SourceResolutionError,
        match="GoldObjectConfig",
    ):
        resolve_object_source(config, {})


def test_resolve_source_layer_rejects_non_string_layer():
    config, _ = make_config()

    with pytest.raises(
        SourceResolutionError,
        match="source_layer doit être une chaîne non vide",
    ):
        resolve_source_layer(config, 123)


def test_dataset_ref_can_be_absent():
    config, _ = make_config(dataset_ref=None)

    resolved = resolve_source_layer(config, "parcelles")

    assert resolved.dataset_ref is None
