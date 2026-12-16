from __future__ import annotations

import sqlite3
import struct
from pathlib import Path
from typing import Any, Iterator


_ENVELOPE_DOUBLES = {0: 0, 1: 4, 2: 6, 3: 6, 4: 8}
_WKB_TYPES = {
    1: "Point",
    2: "LineString",
    3: "Polygon",
    4: "MultiPoint",
    5: "MultiLineString",
    6: "MultiPolygon",
    7: "GeometryCollection",
}


def _quote_identifier(value: str) -> str:
    if not value or "\x00" in value:
        raise ValueError(f"Identifiant SQLite invalide : {value!r}.")
    return '"' + value.replace('"', '""') + '"'


def decode_gpkg_geometry(blob: bytes) -> tuple[bytes, int, bool]:
    """Extrait le WKB du GeoPackage sans convertir la géométrie.

    Retourne (wkb, srs_id, empty_flag). Le WKB et ses dimensions Z/M sont
    conservés octet pour octet.
    """
    if not isinstance(blob, (bytes, bytearray, memoryview)):
        raise TypeError("La géométrie GeoPackage doit être un BLOB.")
    data = bytes(blob)
    if len(data) < 8 or data[:2] != b"GP":
        raise ValueError("En-tête de géométrie GeoPackage invalide.")
    version = data[2]
    if version != 0:
        raise ValueError(f"Version d'en-tête GeoPackage non supportée : {version}.")
    flags = data[3]
    byte_order = "<" if (flags & 0x01) else ">"
    envelope_indicator = (flags >> 1) & 0x07
    if envelope_indicator not in _ENVELOPE_DOUBLES:
        raise ValueError(f"Indicateur d'enveloppe GeoPackage invalide : {envelope_indicator}.")
    srs_id = struct.unpack(byte_order + "i", data[4:8])[0]
    envelope_size = _ENVELOPE_DOUBLES[envelope_indicator] * 8
    wkb_offset = 8 + envelope_size
    if len(data) <= wkb_offset:
        raise ValueError("Géométrie GeoPackage sans WKB.")
    return data[wkb_offset:], srs_id, bool(flags & 0x10)


def inspect_wkb(wkb: bytes) -> dict[str, Any]:
    """Lit le type et les dimensions du WKB ISO/EWKB sans décoder ses coordonnées."""
    if len(wkb) < 5:
        raise ValueError("WKB trop court.")
    byte_order = wkb[0]
    if byte_order not in (0, 1):
        raise ValueError("Ordre des octets WKB invalide.")
    endian = "<" if byte_order == 1 else ">"
    raw_type = struct.unpack(endian + "I", wkb[1:5])[0]
    has_z = bool(raw_type & 0x80000000)
    has_m = bool(raw_type & 0x40000000)
    has_srid = bool(raw_type & 0x20000000)
    base_type = raw_type & 0x1FFFFFFF
    if base_type >= 3000:
        base_type -= 3000
        has_z, has_m = True, True
    elif base_type >= 2000:
        base_type -= 2000
        has_m = True
    elif base_type >= 1000:
        base_type -= 1000
        has_z = True
    geometry_type = _WKB_TYPES.get(base_type)
    if geometry_type is None:
        raise ValueError(f"Type WKB non pris en charge : {base_type}.")
    return {
        "geometry_type": geometry_type,
        "has_z": has_z,
        "has_m": has_m,
        "has_srid": has_srid,
    }


