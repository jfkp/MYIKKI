from copy import deepcopy
from pathlib import Path

import pytest
import yaml

from scripts.common.config_bundle import ConfigBundle, ConfigBundleError, load_config_bundle


@pytest.fixture
def configs():
    dataset = {
        "contract": {"name": "dataset", "version": "2.0"},
        "dataset": {
            "id": "cadastre_etalab",
            "domain": "cadastre",
            "name": "Cadastre Etalab",
            "provider": {"name": "Etalab", "source_name": "cadastre_etalab"},
            "product": {"name": "Plan cadastral informatisé"},
            "source_model": {
                "container": "files",
                "files": {"cadastre_geojson": {"format": "geojson"}},
            },
            "layers": {
                "parcelles": {
                    "file_ref": "cadastre_geojson",
                    "geometry": {"type": "Polygon", "crs": "EPSG:4326"},
                    "properties": {"id": {"type": "string"}},
                },
                "batiments": {
                    "file_ref": "cadastre_geojson",
                    "geometry": {"type": "Polygon", "crs": "EPSG:4326"},
                    "properties": {"id": {"type": "string"}},
                }
            },
        },
        "relationships": {"references": []},
    }
    acquisition = {
        "contract": {"name": "acquisition", "version": "2.0"},
        "dataset_ref": "cadastre_etalab",
        "source": {"type": "http", "endpoint": "https://example.test/data"},
        "selection": {
            "vintage": "2026-09-01",
            "scope": {"type": "department", "codes": ["34"]},
            "layers": ["parcelles"],
        },
        "distribution": {"package_format": "gzip", "extract": True},
        "execution": {"timeout_seconds": 60, "retries": 2, "chunk_size_bytes": 1048576},
        "storage": {
            "bronze_root": "data/bronze",
            "object_store": "objects",
            "manifest_path": "manifest.json",
        },
    }
    ingestion = {
        "contract": {"name": "ingestion", "version": "2.0"},
        "dataset_ref": "cadastre_etalab",
        "target": {
            "silver_schema": "silver",
            "gold_schema": "gold",
            "metadata_schema": "meta",
        },
        "silver": {
            "tables": {
                "cad_parcelle": {
                    "source_layer": "parcelles",
                    "table": "cad_parcelle",
                }
            }
        },
        "gold": {"objects": {"parcelle": {"type": "table"}}},
        "transformations": {"definitions": {}},
        "quality": {"checks": []},
        "loading": {"strategy": "truncate_reload"},
        "publication": {"enabled": True, "snapshot_table": "gold_snapshot", "status_column": "status"},
        "metadata": {"schema": "meta"},
    }
    return dataset, acquisition, ingestion


def test_builds_bundle_from_mappings(configs):
    bundle = ConfigBundle.from_mappings(
        dataset_config=configs[0], acquisition_config=configs[1], ingestion_config=configs[2]
    )
    assert bundle.dataset_id == "cadastre_etalab"
    assert bundle.domain == "cadastre"
    assert bundle.selected_layers == ("parcelles",)


def test_to_dict_returns_three_contracts(configs):
    bundle = ConfigBundle.from_mappings(
        dataset_config=configs[0], acquisition_config=configs[1], ingestion_config=configs[2]
    )
    assert set(bundle.to_dict()) == {"dataset", "acquisition", "ingestion"}


def test_to_dict_is_defensive(configs):
    bundle = ConfigBundle.from_mappings(
        dataset_config=configs[0], acquisition_config=configs[1], ingestion_config=configs[2]
    )
    result = bundle.to_dict()
    result["dataset"]["dataset"]["id"] = "changed"
    assert bundle.dataset_id == "cadastre_etalab"


def test_rejects_acquisition_dataset_ref_mismatch(configs):
    configs[1]["dataset_ref"] = "other"
    with pytest.raises(ConfigBundleError, match="acquisition.dataset_ref"):
        ConfigBundle.from_mappings(dataset_config=configs[0], acquisition_config=configs[1], ingestion_config=configs[2])


def test_rejects_ingestion_dataset_ref_mismatch(configs):
    configs[2]["dataset_ref"] = "other"
    with pytest.raises(ConfigBundleError, match="ingestion.dataset_ref"):
        ConfigBundle.from_mappings(dataset_config=configs[0], acquisition_config=configs[1], ingestion_config=configs[2])


def test_rejects_unknown_acquisition_layer(configs):
    configs[1]["selection"]["layers"] = ["unknown"]
    with pytest.raises(ConfigBundleError, match="Dataset/Acquisition"):
        ConfigBundle.from_mappings(dataset_config=configs[0], acquisition_config=configs[1], ingestion_config=configs[2])


def test_rejects_silver_source_layer_missing_from_dataset(configs):
    configs[2]["silver"]["tables"]["cad_parcelle"]["source_layer"] = "unknown"
    with pytest.raises(ConfigBundleError, match="absente du Dataset"):
        ConfigBundle.from_mappings(dataset_config=configs[0], acquisition_config=configs[1], ingestion_config=configs[2])


def test_rejects_silver_source_layer_not_selected(configs):
    configs[2]["silver"]["tables"]["cad_parcelle"]["source_layer"] = "batiments"
    with pytest.raises(ConfigBundleError, match="pas sélectionnée"):
        ConfigBundle.from_mappings(dataset_config=configs[0], acquisition_config=configs[1], ingestion_config=configs[2])


