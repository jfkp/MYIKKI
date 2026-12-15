from __future__ import annotations

import re
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from scripts.common.config_bundle import ConfigBundle

GEOMETRY_TYPE_RE = re.compile(
    r"^\s*geometry\s*\(\s*([^,]+)\s*,\s*(\d+)\s*\)\s*$",
    re.IGNORECASE,
)


def get_layer_config(
    bundle: ConfigBundle,
    layer_name: str,
) -> dict[str, Any]:
    """Construit la configuration d'exécution d'une couche à partir des contrats V2."""
    if layer_name not in bundle.selected_layers:
        raise ValueError(
            f"La couche {layer_name!r} n'est pas sélectionnée dans acquisition.yaml."
        )

    try:
        dataset_layer = bundle.dataset.get_layer(layer_name)
        file_config = bundle.dataset.get_layer_file(layer_name)
        silver_table = bundle.ingestion.get_silver_table(layer_name)
    except (KeyError, ValueError, TypeError) as exc:
        raise ValueError(
            f"Configuration Dataset/Silver incomplète pour la couche {layer_name!r}."
        ) from exc

    if silver_table.get("source_layer", layer_name) != layer_name:
        raise ValueError(
            f"La table Silver {layer_name!r} référence une couche source différente : "
            f"{silver_table.get('source_layer')!r}."
        )

    if not isinstance(silver_table.get("columns"), dict):
        raise ValueError(
            f"ingestion.silver.tables.{layer_name}.columns doit être un mapping."
        )

    ingestion = bundle.ingestion
    silver = ingestion.silver
    reader = silver.get("reader", {})
    target = ingestion.target

    if reader.get("adapter") != "geojson":
        raise ValueError(
            f"Reader non supporté pour Cadastre : {reader.get('adapter')!r}."
        )
    if reader.get("streaming") is not True:
        raise ValueError("Le reader GeoJSON doit fonctionner en streaming.")
    if reader.get("preserve_source_geometry") is not True:
        raise ValueError(
            "Silver doit conserver les géométries sources sans transformation."
        )
    if reader.get("repair_geometry") is not False:
        raise ValueError(
            "La réparation géométrique est interdite dans Silver."
        )

    batch_size = silver.get("batch_size")
    if isinstance(batch_size, bool) or not isinstance(batch_size, int) or batch_size <= 0:
        raise ValueError("ingestion.silver.batch_size doit être un entier positif.")

    silver_schema = target.get("silver_schema")
    table_name = silver_table.get("table")
    if not isinstance(silver_schema, str) or not silver_schema.strip():
        raise ValueError("target.silver_schema est absent ou invalide.")
    if not isinstance(table_name, str) or not table_name.strip():
        raise ValueError(
            f"Nom de table absent pour ingestion.silver.tables.{layer_name}."
        )

    source_srid = reader.get("source_srid")
    if isinstance(source_srid, bool) or not isinstance(source_srid, int) or source_srid <= 0:
        raise ValueError("ingestion.silver.reader.source_srid doit être un entier positif.")

    crs = dataset_layer.get("geometry", {}).get("crs")
    crs_match = re.fullmatch(r"EPSG:(\d+)", str(crs or ""), flags=re.IGNORECASE)
    if crs_match is None:
        raise ValueError(
            f"CRS source non pris en charge pour {layer_name!r} : {crs!r}."
        )
    dataset_srid = int(crs_match.group(1))
    if dataset_srid != source_srid:
        raise ValueError(
            f"Incohérence de SRID pour {layer_name!r} : "
            f"Dataset={dataset_srid}, Ingestion={source_srid}."
        )

    geometry_column_configs = [
        (name, definition)
        for name, definition in silver_table["columns"].items()
        if definition.get("source") == "geometry"
    ]
    if len(geometry_column_configs) != 1:
        raise ValueError(
            f"La table Silver {layer_name!r} doit déclarer exactement "
            "une colonne source='geometry'."
        )

    geometry_column_name, geometry_column_config = geometry_column_configs[0]
    geometry_type_match = GEOMETRY_TYPE_RE.fullmatch(
        str(geometry_column_config.get("type", ""))
    )
    if geometry_type_match is None:
        raise ValueError(
            f"Type SQL géométrique invalide pour "
            f"{layer_name}.{geometry_column_name} : "
            f"{geometry_column_config.get('type')!r}."
        )

    silver_srid = int(geometry_type_match.group(2))
    if silver_srid != source_srid:
        raise ValueError(
            f"Incohérence de SRID entre la colonne Silver ({silver_srid}) "
            f"et le reader ({source_srid}) pour {layer_name!r}."
        )

    compression = str(file_config.get("compression") or "none").lower()
    if compression not in {"gzip", "none", ""}:
        raise ValueError(
            f"Compression source non supportée pour {layer_name!r} : {compression!r}."
        )

    return {
        "layer_name": layer_name,
        "dataset_layer": dataset_layer,
        "file": file_config,
        "table": silver_table,
        "schema": silver_schema,
        "table_name": table_name,
        "columns": silver_table["columns"],
        "batch_size": batch_size,
        "source_srid": source_srid,
        "compression": compression or "none",
        "geometry_column": geometry_column_name,
        "geometry_sql_type": geometry_type_match.group(1).strip(),
    }


def validate_loading_strategy(bundle: ConfigBundle) -> None:
    """Le loader conserve les versions Silver : il n'exécute que la stratégie append."""
    strategy = bundle.ingestion.loading.get("strategy")
    if strategy != "append":
        raise ValueError(
            "Stratégie Silver incompatible : ingestion.yaml doit déclarer "
            f"loading.strategy: append (valeur actuelle : {strategy!r}). "
            "Le loader n'effectue ni TRUNCATE ni remplacement de snapshot."
        )