class GeoPackageReader:
    """Lecteur GeoPackage streaming, fondé sur SQLite et préservant le WKB source.

    Une instance correspond à une couche logique d'un GeoPackage physique.
    Les géométries sont retournées en WKB brut, sans passage par Shapely/GeoJSON.
    """

    def __init__(
        self,
        layer_name: str,
        expected_srid: int | None = None,
        expected_geometry_types: list[str] | None = None,
        expected_has_z: bool | None = None,
        expected_has_m: bool | None = None,
        expected_geometry_column: str | None = None,
        expected_fid_column: str = "fid",
    ) -> None:
        if not isinstance(layer_name, str) or not layer_name.strip():
            raise ValueError("layer_name doit être une chaîne non vide.")
        self.layer_name = layer_name.strip()
        self.expected_srid = expected_srid
        self.expected_geometry_types = [x.casefold() for x in expected_geometry_types or []]
        self.expected_has_z = expected_has_z
        self.expected_has_m = expected_has_m
        self.expected_geometry_column = expected_geometry_column
        self.expected_fid_column = expected_fid_column

    def read(self, path: Path, compression: str = "none") -> Iterator[dict[str, Any]]:
        if compression not in {"none", "", None}:
            raise ValueError(f"Compression GeoPackage non supportée : {compression!r}.")
        path = Path(path)
        if not path.is_file():
            raise FileNotFoundError(f"GeoPackage introuvable : {path}")

        uri = path.resolve().as_uri() + "?mode=ro"
        connection = sqlite3.connect(uri, uri=True)
        connection.row_factory = sqlite3.Row
        try:
            connection.execute("PRAGMA query_only = ON")
            metadata = connection.execute(
                """SELECT column_name, srs_id, geometry_type_name, z, m
                   FROM gpkg_geometry_columns WHERE table_name = ?""",
                (self.layer_name,),
            ).fetchone()
            if metadata is None:
                raise ValueError(
                    f"Couche {self.layer_name!r} absente de gpkg_geometry_columns."
                )
            geometry_column = str(metadata["column_name"])
            if self.expected_geometry_column and geometry_column != self.expected_geometry_column:
                raise ValueError(
                    f"Colonne géométrique GeoPackage inattendue pour {self.layer_name}: "
                    f"{geometry_column!r}, attendue {self.expected_geometry_column!r}."
                )
            layer_srid = int(metadata["srs_id"])
            metadata_type = str(metadata["geometry_type_name"]).casefold()
            if self.expected_geometry_types and metadata_type not in self.expected_geometry_types:
                raise ValueError(
                    f"Type géométrique GeoPackage inattendu pour {self.layer_name}: "
                    f"{metadata_type!r}, attendu {self.expected_geometry_types}."
                )
            metadata_has_z = int(metadata["z"]) != 0
            metadata_has_m = int(metadata["m"]) != 0
            if self.expected_has_z is not None and metadata_has_z != self.expected_has_z:
                raise ValueError(f"Dimension Z des métadonnées GeoPackage incohérente pour {self.layer_name}.")
            if self.expected_has_m is not None and metadata_has_m != self.expected_has_m:
                raise ValueError(f"Dimension M des métadonnées GeoPackage incohérente pour {self.layer_name}.")
            if self.expected_srid is not None and layer_srid != self.expected_srid:
                raise ValueError(
                    f"SRID GeoPackage inattendu pour {self.layer_name}: "
                    f"{layer_srid}, attendu {self.expected_srid}."
                )

            table_info = connection.execute(
                f"PRAGMA table_info({_quote_identifier(self.layer_name)})"
            ).fetchall()
            if not table_info:
                raise ValueError(f"Table SQLite de couche absente : {self.layer_name!r}.")
            primary_keys = [row["name"] for row in table_info if int(row["pk"] or 0) > 0]
            fid_column = primary_keys[0] if primary_keys else None
            if fid_column is None:
                raise ValueError(f"Clé technique primaire absente dans la couche {self.layer_name!r}.")
            if self.expected_fid_column and fid_column != self.expected_fid_column:
                raise ValueError(
                    f"Identifiant technique inattendu dans {self.layer_name}: "
                    f"{fid_column!r}, attendu {self.expected_fid_column!r}."
                )
            columns = [row["name"] for row in table_info]
            query = f"SELECT * FROM {_quote_identifier(self.layer_name)}"
            cursor = connection.execute(query)
            for row in cursor:
                feature = {name: row[name] for name in columns if name != geometry_column}
                raw_geometry = row[geometry_column]
                if raw_geometry is None:
                    feature["geometry"] = None
                    feature["geometry_srid"] = layer_srid
                else:
                    wkb, actual_srid, _empty = decode_gpkg_geometry(raw_geometry)
                    if actual_srid != layer_srid:
                        raise ValueError(
                            f"SRID de géométrie incohérent dans {self.layer_name}: "
                            f"en-tête={actual_srid}, métadonnées={layer_srid}."
                        )
                    feature["geometry"] = wkb
                    feature["geometry_srid"] = actual_srid
                if fid_column is not None:
                    feature["fid"] = row[fid_column]
                feature["properties"] = {
                    name: row[name] for name in columns if name != geometry_column
                }
                yield feature
        finally:
            connection.close()
