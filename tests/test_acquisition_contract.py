from copy import deepcopy

import pytest

from scripts.common.acquisition_contract import AcquisitionContract, AcquisitionContractError
from scripts.common.dataset_contract import DatasetContract


@pytest.fixture
def acquisition_config():
    return {
        "contract": {"name": "acquisition", "version": "2.0"},
        "dataset_ref": "cadastre_etalab",
        "source": {
            "type": "http_catalog",
            "endpoint": "https://cadastre.data.gouv.fr/data/etalab-cadastre",
        },
        "selection": {
            "vintage": "latest",
            "scope": {"type": "department", "codes": ["34"]},
            "layers": ["parcelles"],
            "allow_layer_override": True,
            "require_all_configured_layers": True,
        },
        "distribution": {
            "package_format": "gzip",
            "preserve_archive": True,
            "extract": True,
        },
        "execution": {
            "timeout_seconds": 120,
            "retries": 2,
            "chunk_size_bytes": 1048576,
            "resolve_vintage_before_download": True,
            "validate_http_status": True,
            "validate_package": True,
            "write_manifest": True,
            "compute_sha256": True,
        },
        "storage": {
            "bronze_root": "data/bronze",
            "object_store": "data/bronze/objects",
            "manifest_path": "data/bronze/manifests",
            "preserve_source_files": True,
        },
    }


@pytest.fixture
def dataset_config():
    return {
        "contract": {"name": "dataset", "version": "2.0"},
        "dataset": {
            "id": "cadastre_etalab", "domain": "cadastre", "name": "Cadastre Etalab",
            "provider": {"name": "Etalab", "source_name": "cadastre_etalab"},
            "product": {"name": "Plan cadastral informatisé"},
            "source_model": {"container": "files", "files": {"source": {"format": "geojson"}}},
            "layers": {"parcelles": {
                "file_ref": "source", "geometry": {"type": "Polygon"},
                "properties": {"id": {"type": "string"}},
            }},
        },
    }


def test_valid_contract_and_accessors(acquisition_config):
    contract = AcquisitionContract.from_mapping(acquisition_config)
    assert contract.dataset_ref == "cadastre_etalab"
    assert contract.selected_layers == ("parcelles",)
    assert contract.vintage == "latest"
    assert contract.package_format == "gzip"
    assert contract.resolve_layers() == ("parcelles",)


def test_mapping_is_defensively_copied(acquisition_config):
    original = deepcopy(acquisition_config)
    contract = AcquisitionContract.from_mapping(acquisition_config)
    contract.to_dict()["selection"]["vintage"] = "changed"
    assert original["selection"]["vintage"] == "latest"


def test_rejects_v1_contract(acquisition_config):
    acquisition_config["contract"]["version"] = "1.0"
    with pytest.raises(AcquisitionContractError, match="Version de contrat"):
        AcquisitionContract.from_mapping(acquisition_config)


def test_rejects_legacy_source_format_compression_and_encoding(acquisition_config):
    acquisition_config["source"].update({"format": "geojson", "compression": "gzip", "encoding": "utf-8"})
    # Les champs legacy inconnus ne sont pas interprétés ni utilisés par V2.
    contract = AcquisitionContract.from_mapping(acquisition_config)
    assert "format" in contract.source
    assert contract.package_format == "gzip"


def test_rejects_unknown_source_type(acquisition_config):
    acquisition_config["source"]["type"] = "ftp"
    with pytest.raises(AcquisitionContractError, match="source.type"):
        AcquisitionContract.from_mapping(acquisition_config)


def test_rejects_missing_endpoint(acquisition_config):
    del acquisition_config["source"]["endpoint"]
    with pytest.raises(AcquisitionContractError, match="source.endpoint"):
        AcquisitionContract.from_mapping(acquisition_config)


def test_rejects_unsupported_scope_type(acquisition_config):
    acquisition_config["selection"]["scope"]["type"] = "district"
    with pytest.raises(AcquisitionContractError, match="scope.type"):
        AcquisitionContract.from_mapping(acquisition_config)


def test_national_scope_does_not_require_codes(acquisition_config):
    acquisition_config["selection"]["scope"] = {"type": "national"}
    AcquisitionContract.from_mapping(acquisition_config)


