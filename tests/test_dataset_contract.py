from copy import deepcopy

import pytest

from scripts.common.dataset_contract import DatasetContract, DatasetContractError


@pytest.fixture
def cadastre_config():
    return {
        "contract": {"name": "dataset", "version": "2.0"},
        "dataset": {
            "id": "cadastre_etalab",
            "domain": "cadastre",
            "name": "Cadastre Etalab",
            "provider": {"name": "Etalab", "source_name": "cadastre_etalab"},
            "product": {"name": "Plan cadastral informatisé"},
            "source_model": {
                "container": "files",
                "encoding": "utf-8",
                "files": {"cadastre_layer": {"format": "geojson"}},
            },
            "identifiers": {},
            "layers": {
                "parcelles": {
                    "file_ref": "cadastre_layer",
                    "geometry": {"type": "Polygon", "crs": "EPSG:4326"},
                    "identifiers": {"business_identifier": "id"},
                    "properties": {"id": {"type": "string"}, "commune": {"type": "string"}},
                }
            },
        },
        "relationships": {"references": []},
    }


def test_valid_dataset_and_accessors(cadastre_config):
    contract = DatasetContract.from_mapping(cadastre_config)
    assert contract.dataset_id == "cadastre_etalab"
    assert contract.domain == "cadastre"
    assert contract.get_layer_names() == ("parcelles",)
    assert contract.get_business_identifier("parcelles") == "id"
    assert contract.get_layer_file("parcelles")["format"] == "geojson"


def test_mapping_is_defensively_copied(cadastre_config):
    original = deepcopy(cadastre_config)
    contract = DatasetContract.from_mapping(cadastre_config)
    contract.raw["dataset"]["name"] = "changed"
    assert original["dataset"]["name"] == "Cadastre Etalab"


def test_rejects_v1_contract(cadastre_config):
    cadastre_config["contract"]["version"] = "1.0"
    with pytest.raises(DatasetContractError, match="Version de contrat"):
        DatasetContract.from_mapping(cadastre_config)


def test_rejects_missing_file_ref(cadastre_config):
    cadastre_config["dataset"]["layers"]["parcelles"]["file_ref"] = "missing"
    with pytest.raises(DatasetContractError, match="référence le fichier"):
        DatasetContract.from_mapping(cadastre_config)


def test_rejects_missing_file_format(cadastre_config):
    cadastre_config["dataset"]["source_model"]["files"]["cadastre_layer"] = {}
    with pytest.raises(DatasetContractError, match="format"):
        DatasetContract.from_mapping(cadastre_config)


def test_geopackage_supports_many_logical_layers(cadastre_config):
    dataset = cadastre_config["dataset"]
    dataset["source_model"] = {
        "container": "geopackage",
        "files": {"bdtopo_package": {"format": "gpkg"}},
    }
    dataset["layers"] = {
        "batiment": {
            "file_ref": "bdtopo_package",
            "source_layer": "batiment",
            "geometry": {"type": "MultiPolygon", "crs": "EPSG:2154", "dimensions": "XYZ"},
            "properties": {"cleabs": {"type": "string"}},
        },
        "troncon_de_route": {
            "file_ref": "bdtopo_package",
            "source_layer": "troncon_de_route",
            "geometry": {"type": "LineString", "crs": "EPSG:2154"},
            "properties": {"cleabs": {"type": "string"}},
        },
    }
    contract = DatasetContract.from_mapping(cadastre_config)
    assert contract.get_layer_file("batiment")["source_layer"] == "batiment"
    assert contract.get_layer_file("troncon_de_route")["file_ref"] == "bdtopo_package"


def test_non_spatial_layer_is_explicitly_supported(cadastre_config):
    layer = cadastre_config["dataset"]["layers"]["parcelles"]
    layer["geometry"] = {"type": None}
    contract = DatasetContract.from_mapping(cadastre_config)
    assert contract.get_layer("parcelles")["geometry"]["type"] is None


def test_multiple_geometry_types_are_supported(cadastre_config):
    cadastre_config["dataset"]["layers"]["parcelles"]["geometry"]["type"] = [
        "Polygon", "MultiPolygon"
    ]
    DatasetContract.from_mapping(cadastre_config)


def test_rejects_duplicate_geometry_types(cadastre_config):
    cadastre_config["dataset"]["layers"]["parcelles"]["geometry"]["type"] = [
        "Polygon", "Polygon"
    ]
    with pytest.raises(DatasetContractError, match="doublons"):
        DatasetContract.from_mapping(cadastre_config)


def test_rejects_invalid_geometry_dimensions(cadastre_config):
    cadastre_config["dataset"]["layers"]["parcelles"]["geometry"]["dimensions"] = "XYZMZ"
    with pytest.raises(DatasetContractError, match="dimensions"):
        DatasetContract.from_mapping(cadastre_config)


def test_rejects_business_identifier_not_in_properties(cadastre_config):
    cadastre_config["dataset"]["layers"]["parcelles"]["identifiers"][
        "business_identifier"
    ] = "unknown"
    with pytest.raises(DatasetContractError, match="propriété absente"):
        DatasetContract.from_mapping(cadastre_config)


def test_global_identifier_must_exist_in_every_layer(cadastre_config):
    dataset = cadastre_config["dataset"]
    dataset["identifiers"] = {"business_identifier": "id"}
    dataset["layers"]["communes"] = {
        "file_ref": "cadastre_layer",
        "geometry": {"type": "MultiPolygon"},
        "properties": {"nom": {"type": "string"}},
    }
    with pytest.raises(DatasetContractError, match="n'existe pas dans la couche"):
        DatasetContract.from_mapping(cadastre_config)


def test_relationship_validates_both_fields(cadastre_config):
    dataset = cadastre_config["dataset"]
    dataset["layers"]["communes"] = {
        "file_ref": "cadastre_layer",
        "geometry": {"type": "MultiPolygon"},
        "properties": {"id": {"type": "string"}},
    }
    cadastre_config["relationships"]["references"] = [{
        "from_layer": "parcelles",
        "from_field": "commune",
        "to_layer": "communes",
        "to_field": "missing",
    }]
    with pytest.raises(DatasetContractError, match="to_field.*propriété absente"):
        DatasetContract.from_mapping(cadastre_config)


def test_rejects_geopackage_layer_without_source_layer(cadastre_config):
    dataset = cadastre_config["dataset"]
    dataset["source_model"] = {
        "container": "geopackage",
        "files": {"gpkg": {"format": "gpkg"}},
    }
    dataset["layers"]["parcelles"]["file_ref"] = "gpkg"
    with pytest.raises(DatasetContractError, match="source_layer"):
        DatasetContract.from_mapping(cadastre_config)


def test_rejects_geopackage_with_non_gpkg_file(cadastre_config):
    dataset = cadastre_config["dataset"]
    dataset["source_model"] = {
        "container": "geopackage",
        "files": {"gpkg": {"format": "geojson"}},
    }
    dataset["layers"]["parcelles"].update({"file_ref": "gpkg", "source_layer": "parcelles"})
    with pytest.raises(DatasetContractError, match="format gpkg"):
        DatasetContract.from_mapping(cadastre_config)


def test_unknown_descriptive_fields_are_preserved(cadastre_config):
    cadastre_config["dataset"]["custom_metadata"] = {"owner": "team-data"}
    contract = DatasetContract.from_mapping(cadastre_config)
    assert contract.to_dict()["dataset"]["custom_metadata"] == {"owner": "team-data"}
