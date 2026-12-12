
from pathlib import Path
import csv
import sqlite3
from urllib.parse import quote

# ============================================================
# AUDIT SOURCE BD TOPO — NOEUDS HYDROGRAPHIQUES
# ============================================================

ROOT = Path(r"C:\ban-geolocalisation")

INPUT_FILE = (
    ROOT / "data" / "bronze" / "bdtopo" / "audit"
    / "references_noeuds_absentes.csv"
)

OUTPUT_FILE = (
    ROOT / "data" / "bronze" / "bdtopo" / "audit"
    / "audit_noeuds_geopackage.csv"
)

GPKG = Path(
    r"C:\ban-geolocalisation\data\bronze\bdtopo\extracted"
    r"\8cea3d9c-e991-4484-b768-7df85f32e1c8\34"
    r"\BDTOPO_3-5_TOUSTHEMES_GPKG_LAMB93_D034_2026-09-15"
    r"\BDTOPO\1_DONNEES_LIVRAISON_2026-09-00216"
    r"\BDT_3-5_GPKG_LAMB93_D034_ED2026-09-15"
    r"\BDT_3-5_GPKG_LAMB93_D034-ED2026-09-15.gpkg"
)

LAYER = "noeud_hydrographique"
ID_COLUMN = "cleabs"
BATCH_SIZE = 500


def read_input():
    """Lit les identifiants depuis le fichier TSV ou CSV."""

    with INPUT_FILE.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as f:

        sample = f.read(4096)
        f.seek(0)

        delimiter = "\t" if "\t" in sample else ";"

        reader = csv.DictReader(f, delimiter=delimiter)

        if not reader.fieldnames or "ref_noeud" not in reader.fieldnames:
            raise ValueError(
                f"Colonne ref_noeud absente. Colonnes trouvées : "
                f"{reader.fieldnames}"
            )

        refs = {}

        for row in reader:
            ref = (row.get("ref_noeud") or "").strip()
            extremites = (row.get("extremites") or "").strip()

            if ref:
                refs[ref] = extremites

    return refs


def main():

    if not INPUT_FILE.exists():
        raise FileNotFoundError(INPUT_FILE)

    if not GPKG.exists():
        raise FileNotFoundError(GPKG)

    refs = read_input()
    identifiers = sorted(refs.keys())

    print(f"Identifiants distincts à contrôler : {len(identifiers)}")

    if not identifiers:
        print("Aucun identifiant à contrôler.")
        return

    # Connexion SQLite strictement en lecture seule
    uri = "file:" + quote(GPKG.as_posix(), safe="/:") + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True)

    try:
        # Vérifier la présence de la couche
        layer_exists = conn.execute(
            """
            SELECT 1
            FROM gpkg_contents
            WHERE table_name = ?
            """,
            (LAYER,)
        ).fetchone()

        if not layer_exists:
            raise RuntimeError(
                f"Couche {LAYER} absente du GeoPackage."
            )

        # Vérifier la colonne cleabs
        columns = {
            row[1]
            for row in conn.execute(
                f'PRAGMA table_info("{LAYER}")'
            ).fetchall()
        }

        if ID_COLUMN not in columns:
            raise RuntimeError(
                f"Colonne {ID_COLUMN} absente de {LAYER}. "
                f"Colonnes disponibles : {sorted(columns)}"
            )

        found = {}

        for start in range(0, len(identifiers), BATCH_SIZE):
            batch = identifiers[start:start + BATCH_SIZE]

            placeholders = ",".join("?" for _ in batch)

            sql = f"""
                SELECT "{ID_COLUMN}", COUNT(*)
                FROM "{LAYER}"
                WHERE "{ID_COLUMN}" IN ({placeholders})
                GROUP BY "{ID_COLUMN}"
            """

            for ref, count in conn.execute(sql, batch):
                found[ref] = count

    finally:
        conn.close()

    present = 0
    absent = 0
    duplicated = 0

    with OUTPUT_FILE.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as f:

        writer = csv.writer(f, delimiter=";")

        writer.writerow([
            "ref_noeud",
            "extremites",
            "statut_geopackage",
            "nb_occurrences_gpkg"
        ])

        for ref in identifiers:
            count = found.get(ref, 0)

            if count == 0:
                status = "ABSENT"
                absent += 1
            elif count == 1:
                status = "PRESENT"
                present += 1
            else:
                status = "PRESENT_DUPLIQUE"
                present += 1
                duplicated += 1

            writer.writerow([
                ref,
                refs[ref],
                status,
                count
            ])

    print("\n=== BILAN AUDIT SOURCE ===")
    print(f"Références contrôlées : {len(identifiers)}")
    print(f"Présentes dans GPKG   : {present}")
    print(f"Absentes du GPKG      : {absent}")
    print(f"Identifiants dupliqués: {duplicated}")
    print(f"Résultats détaillés   : {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
