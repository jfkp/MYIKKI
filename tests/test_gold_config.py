
from __future__ import annotations

from copy import deepcopy

import pytest
import yaml

from scripts.gold.config import (
    GoldConfigError,
    load_gold_config,
    normalize_gold_config,
)


def make_contract(
    *,
    domain: str = "cadastre",
    adapter: str = "geojson",
    loader_generation: str = "bundle_v2",
) -> dict:
    return {
        "contract": {
            "name": "ingestion",
            "version": "2.0",
        },
        "dataset_ref": f"{domain}_dataset",
        "metadata": {
            "schema": "meta",
            "ingestion_execution_table": "ingestion_execution",
            "snapshot_tables": {
                "snapshot": "meta.gold_snapshot",
                "source": "meta.gold_snapshot_source",
                "object": "meta.gold_snapshot_object",
                "control": "meta.gold_snapshot_control",
            },
            "ownership": "shared_common_metadata",
            "source_contract": f"config/{domain}/dataset.yaml",
        },
        "silver": {
            "batch_size": 1000,
            "reader": {
                "adapter": adapter,
                "streaming": True,
            },
            "tables": {
                "parcelles": {
                    "table": "cad_parcelles",
                    "source_layer": "parcelles",
                }
            },
        },
        "gold": {
            "geometry_policy": {
                "normalization": "normalize_polygonal_geometry",
                "repair_invalid_geometries": True,
                "preserve_silver_unchanged": True,
            },
            "objects": {
                "parcelles": {
                    "enabled": True,
                    "source_layer": "parcelles",
                    "loader": "geometry",
                    "load_order": 10,
                    "depends_on": [],
                    "table": "cad_parcelle",
                    "columns": {
                        "snapshot_id": {
                            "type": "UUID",
                            "nullable": False,
                            "source": "snapshot_id",
                        },
                        "id": {
                            "type": "VARCHAR",
                            "nullable": False,
                            "source": "silver.id",
                        },
                        "geom": {
                            "type": "geometry(MultiPolygon,4326)",
                            "nullable": False,
                            "source": "silver.geom",
                            "transformation": "normalize_polygonal_geometry",
                        },
                    },
                    "constraints": {
                        "primary_key": [["snapshot_id", "id"]],
                    },
                    "indexes": [
                        {"columns": ["geom"], "type": "gist"},
                    ],
                },
                "objet_desactive": {
                    "enabled": False,
                    "source_layer": "objet_desactive",
                    "table": "cad_objet_desactive",
                    "columns": {
                        "id": {
                            "type": "VARCHAR",
                            "source": "silver.id",
                        },
                    },
                },
            },
        },
        "loading": {
            "strategy": "truncate_reload",
            "transactional": True,
            "mode": "full_snapshot",
        },
        "publication": {
            "enabled": True,
            "snapshot": {
                "enabled": True,
                "metadata_table": "meta.gold_snapshot",
                "initial_status": "BUILDING",
                "ready_status": "READY",
                "published_status": "ACTIVE",
                "retired_status": "RETIRED",
                "failed_status": "FAILED",
                "retain_active_snapshot": True,
                "activation_strategy": "atomic_pointer_switch",
                "require_all_enabled_objects": True,
                "definition_version": "test-v1",
            },
        },
        "target": {
            "silver_schema": "silver",
            "gold_schema": "gold",
            "metadata_schema": "meta",
            "database": {"type": "postgresql"},
            "domain": {
                "name": domain,
                "publication_name": f"{domain}_department",
                "scope_type": "department",
            },
        },
        "transformations": {
            "definitions": {},
            "geometry_policy": {
                "preserve_silver_unchanged": True,
            },
        },
        "quality": {
            "checks": [],
            "validation": {
                "silver": {
                    "validate_crs": True,
                },
                "gold": {
                    "require_all_enabled_objects": True,
                    "validate_snapshot_completeness": True,
                },
            },
        },
        "compatibility": {
            "loader_generation": loader_generation,
        },
    }


def test_normalize_contract_identity():
    config = normalize_gold_config(make_contract())

    assert config.contract.name == "ingestion"
    assert config.contract.version == "2.0"
    assert config.contract.loader_generation == "bundle_v2"
    assert config.contract.definition_version == "test-v1"


def test_normalize_domain_and_scope():
    config = normalize_gold_config(make_contract())

    assert config.domain.name == "cadastre"
    assert config.domain.publication_name == "cadastre_department"
    assert config.domain.scope["scope_type"] == "department"


def test_normalize_storage():
    config = normalize_gold_config(make_contract())

    assert config.storage.schemas == {
        "silver": "silver",
        "gold": "gold",
        "metadata": "meta",
    }
    assert (
        config.storage.metadata_tables["snapshot"]
        == "meta.gold_snapshot"
    )
    assert (
        config.storage.metadata_tables["ingestion_execution"]
        == "ingestion_execution"
    )