def test_rejects_metadata_schema_conflict(configs):
    configs[2]["metadata"]["schema"] = "metadata"
    with pytest.raises(ConfigBundleError, match="schéma de métadonnées"):
        ConfigBundle.from_mappings(dataset_config=configs[0], acquisition_config=configs[1], ingestion_config=configs[2])


def test_accepts_no_metadata_schema_in_target(configs):
    configs[2]["target"].pop("metadata_schema")
    bundle = ConfigBundle.from_mappings(dataset_config=configs[0], acquisition_config=configs[1], ingestion_config=configs[2])
    assert bundle.ingestion.metadata["schema"] == "meta"


def test_wraps_invalid_contract_error(configs):
    configs[0]["contract"]["version"] = "1.0"
    with pytest.raises(ConfigBundleError, match="Contrat invalide"):
        ConfigBundle.from_mappings(dataset_config=configs[0], acquisition_config=configs[1], ingestion_config=configs[2])


def test_loads_three_yaml_files(configs, tmp_path):
    paths = []
    for name, config in zip(("dataset", "acquisition", "ingestion"), configs):
        path = tmp_path / f"{name}.yaml"
        path.write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
        paths.append(path)
    bundle = load_config_bundle(dataset_path=paths[0], acquisition_path=paths[1], ingestion_path=paths[2])
    assert bundle.dataset_id == "cadastre_etalab"
    assert bundle.dataset_path == paths[0].resolve()


def test_missing_file_raises(configs, tmp_path):
    paths = []
    for name, config in zip(("dataset", "acquisition", "ingestion"), configs):
        path = tmp_path / f"{name}.yaml"
        path.write_text(yaml.safe_dump(config), encoding="utf-8")
        paths.append(path)
    with pytest.raises(FileNotFoundError, match="introuvable"):
        load_config_bundle(dataset_path=paths[0], acquisition_path=paths[1], ingestion_path=tmp_path / "missing.yaml")


def test_rejects_non_mapping_yaml(configs, tmp_path):
    dataset_path = tmp_path / "dataset.yaml"
    acquisition_path = tmp_path / "acquisition.yaml"
    ingestion_path = tmp_path / "ingestion.yaml"
    dataset_path.write_text("- item\n", encoding="utf-8")
    acquisition_path.write_text(yaml.safe_dump(configs[1]), encoding="utf-8")
    ingestion_path.write_text(yaml.safe_dump(configs[2]), encoding="utf-8")
    with pytest.raises(ConfigBundleError, match="mapping YAML"):
        load_config_bundle(dataset_path=dataset_path, acquisition_path=acquisition_path, ingestion_path=ingestion_path)


def test_input_mappings_not_mutated(configs):
    originals = deepcopy(configs)
    ConfigBundle.from_mappings(dataset_config=configs[0], acquisition_config=configs[1], ingestion_config=configs[2])
    assert configs == originals


def test_domain_paths_resolve_three_files(tmp_path, monkeypatch):
    from scripts.common import paths as config_paths

    monkeypatch.setattr(config_paths, "CONFIG_DIR", tmp_path)
    resolved = config_paths.get_domain_config_paths("Cadastre")

    assert resolved.domain == "cadastre"
    assert resolved.dataset_path == tmp_path / "cadastre" / "dataset.yaml"
    assert resolved.acquisition_path == tmp_path / "cadastre" / "acquisition.yaml"
    assert resolved.ingestion_path == tmp_path / "cadastre" / "ingestion.yaml"
    assert resolved.as_kwargs() == {
        "dataset_path": resolved.dataset_path,
        "acquisition_path": resolved.acquisition_path,
        "ingestion_path": resolved.ingestion_path,
    }


@pytest.mark.parametrize("domain", ["ban", "cadastre", "bdtopo"])
def test_domain_paths_support_all_domains(domain):
    from scripts.common.paths import get_domain_config_paths

    resolved = get_domain_config_paths(domain)
    assert resolved.domain == domain
    assert resolved.dataset_path.name == "dataset.yaml"
    assert resolved.acquisition_path.name == "acquisition.yaml"
    assert resolved.ingestion_path.name == "ingestion.yaml"


def test_domain_paths_reject_unknown_domain():
    from scripts.common.paths import get_domain_config_paths

    with pytest.raises(ValueError, match="Domaine de configuration inconnu"):
        get_domain_config_paths("../other")


def test_load_config_bundle_by_domain(configs, tmp_path, monkeypatch):
    from scripts.common import paths as config_paths

    monkeypatch.setattr(config_paths, "CONFIG_DIR", tmp_path)
    domain_dir = tmp_path / "cadastre"
    domain_dir.mkdir()

    for name, config in zip(("dataset", "acquisition", "ingestion"), configs):
        (domain_dir / f"{name}.yaml").write_text(
            yaml.safe_dump(config, sort_keys=False),
            encoding="utf-8",
        )

    bundle = load_config_bundle("cadastre")

    assert bundle.domain == "cadastre"
    assert bundle.dataset_id == "cadastre_etalab"
    assert bundle.dataset_path == (domain_dir / "dataset.yaml").resolve()


def test_domain_and_explicit_paths_cannot_be_mixed(tmp_path):
    with pytest.raises(ConfigBundleError, match="soit un domaine"):
        load_config_bundle("cadastre", dataset_path=tmp_path / "dataset.yaml")


def test_explicit_paths_must_be_complete(tmp_path):
    with pytest.raises(ConfigBundleError, match="Chemins de configuration incomplets"):
        load_config_bundle(dataset_path=tmp_path / "dataset.yaml")
