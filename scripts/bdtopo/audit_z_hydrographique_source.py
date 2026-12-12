
from __future__ import annotations

import csv
import sqlite3
import struct
from pathlib import Path
from typing import Any

from shapely import wkb


# =============================================================================
# CONFIGURATION
# =============================================================================

GPKG_PATH = Path(
    r"C:\ban-geolocalisation\data\bronze\bdtopo\extracted"
    r"\8cea3d9c-e991-4484-b768-7df85f32e1c8\34"
    r"\BDTOPO_3-5_TOUSTHEMES_GPKG_LAMB93_D034_2026-09-15"
    r"\BDTOPO\1_DONNEES_LIVRAISON_2026-09-00216"
    r"\BDT_3-5_GPKG_LAMB93_D034_ED2026-09-15"
    r"\BDT_3-5_GPKG_LAMB93_D034-ED2026-09-15.gpkg"
)

INPUT_CSV = Path(
    r"C:\ban-geolocalisation\data\bronze\bdtopo\audit"
    r"\ecarts_z_hydrographiques.csv"
)

OUTPUT_CSV = Path(
    r"C:\ban-geolocalisation\data\bronze\bdtopo\audit"
    r"\comparaison_z_hydrographique_geopackage.csv"
)

LAYER_TRONCON = "troncon_hydrographique"
LAYER_NOEUD = "noeud_hydrographique"

# Tailles de l'enveloppe GeoPackage selon le code d'indicateur.
ENVELOPE_SIZES = {
    0: 0,
    1: 32,
    2: 48,
    3: 48,
    4: 64,
}


# =============================================================================
# LECTURE GEOPACKAGE
# =============================================================================

def quote_identifier(value: str) -> str:
    """Protège un identifiant SQL SQLite."""
    return '"' + value.replace('"', '""') + '"'


def get_geometry_column(
    conn: sqlite3.Connection,
    table_name: str,
) -> str:
    """Récupère la colonne géométrique déclarée dans le GeoPackage."""

    row = conn.execute(
        """
        SELECT column_name
        FROM gpkg_geometry_columns
        WHERE table_name = ?
        """,
        (table_name,),
    ).fetchone()

    if row is None:
        raise RuntimeError(
            f"Couche absente de gpkg_geometry_columns : {table_name}"
        )

    return row[0]


def get_layer_columns(
    conn: sqlite3.Connection,
    table_name: str,
) -> set[str]:
    """Récupère les colonnes d'une couche."""

    rows = conn.execute(
        f"PRAGMA table_info({quote_identifier(table_name)})"
    ).fetchall()

    return {row[1] for row in rows}


def extract_wkb_from_gpkg(blob: bytes) -> bytes:
    """Retire l'en-tête GeoPackage pour récupérer le WKB."""

    if blob is None or len(blob) < 8:
        raise ValueError("Géométrie GeoPackage absente ou trop courte")

    if blob[:2] != b"GP":
        raise ValueError("Signature GeoPackage invalide")

    flags = blob[3]
    envelope_indicator = (flags >> 1) & 0b111

    if envelope_indicator not in ENVELOPE_SIZES:
        raise ValueError(
            f"Indicateur d'enveloppe GeoPackage inconnu : "
            f"{envelope_indicator}"
        )

    header_size = 8 + ENVELOPE_SIZES[envelope_indicator]

    if len(blob) <= header_size:
        raise ValueError("WKB absent après l'en-tête GeoPackage")

    return blob[header_size:]


def extract_z(blob: bytes, expected_type: str) -> float | None:
    """Extrait le Z d'un Point ou d'une extrémité de LineString."""

    raw_wkb = extract_wkb_from_gpkg(blob)
    geometry = wkb.loads(raw_wkb)

    if geometry.is_empty:
        return None

    if not geometry.has_z:
        return None

    if expected_type == "POINT":
        return float(geometry.coords[0][2])

    if expected_type == "LINESTRING":
        coords = list(geometry.coords)

        if not coords:
            return None

        # Le sens initial/final sera traité par l'appelant.
        return float(coords[0][2])

    raise ValueError(f"Type géométrique non géré : {expected_type}")


def extract_line_endpoint_z(
    blob: bytes,
    extremite: str,
) -> float | None:
    """Extrait le Z du premier ou du dernier sommet d'une ligne."""

    raw_wkb = extract_wkb_from_gpkg(blob)
    geometry = wkb.loads(raw_wkb)

    if geometry.is_empty or not geometry.has_z:
        return None

    coords = list(geometry.coords)

    if not coords:
        return None

    index = 0 if extremite == "INITIALE" else -1
    return float(coords[index][2])


def load_objects(
    conn: sqlite3.Connection,
    table_name: str,
    geometry_type: str,
    identifiers: set[str],
) -> dict[str, list[dict[str, Any]]]:
    """Charge les objets recherchés, indexés par cleabs."""

    geometry_column = get_geometry_column(conn, table_name)
    columns = get_layer_columns(conn, table_name)

    if "cleabs" not in columns:
        raise RuntimeError(
            f"Colonne cleabs absente de la couche {table_name}"
        )

    result: dict[str, list[dict[str, Any]]] = {}

    if not identifiers:
        return result

    identifiers_list = list(identifiers)

    for start in range(0, len(identifiers_list), 500):
        batch = identifiers_list[start:start + 500]
        placeholders = ",".join("?" for _ in batch)

        sql = f"""
            SELECT
                cleabs,
                {quote_identifier(geometry_column)}
            FROM {quote_identifier(table_name)}
            WHERE cleabs IN ({placeholders})
        """

        for cleabs, geometry_blob in conn.execute(sql, batch):
            if geometry_blob is None:
                z = None
                geometry_status = "GEOMETRIE_ABSENTE"
            else:
                try:
                    if geometry_type == "POINT":
                        z = extract_z(geometry_blob, "POINT")
                    else:
                        # Le Z des lignes sera extrait selon l'extrémité.
                        z = geometry_blob
                    geometry_status = (
                        "Z_ABSENT"
                        if z is None
                        else "OK"
                    )
                except Exception as exc:
                    z = None
                    geometry_status = f"ERREUR_GEOMETRIE: {exc}"

            result.setdefault(cleabs, []).append({
                "z": z,
                "geometry_blob": (
                    z if geometry_type == "LINESTRING" else None
                ),
                "geometry_status": geometry_status,
            })

    return result