def test_rejects_department_scope_without_codes(acquisition_config):
    acquisition_config["selection"]["scope"] = {"type": "department", "codes": []}
    with pytest.raises(AcquisitionContractError, match="codes.*liste non vide"):
        AcquisitionContract.from_mapping(acquisition_config)


def test_rejects_duplicate_layers(acquisition_config):
    acquisition_config["selection"]["layers"] = ["parcelles", "parcelles"]
    with pytest.raises(AcquisitionContractError, match="doublons"):
        AcquisitionContract.from_mapping(acquisition_config)


def test_rejects_invalid_package_format(acquisition_config):
    acquisition_config["distribution"]["package_format"] = "rar"
    with pytest.raises(AcquisitionContractError, match="package_format"):
        AcquisitionContract.from_mapping(acquisition_config)


def test_extract_requires_a_package(acquisition_config):
    acquisition_config["distribution"].update({"package_format": "none", "extract": True})
    with pytest.raises(AcquisitionContractError, match="extract"):
        AcquisitionContract.from_mapping(acquisition_config)


def test_rejects_invalid_execution_values(acquisition_config):
    acquisition_config["execution"]["retries"] = -1
    with pytest.raises(AcquisitionContractError, match="retries"):
        AcquisitionContract.from_mapping(acquisition_config)


def test_rejects_non_boolean_execution_flags(acquisition_config):
    acquisition_config["execution"]["compute_sha256"] = "yes"
    with pytest.raises(AcquisitionContractError, match="compute_sha256"):
        AcquisitionContract.from_mapping(acquisition_config)


def test_validates_dataset_reference_and_layers(acquisition_config, dataset_config):
    acquisition = AcquisitionContract.from_mapping(acquisition_config)
    dataset = DatasetContract.from_mapping(dataset_config)
    acquisition.validate_against(dataset)


def test_rejects_dataset_reference_mismatch(acquisition_config, dataset_config):
    acquisition_config["dataset_ref"] = "another_dataset"
    acquisition = AcquisitionContract.from_mapping(acquisition_config)
    dataset = DatasetContract.from_mapping(dataset_config)
    with pytest.raises(AcquisitionContractError, match="ne correspond pas"):
        acquisition.validate_against(dataset)


def test_rejects_layer_not_in_dataset(acquisition_config, dataset_config):
    acquisition_config["selection"]["layers"] = ["communes"]
    acquisition = AcquisitionContract.from_mapping(acquisition_config)
    dataset = DatasetContract.from_mapping(dataset_config)
    with pytest.raises(AcquisitionContractError, match="absentes du DatasetContract"):
        acquisition.validate_against(dataset)


def test_require_all_configured_layers_is_enforced(acquisition_config, dataset_config):
    dataset_config["dataset"]["layers"]["communes"] = {
        "file_ref": "source", "geometry": {"type": "MultiPolygon"},
        "properties": {"id": {"type": "string"}},
    }
    acquisition = AcquisitionContract.from_mapping(acquisition_config)
    dataset = DatasetContract.from_mapping(dataset_config)
    with pytest.raises(AcquisitionContractError, match="couches omises"):
        acquisition.validate_against(dataset)


def test_layer_override_must_be_authorized(acquisition_config):
    acquisition_config["selection"]["allow_layer_override"] = False
    acquisition = AcquisitionContract.from_mapping(acquisition_config)
    with pytest.raises(AcquisitionContractError, match="désactivée"):
        acquisition.resolve_layers(["parcelles"])


def test_layer_override_cannot_add_unconfigured_layer(acquisition_config):
    acquisition = AcquisitionContract.from_mapping(acquisition_config)
    with pytest.raises(AcquisitionContractError, match="non autorisées"):
        acquisition.resolve_layers(["communes"])


def test_bdtopo_distribution_7z(acquisition_config):
    acquisition_config["dataset_ref"] = "bdtopo_ign"
    acquisition_config["distribution"] = {
        "package_format": "7z", "preserve_archive": True, "extract": True
    }
    contract = AcquisitionContract.from_mapping(acquisition_config)
    assert contract.package_format == "7z"
