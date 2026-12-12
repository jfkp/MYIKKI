
from pathlib import Path
import csv
import sqlite3

GPKG_PATH = Path(
    r"C:\ban-geolocalisation\data\bronze\bdtopo\extracted"
    r"\8cea3d9c-e991-4484-b768-7df85f32e1c8"
    r"\34\BDTOPO_3-5_TOUSTHEMES_GPKG_LAMB93_D034_2026-09-15"
    r"\BDTOPO\1_DONNEES_LIVRAISON_2026-09-00216"
    r"\BDT_3-5_GPKG_LAMB93_D034_ED2026-09-15"
    r"\BDT_3-5_GPKG_LAMB93_D034-ED2026-09-15.gpkg"
)

AUDIT_DIR = Path(
    r"C:\ban-geolocalisation\data\bronze\bdtopo\audit"
)

CSV_PATH = AUDIT_DIR / "references_troncons_absentes.csv"
OUTPUT_PATH = AUDIT_DIR / "audit_troncons_geopackage.csv"

LAYER = "troncon_de_route"


def main():
    if not GPKG_PATH.exists():
        raise FileNotFoundError(GPKG_PATH)

    if not CSV_PATH.exists():
        raise FileNotFoundError(CSV_PATH)

    with CSV_PATH.open(
        "r", encoding="utf-8-sig", newline=""
    ) as f:
        reader = csv.DictReader(f, delimiter=";")
        references = {
            row["cleabs_troncon"].strip()
            for row in reader
            if row.get("cleabs_troncon", "").strip()
        }

    print(f"Références distinctes à contrôler : {len(references)}")

    connection = sqlite3.connect(
        f"file:{GPKG_PATH.as_posix()}?mode=ro",
        uri=True
    )

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT table_name
            FROM gpkg_contents
            WHERE table_name = ?
        """, (LAYER,))

        if cursor.fetchone() is None:
            raise RuntimeError(f"Couche absente : {LAYER}")

        cursor.execute(f'PRAGMA table_info("{LAYER}")')
        columns = {row[1] for row in cursor.fetchall()}

        if "cleabs" not in columns:
            raise RuntimeError("Colonne cleabs absente")

        found = set()
        refs = sorted(references)

        for start in range(0, len(refs), 500):
            batch = refs[start:start + 500]
            placeholders = ",".join("?" for _ in batch)

            cursor.execute(
                f"""
                SELECT cleabs
                FROM "{LAYER}"
                WHERE cleabs IN ({placeholders})
                """,
                batch
            )

            found.update(row[0] for row in cursor.fetchall())

        AUDIT_DIR.mkdir(parents=True, exist_ok=True)

        with OUTPUT_PATH.open(
            "w", encoding="utf-8-sig", newline=""
        ) as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow([
                "cleabs_troncon",
                "statut_geopackage"
            ])

            for ref in sorted(references):
                status = "PRESENT" if ref in found else "ABSENT"
                writer.writerow([ref, status])

        print("\n=== BILAN AUDIT SOURCE ===")
        print(f"Références contrôlées : {len(references)}")
        print(f"Présentes dans GPKG   : {len(found)}")
        print(f"Absentes du GPKG      : {len(references) - len(found)}")
        print(f"Résultats détaillés   : {OUTPUT_PATH}")

    finally:
        connection.close()


if __name__ == "__main__":
    main()
