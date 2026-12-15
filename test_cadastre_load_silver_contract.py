"""Tests unitaires du raccordement du loader Silver à IngestionContract."""
from __future__ import annotations

import pytest

from scripts.common.ingestion_contract import IngestionContract
from scripts.cadastre.load_silver import get_layer_config


@pytest.fixture
def cadastre_contract():
    return IngestionContract.from_mapping(
        {
            "dataset": {
                "layers": {
                    "parcelles": {
                        "filename": "cadastre-{department}-parcelles.json.gz",
                        "geometry": {"type": "Polygon"},
                    }
                }
            },
            "storage": {
                "silver": {
                    "schema": "silver",
                    "batch_size": 1000,
                    "tables": {
                        "parcelles": {
                            "table": "cad_parcelles",
                            "columns": {
                                "silver_id": {
                                    "type": "BIGINT",
                                    "generation": "identity",
                                },
                                "execution_id": {
                                    "type": "UUID",
                                    "nullable": False,
                                    "source": "execution_id",
                                },
                                "id": {
                                    "type": "VARCHAR(30)",
                                    "source": "properties.id",
                                },
                            },
                        }
                    },
                    "unknown_silver_option": "preserved",
                },
                "gold": {"tables": {}},
            },
        }
    )


def test_get_layer_config_reads_layer_and_silver_table(cadastre_contract):
    result = get_layer_config(cadastre_contract, "parcelles")

    assert result["layer"]["geometry"]["type"] == "Polygon"
    assert result["table"]["table"] == "cad_parcelles"
    assert result["silver"]["schema"] == "silver"
    assert result["silver"]["batch_size"] == 1000
    assert result["silver"]["unknown_silver_option"] == "preserved"


def test_get_layer_config_preserves_absent_nullable(cadastre_contract):
    result = get_layer_config(cadastre_contract, "parcelles")
    id_column = result["table"]["columns"]["id"]

    assert "nullable" not in id_column


def test_get_layer_config_rejects_unknown_layer(cadastre_contract):
    with pytest.raises(ValueError, match="Couche ou table Silver non configurée"):
        get_layer_config(cadastre_contract, "couche_inconnue")


def test_get_layer_config_rejects_missing_columns():
    contract = IngestionContract.from_mapping(
        {
            "dataset": {"layers": {"parcelles": {"geometry": {"type": "Polygon"}}}},
            "storage": {
                "silver": {
                    "schema": "silver",
                    "tables": {"parcelles": {"table": "cad_parcelles"}},
                }
            },
        }
    )

    with pytest.raises(ValueError, match="Configuration des colonnes absente"):
        get_layer_config(contract, "parcelles")
