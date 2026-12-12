import sqlite3

gpkg = r"C:\ban-geolocalisation\data\bronze\bdtopo\extracted\8cea3d9c-e991-4484-b768-7df85f32e1c8\34\BDTOPO_3-5_TOUSTHEMES_GPKG_LAMB93_D034_2026-09-15\BDTOPO\1_DONNEES_LIVRAISON_2026-09-00216\BDT_3-5_GPKG_LAMB93_D034_ED2026-09-15\BDT_3-5_GPKG_LAMB93_D034-ED2026-09-15.gpkg"

conn = sqlite3.connect(f"file:{gpkg}?mode=ro", uri=True)

rows = conn.execute("""
    SELECT table_name, data_type, srs_id
    FROM gpkg_contents
    WHERE table_name LIKE '%transition%'
       OR table_name LIKE '%entite%'
    ORDER BY table_name
""").fetchall()

print("Couches candidates dans le GeoPackage :")
for row in rows:
    print(row)

conn.close()