@pytest.mark.parametrize(
    ("adapter", "expected"),
    [
        ("geojson", "geojson"),
        ("geopackage", "geopackage"),
    ],
)
def test_normalize_source_provider(adapter, expected):
    config = normalize_gold_config(
        make_contract(adapter=adapter)
    )

    assert config.sources.provider == expected
    assert config.sources.resolution["dataset_ref"] == "cadastre_dataset"


def test_normalize_gold_objects():
    config = normalize_gold_config(make_contract())

    parcelles = config.get_object("parcelles")

    assert parcelles.name == "parcelles"
    assert parcelles.enabled is True
    assert parcelles.required is True
    assert parcelles.load_order == 10
    assert parcelles.loader_type == "geometry"
    assert parcelles.source["layer"] == "parcelles"
    assert parcelles.target == {
        "schema": "gold",
        "table": "cad_parcelle",
    }


def test_disabled_object_is_not_required():
    config = normalize_gold_config(make_contract())

    obj = config.get_object("objet_desactive")

    assert obj.enabled is False
    assert obj.required is False
    assert "objet_desactive" not in config.enabled_objects
    assert "objet_desactive" not in config.required_objects


def test_geometry_column_and_transformation_are_extracted():
    config = normalize_gold_config(make_contract())

    obj = config.get_object("parcelles")

    assert "geom" in obj.geometry["columns"]
    assert obj.transformations == (
        "normalize_polygonal_geometry",
    )


def test_unknown_object_properties_are_preserved():
    raw = make_contract()
    raw["gold"]["objects"]["parcelles"]["business_key"] = ["id"]
    raw["gold"]["objects"]["parcelles"]["custom_extension"] = {
        "strategy": "specific",
    }

    config = normalize_gold_config(raw)
    obj = config.get_object("parcelles")

    assert obj.business_key == ("id",)
    assert obj.extensions["custom_extension"] == {
        "strategy": "specific",
    }
    assert obj.raw["constraints"]["primary_key"] == [
        ["snapshot_id", "id"]
    ]


def test_geometry_policies_are_preserved_separately():
    config = normalize_gold_config(make_contract())

    assert (
        config.transformations.geometry_policy["gold"]["normalization"]
        == "normalize_polygonal_geometry"
    )
    assert (
        config.transformations.geometry_policy[
            "transformations"
        ]["preserve_silver_unchanged"]
        is True
    )


def test_quality_validation_is_preserved():
    config = normalize_gold_config(make_contract())

    assert config.quality.global_rules["silver"]["validate_crs"]
    assert config.quality.global_rules["gold"][
        "require_all_enabled_objects"
    ]


def test_raw_root_is_preserved():
    raw = make_contract()
    config = normalize_gold_config(raw)

    assert config.raw == raw


def test_reject_unsupported_contract_version():
    raw = make_contract()
    raw["contract"]["version"] = "1.0"

    with pytest.raises(GoldConfigError, match="Version"):
        normalize_gold_config(raw)


def test_reject_missing_gold_objects():
    raw = make_contract()
    raw["gold"]["objects"] = {}

    with pytest.raises(GoldConfigError, match="ne peut pas être vide"):
        normalize_gold_config(raw)


def test_reject_missing_source_layer():
    raw = make_contract()
    del raw["gold"]["objects"]["parcelles"]["source_layer"]

    with pytest.raises(GoldConfigError, match="source_layer"):
        normalize_gold_config(raw)


def test_reject_configuration_only_draft_for_execution(tmp_path):
    raw = make_contract(
        domain="bdtopo",
        adapter="geopackage",
        loader_generation="configuration_only_draft",
    )
    path = tmp_path / "ingestion.yaml"
    path.write_text(
        yaml.safe_dump(raw, sort_keys=False),
        encoding="utf-8",
    )

    # Le contrat reste lisible pour analyse.
    config = load_gold_config(path)
    assert config.domain.name == "bdtopo"

    # Mais il est refusé pour une exécution réelle.
    with pytest.raises(
        GoldConfigError,
        match="configuration_only_draft",
    ):
        load_gold_config(path, require_executable=True)


def test_bundle_v2_is_accepted_for_execution(tmp_path):
    raw = make_contract(loader_generation="bundle_v2")
    path = tmp_path / "ingestion.yaml"
    path.write_text(
        yaml.safe_dump(raw, sort_keys=False),
        encoding="utf-8",
    )

    config = load_gold_config(path, require_executable=True)

    assert config.contract.loader_generation == "bundle_v2"


def test_unknown_loader_generation_is_rejected_for_execution(tmp_path):
    raw = make_contract(loader_generation="legacy")
    path = tmp_path / "ingestion.yaml"
    path.write_text(
        yaml.safe_dump(raw, sort_keys=False),
        encoding="utf-8",
    )

    with pytest.raises(GoldConfigError, match="non autorisée"):
        load_gold_config(path, require_executable=True)


def test_missing_file_is_rejected(tmp_path):
    with pytest.raises(GoldConfigError, match="introuvable"):
        load_gold_config(tmp_path / "missing.yaml")
