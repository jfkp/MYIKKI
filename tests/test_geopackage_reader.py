from __future__ import annotations

import sqlite3
import struct
from pathlib import Path

import pytest

from scripts.ingestion.readers.geopackage_reader import (
    GeoPackageReader,
    decode_gpkg_geometry,
    inspect_wkb,
)


def _gpkg_blob(wkb: bytes, srid: int = 2154) -> bytes:
    # GeoPackage header: magic, version, flags (little endian, no envelope), SRS ID.
    return b"GP" + bytes((0, 1)) + struct.pack("<i", srid) + wkb


def _create_gpkg(path: Path) -> None:
    conn = sqlite3.connect(path)
    try:
        conn.executescript(
            """
            CREATE TABLE gpkg_contents (
                table_name TEXT PRIMARY KEY, data_type TEXT, identifier TEXT,
                description TEXT, last_change TEXT, min_x REAL, min_y REAL,
                max_x REAL, max_y REAL, srs_id INTEGER
            );
            CREATE TABLE gpkg_geometry_columns (
                table_name TEXT, column_name TEXT, geometry_type_name TEXT,
                srs_id INTEGER, z TINYINT, m TINYINT,
                PRIMARY KEY (table_name, column_name)
            );
            CREATE TABLE batiment (
                fid INTEGER PRIMARY KEY,
                cleabs TEXT,
                nature TEXT,
                geometrie BLOB
            );
            INSERT INTO gpkg_contents(table_name, data_type, identifier, srs_id)
            VALUES ('batiment', 'features', 'batiment', 2154);
            INSERT INTO gpkg_geometry_columns
            VALUES ('batiment', 'geometrie', 'POINT', 2154, 0, 0);
            """
        )
        point_wkb = struct.pack("<BI2d", 1, 1, 123.5, 456.25)
        conn.execute(
            "INSERT INTO batiment(fid, cleabs, nature, geometrie) VALUES (?, ?, ?, ?)",
            (7, "ID-001", "Indifférenciée", _gpkg_blob(point_wkb)),
        )
        conn.execute(
            "INSERT INTO batiment(fid, cleabs, nature, geometrie) VALUES (?, ?, ?, ?)",
            (8, "ID-002", None, None),
        )
        conn.commit()
    finally:
        conn.close()


def test_decode_gpkg_geometry_and_wkb_dimensions():
    wkb = struct.pack("<BI2d", 1, 1, 10.0, 20.0)
    decoded, srid, empty = decode_gpkg_geometry(_gpkg_blob(wkb))
    assert decoded == wkb
    assert srid == 2154
    assert empty is False
    assert inspect_wkb(decoded) == {
        "geometry_type": "Point",
        "has_z": False,
        "has_m": False,
        "has_srid": False,
    }


def test_reader_streams_rows_and_preserves_fid_and_null_geometry(tmp_path: Path):
    gpkg = tmp_path / "sample.gpkg"
    _create_gpkg(gpkg)

    rows = list(GeoPackageReader("batiment", expected_srid=2154).read(gpkg))

    assert len(rows) == 2
    assert rows[0]["fid"] == 7
    assert rows[0]["cleabs"] == "ID-001"
    assert rows[0]["properties"]["nature"] == "Indifférenciée"
    assert inspect_wkb(rows[0]["geometry"])["geometry_type"] == "Point"
    assert rows[0]["geometry_srid"] == 2154
    assert rows[1]["fid"] == 8
    assert rows[1]["geometry"] is None


def test_reader_rejects_wrong_expected_srid(tmp_path: Path):
    gpkg = tmp_path / "sample.gpkg"
    _create_gpkg(gpkg)
    with pytest.raises(ValueError, match="SRID GeoPackage inattendu"):
        list(GeoPackageReader("batiment", expected_srid=4326).read(gpkg))
