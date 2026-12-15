from __future__ import annotations

import json
import uuid
from decimal import Decimal
from typing import Any

from scripts.ingestion.transformers.attribute import get_source_value
from scripts.ingestion.transformers.type import convert_value
from scripts.ingestion.validators.geometry import validate_geometry_type


def convert_feature(
    feature: dict[str, Any],
    layer_config: dict[str, Any],
    execution_id: uuid.UUID | None,
    row_number: int,
) -> tuple[Any, ...]:
    """Transforme une Feature en tuple ordonné selon le contrat de colonnes Silver."""
    geometry = feature.get("geometry")
    validate_geometry_type(
        geometry,
        layer_config["dataset_layer"]["geometry"]["type"],
        row_number,
    )

    values: list[Any] = []

    for column_name, column_config in layer_config["columns"].items():
        # Colonnes générées par PostgreSQL.
        if column_config.get("generation") == "identity":
            continue
        if column_config.get("default") is not None:
            continue

        source = column_config.get("source")
        if source == "execution_id":
            value = execution_id
        elif source == "source_row_number":
            value = row_number
        elif source == "geometry":
            value = json.dumps(
                geometry,
                ensure_ascii=False,
                separators=(",", ":"),
                default=lambda obj: float(obj) if isinstance(obj, Decimal) else obj,
            )
        elif isinstance(source, str) and source:
            raw_value = get_source_value(feature, source)
            value = convert_value(
                raw_value,
                column_name,
                column_config,
                row_number,
            )
        else:
            raise ValueError(
                f"Source absente ou invalide pour la colonne {column_name!r}."
            )

        values.append(value)

    return tuple(values)
