
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path
from typing import Any

import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATASET_CONFIG = PROJECT_ROOT / "config" / "bdtopo" / "dataset.yaml"

GPKG_PATH = (
    PROJECT_ROOT
    / "data"
    / "bronze"
    / "bdtopo"
    / "objects"
    / "sha256"
    / "4d"
    / "4dd23aa842a261fcd5ca798bea1699c6f3cceda81656e7c8c8445e206052e15b.gpkg"
)

OUTPUT_DIR = PROJECT_ROOT / "data" / "reports" / "bdtopo"
OUTPUT_JSON = OUTPUT_DIR / "dataset_contract_audit.json"


def load_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as stream:
        return yaml.safe_load(stream)


def sqlite_affinity(declared_type: str | None) -> str:
    """
    Détermine l'affinité SQLite à partir du type déclaré.
    """
    value = (declared_type or "").upper()

    if "INT" in value:
        return "INTEGER"

    if any(token in value for token in ("CHAR", "CLOB", "TEXT")):
        return "TEXT"

    if "BLOB" in value or not value:
        return "BLOB"

    if any(token in value for token in ("REAL", "FLOA", "DOUB")):
        return "REAL"

    return "NUMERIC"


def expected_affinity(source_type: str | None) -> str:
    """
    Normalisation des types physiques attendus.
    """
    value = (source_type or "").upper()

    if value == "BOOLEAN":
        return "NUMERIC"

    if any(token in value for token in ("CHAR", "TEXT", "CLOB")):
        return "TEXT"

    if "INT" in value:
        return "INTEGER"

    if any(token in value for token in ("REAL", "FLOAT", "DOUBLE")):
        return "REAL"

    if any(token in value for token in ("DATE", "TIME")):
        return "NUMERIC"

    return "NUMERIC"

def inspect_table(
    connection: sqlite3.Connection,
    table_name: str,
) -> dict[str, Any]:
    """
    Récupère les colonnes physiques via PRAGMA table_info.
    """
    cursor = connection.execute(
        f'PRAGMA table_info("{table_name}")'
    )

    columns = {}

    for row in cursor.fetchall():
        columns[row[1]] = {
            "declared_type": row[2],
            "not_null": bool(row[3]),
            "primary_key": bool(row[5]),
            "affinity": sqlite_affinity(row[2]),
        }

    return columns


def inspect_geometry(
    connection: sqlite3.Connection,
    table_name: str,
) -> dict[str, Any] | None:
    """
    Lit les métadonnées géométriques du GeoPackage.
    """
    row = connection.execute(
        """
        SELECT
            column_name,
            geometry_type_name,
            srs_id,
            z,
            m
        FROM gpkg_geometry_columns
        WHERE table_name = ?
        """,
        (table_name,),
    ).fetchone()

    if row is None:
        return None

    return {
        "column_name": row[0],
        "type": row[1],
        "srid": row[2],
        "z": row[3],
        "m": row[4],
    }


def inspect_gpkg_tables(
    connection: sqlite3.Connection,
) -> set[str]:
    rows = connection.execute(
        """
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        """
    ).fetchall()

    return {row[0] for row in rows}