# =============================================================================
# EXECUTION
# =============================================================================

def main() -> None:

    if not GPKG_PATH.exists():
        raise FileNotFoundError(f"GeoPackage introuvable : {GPKG_PATH}")

    if not INPUT_CSV.exists():
        raise FileNotFoundError(f"CSV d'entrée introuvable : {INPUT_CSV}")

    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)

    with INPUT_CSV.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        reader = csv.DictReader(file, delimiter=";")
        rows = list(reader)

    required = {
        "extremite",
        "cleabs_troncon",
        "cleabs_noeud",
        "z_troncon",
        "z_noeud",
    }

    if not rows or not required.issubset(rows[0].keys()):
        raise RuntimeError(
            "CSV invalide : colonnes attendues : "
            + ", ".join(sorted(required))
        )

    troncon_ids = {
        row["cleabs_troncon"].strip()
        for row in rows
    }

    noeud_ids = {
        row["cleabs_noeud"].strip()
        for row in rows
    }

    print(f"Correspondances à contrôler : {len(rows)}")
    print(f"Tronçons distincts : {len(troncon_ids)}")
    print(f"Nœuds distincts : {len(noeud_ids)}")

    # Connexion strictement en lecture seule.
    uri = GPKG_PATH.resolve().as_uri() + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True)

    try:
        troncons = load_objects(
            conn,
            LAYER_TRONCON,
            "LINESTRING",
            troncon_ids,
        )

        noeuds = load_objects(
            conn,
            LAYER_NOEUD,
            "POINT",
            noeud_ids,
        )

        output_rows = []

        for row in rows:
            extremite = row["extremite"].strip()
            troncon_id = row["cleabs_troncon"].strip()
            noeud_id = row["cleabs_noeud"].strip()

            silver_z_troncon = float(row["z_troncon"])
            silver_z_noeud = float(row["z_noeud"])

            troncon_matches = troncons.get(troncon_id, [])
            noeud_matches = noeuds.get(noeud_id, [])

            if not troncon_matches:
                z_source_troncon = None
                statut_troncon = "ABSENT_GEOPACKAGE"
            elif len(troncon_matches) > 1:
                z_source_troncon = None
                statut_troncon = "DOUBLON_CLEABS_GEOPACKAGE"
            else:
                try:
                    blob = troncon_matches[0]["geometry_blob"]
                    z_source_troncon = extract_line_endpoint_z(
                        blob,
                        extremite,
                    )
                    statut_troncon = (
                        "Z_ABSENT"
                        if z_source_troncon is None
                        else "PRESENT"
                    )
                except Exception as exc:
                    z_source_troncon = None
                    statut_troncon = f"ERREUR: {exc}"

            if not noeud_matches:
                z_source_noeud = None
                statut_noeud = "ABSENT_GEOPACKAGE"
            elif len(noeud_matches) > 1:
                z_source_noeud = None
                statut_noeud = "DOUBLON_CLEABS_GEOPACKAGE"
            else:
                z_source_noeud = noeud_matches[0]["z"]
                statut_noeud = noeud_matches[0]["geometry_status"]

            ecart_source = None
            if (
                z_source_troncon is not None
                and z_source_noeud is not None
            ):
                ecart_source = abs(
                    z_source_troncon - z_source_noeud
                )

            output_rows.append({
                "extremite": extremite,
                "cleabs_troncon": troncon_id,
                "cleabs_noeud": noeud_id,
                "z_silver_troncon": silver_z_troncon,
                "z_source_troncon": z_source_troncon,
                "z_silver_noeud": silver_z_noeud,
                "z_source_noeud": z_source_noeud,
                "ecart_z_source": ecart_source,
                "statut_troncon": statut_troncon,
                "statut_noeud": statut_noeud,
                "conformite_troncon": (
                    z_source_troncon == silver_z_troncon
                    if z_source_troncon is not None
                    else None
                ),
                "conformite_noeud": (
                    z_source_noeud == silver_z_noeud
                    if z_source_noeud is not None
                    else None
                ),
            })

        fieldnames = list(output_rows[0].keys())

        with OUTPUT_CSV.open(
            "w",
            encoding="utf-8-sig",
            newline="",
        ) as file:
            writer = csv.DictWriter(
                file,
                fieldnames=fieldnames,
                delimiter=";",
            )
            writer.writeheader()
            writer.writerows(output_rows)

        print()
        print("AUDIT TERMINE")
        print(f"Lignes contrôlées : {len(output_rows)}")
        print(
            "Tronçons présents :",
            sum(r["statut_troncon"] == "PRESENT" for r in output_rows),
        )
        print(
            "Nœuds présents :",
            sum(r["statut_noeud"] == "OK" for r in output_rows),
        )
        print(
            "Tronçons conformes à Silver :",
            sum(r["conformite_troncon"] is True for r in output_rows),
        )
        print(
            "Nœuds conformes à Silver :",
            sum(r["conformite_noeud"] is True for r in output_rows),
        )
        print(f"Résultat : {OUTPUT_CSV}")

    finally:
        conn.close()


if __name__ == "__main__":
    main()
