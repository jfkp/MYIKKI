"""Tests unitaires du raccordement du loader Silver à ConfigBundle V2."""

from __future__ import annotations

import pytest

from scripts.common.config_bundle import (
    ConfigBundle,
    load_config_bundle,
)
from scripts.cadastre.load_silver import get_layer_config


@pytest.fixture
def cadastre_bundle():
    return load_config_bundle("cadastre")


def test_get_layer_config_reads_dataset_and_silver_table(cadastre_bundle):
    layer_name = "parcelles"

    result = get_layer_config(cadastre_bundle, layer_name)

    assert result["layer_name"] == layer_name
    assert result["schema"] == cadastre_bundle.ingestion.target["silver_schema"]
    assert result["table"] == cadastre_bundle.ingestion.get_silver_table(layer_name)
    assert result["columns"] == result["table"]["columns"]
    assert result["batch_size"] > 0
    assert result["source_srid"] > 0


def test_get_layer_config_rejects_unselected_layer(cadastre_bundle):
    with pytest.raises(
        ValueError,
        match="n'est pas sélectionnée dans acquisition.yaml",
    ):
        get_layer_config(cadastre_bundle, "couche_inconnue")


def test_get_layer_config_rejects_missing_columns(cadastre_bundle):
    configs = cadastre_bundle.to_dict()
    ingestion_config = configs["ingestion"]

    ingestion_config["silver"]["tables"]["parcelles"].pop("columns", None)

    invalid_bundle = ConfigBundle.from_mappings(
        dataset_config=configs["dataset"],
        acquisition_config=configs["acquisition"],
        ingestion_config=ingestion_config,
    )

    with pytest.raises(
        ValueError,
        match="columns doit être un mapping",
    ):
        get_layer_config(invalid_bundle, "parcelles")