def audit_layer(
    connection: sqlite3.Connection,
    layer_name: str,
    layer_config: dict[str, Any],
    actual_tables: set[str],
) -> dict[str, Any]:

    result = {
        "layer": layer_name,
        "status": "OK",
        "errors": [],
        "warnings": [],
    }

    if layer_name not in actual_tables:
        result["status"] = "ERROR"
        result["errors"].append("LAYER_MISSING_IN_GPKG")
        return result

    expected_properties = layer_config.get("properties", {})
    expected_geometry = layer_config.get("geometry", {})

    actual_columns = inspect_table(connection, layer_name)
    actual_geometry = inspect_geometry(connection, layer_name)

    # Colonnes attributaires : exclusion des colonnes techniques.
    geometry_column = (
        actual_geometry["column_name"]
        if actual_geometry
        else "geometrie"
    )

    actual_attributes = {
        name: info
        for name, info in actual_columns.items()
        if name not in {"fid", geometry_column}
    }

    expected_names = set(expected_properties)
    actual_names = set(actual_attributes)

    missing_columns = sorted(expected_names - actual_names)
    extra_columns = sorted(actual_names - expected_names)

    if missing_columns:
        result["errors"].append({
            "type": "MISSING_COLUMNS",
            "columns": missing_columns,
        })

    if extra_columns:
        result["errors"].append({
            "type": "EXTRA_COLUMNS",
            "columns": extra_columns,
        })

        # Comparaison des types physiques.
    type_mismatches = []
    unverified_types = []

    for column_name in sorted(expected_names & actual_names):
        expected = expected_properties[column_name]
        actual = actual_attributes[column_name]

        expected_type = expected.get("source_type")

        # Sans source_type, le contrôle du type n'est pas possible.
        if not expected_type:
            unverified_types.append(column_name)
            continue

        actual_type = actual["declared_type"]

        expected_type_affinity = expected_affinity(expected_type)
        actual_type_affinity = actual["affinity"]

        if expected_type_affinity != actual_type_affinity:
            type_mismatches.append({
                "column": column_name,
                "expected_source_type": expected_type,
                "actual_declared_type": actual_type,
                "expected_affinity": expected_type_affinity,
                "actual_affinity": actual_type_affinity,
            })

    if type_mismatches:
        result["errors"].append({
            "type": "TYPE_MISMATCH",
            "details": type_mismatches,
        })

    if unverified_types:
        result["warnings"].append({
            "type": "SOURCE_TYPE_NOT_SPECIFIED",
            "columns": unverified_types,
        })

    # Comparaison géométrique.
    if actual_geometry is None:
        result["errors"].append("GEOMETRY_METADATA_MISSING")
    else:
        expected_geom_type = str(
            expected_geometry.get("type", "")
        ).upper()

        actual_geom_type = str(
            actual_geometry["type"]
        ).upper()

        if expected_geom_type != actual_geom_type:
            result["errors"].append({
                "type": "GEOMETRY_TYPE_MISMATCH",
                "expected": expected_geom_type,
                "actual": actual_geom_type,
            })

        expected_crs = expected_geometry.get("crs")
        expected_srid = (
            int(expected_crs.split(":")[-1])
            if expected_crs
            else None
        )

        if expected_srid != actual_geometry["srid"]:
            result["errors"].append({
                "type": "SRID_MISMATCH",
                "expected": expected_srid,
                "actual": actual_geometry["srid"],
            })

        expected_z = bool(expected_geometry.get("has_z", False))
        expected_m = bool(expected_geometry.get("has_m", False))

        # GeoPackage : 0 = interdit, 1 = obligatoire, 2 = optionnel.
        actual_z = actual_geometry["z"] != 0
        actual_m = actual_geometry["m"] != 0

        if expected_z != actual_z:
            result["errors"].append({
                "type": "Z_DIMENSION_MISMATCH",
                "expected": expected_z,
                "actual": actual_z,
                "gpkg_value": actual_geometry["z"],
            })

        if expected_m != actual_m:
            result["errors"].append({
                "type": "M_DIMENSION_MISMATCH",
                "expected": expected_m,
                "actual": actual_m,
                "gpkg_value": actual_geometry["m"],
            })

        if geometry_column != "geometrie":
            result["errors"].append({
                "type": "GEOMETRY_COLUMN_MISMATCH",
                "expected": "geometrie",
                "actual": geometry_column,
            })

    result["expected_property_count"] = len(expected_properties)
    result["actual_property_count"] = len(actual_attributes)
    result["geometry"] = actual_geometry

    if result["errors"]:
        result["status"] = "ERROR"

    return result


def main() -> int:

    if not DATASET_CONFIG.exists():
        print(f"Configuration introuvable : {DATASET_CONFIG}")
        return 1

    if not GPKG_PATH.exists():
        print(f"GeoPackage introuvable : {GPKG_PATH}")
        return 1

    config = load_yaml(DATASET_CONFIG)
    dataset = config["dataset"]
    layers = dataset["layers"]

    print("=== AUDIT CONTRAT DATASET BD TOPO ===")
    print(f"Dataset       : {dataset.get('id')}")
    print(f"GeoPackage    : {GPKG_PATH}")
    print(f"Couches contrat : {len(layers)}")

    connection = sqlite3.connect(
        f"file:{GPKG_PATH.as_posix()}?mode=ro",
        uri=True,
    )

    try:
        actual_tables = inspect_gpkg_tables(connection)

        results = []

        for layer_name, layer_config in layers.items():
            result = audit_layer(
                connection,
                layer_name,
                layer_config,
                actual_tables,
            )
            results.append(result)

            print(
                f"{result['status']:5} | "
                f"{layer_name:40} | "
                f"propriétés attendues="
                f"{result.get('expected_property_count', 0):3} | "
                f"réelles="
                f"{result.get('actual_property_count', 0):3}"
            )

        missing_layers = sorted(
            set(layers) - actual_tables
        )

        business_tables = {
            name
            for name in actual_tables
            if name in layers
        }

        extra_layers = sorted(
            business_tables - set(layers)
        )

        errors = [
            result
            for result in results
            if result["status"] == "ERROR"
        ]

        report = {
            "dataset_id": dataset.get("id"),
            "gpkg_path": str(GPKG_PATH),
            "expected_layer_count": len(layers),
            "actual_business_layer_count": len(business_tables),
            "missing_layers": missing_layers,
            "extra_layers": extra_layers,
            "layers_ok": len(results) - len(errors),
            "layers_with_errors": len(errors),
            "results": results,
        }

        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        OUTPUT_JSON.write_text(
            json.dumps(
                report,
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

        print("\n=== SYNTHÈSE ===")
        print(f"Couches attendues : {len(layers)}")
        print(f"Couches présentes : {len(business_tables)}")
        print(f"Couches conformes : {report['layers_ok']}")
        print(f"Couches en erreur : {report['layers_with_errors']}")
        print(f"Couches absentes  : {len(missing_layers)}")
        print(f"Rapport           : {OUTPUT_JSON}")

        return 1 if errors or missing_layers else 0

    finally:
        connection.close()


if __name__ == "__main__":
    sys.exit(main())
