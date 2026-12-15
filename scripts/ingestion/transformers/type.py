from __future__ import annotations

import re
from datetime import date
from decimal import Decimal
from typing import Any


def convert_value(
    value: Any,
    column_name: str,
    column_config: dict[str, Any],
    row_number: int,
) -> Any:
    """Convertit une valeur source selon le type SQL déclaré dans ingestion.yaml."""
    if value is None:
        if column_config.get("nullable", True):
            return None
        raise ValueError(
            f"Valeur NULL interdite : ligne {row_number}, colonne {column_name}."
        )

    column_type = str(column_config["type"]).upper().strip()

    if column_type.startswith("VARCHAR"):
        result = str(value)
        length_match = re.search(r"\((\d+)\)", column_type)
        if length_match:
            max_length = int(length_match.group(1))
            if len(result) > max_length:
                raise ValueError(
                    f"Valeur trop longue : ligne {row_number}, colonne {column_name}, "
                    f"longueur {len(result)}, maximum {max_length}."
                )
        return result

    if column_type in {"INTEGER", "BIGINT", "SMALLINT"}:
        number = Decimal(str(value))
        if number != number.to_integral_value():
            raise ValueError(
                f"Entier invalide : ligne {row_number}, "
                f"colonne {column_name} : {value!r}."
            )
        return int(number)

    if column_type == "BOOLEAN":
        if isinstance(value, bool):
            return value
        raise ValueError(
            f"Booléen invalide : ligne {row_number}, "
            f"colonne {column_name} : {value!r}."
        )

    if column_type == "DATE":
        try:
            return date.fromisoformat(str(value))
        except ValueError as exc:
            raise ValueError(
                f"Date invalide : ligne {row_number}, "
                f"colonne {column_name} : {value!r}."
            ) from exc

    raise ValueError(
        f"Type SQL non géré : {column_type}, colonne {column_name}."
    )
