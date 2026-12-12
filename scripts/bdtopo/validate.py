from __future__ import annotations

from pathlib import Path, PurePosixPath
from typing import Any
import py7zr
import pyogrio


def inspect_archive(archive_path: Path, expected_gpkg: str) -> dict[str, Any]:
    """Contrôle l'intégrité 7z et repère le GeoPackage attendu."""
    archive_path = Path(archive_path)
    if not archive_path.is_file():
        raise FileNotFoundError(f"Archive absente : {archive_path}")
    if archive_path.stat().st_size <= 0:
        raise ValueError("Archive vide.")

    with py7zr.SevenZipFile(archive_path, mode="r") as archive:
        names = archive.getnames()
        matches = [
            name for name in names
            if PurePosixPath(name.replace("\\", "/")).name == expected_gpkg
        ]
        if len(matches) != 1:
            raise ValueError(
                f"GeoPackage attendu {expected_gpkg!r} : "
                f"{len(matches)} occurrence(s) trouvée(s) dans l'archive."
            )
        # test() décompresse et vérifie les CRC ; retourne None ou un nom d'erreur
        test_result = archive.test()
        if test_result is not None:
            raise ValueError(f"Échec du contrôle d'intégrité 7z : {test_result!r}")

    return {
        "archive_valid": True,
        "archive_member_count": len(names),
        "gpkg_member": matches[0],
        "archive_size_bytes": archive_path.stat().st_size,
    }


def extract_geopackage(
    archive_path: Path,
    extraction_dir: Path,
    gpkg_member: str,
    expected_gpkg: str,
) -> Path:
    """Extrait uniquement le GeoPackage attendu et contrôle le chemin obtenu."""
    archive_path = Path(archive_path)
    extraction_dir = Path(extraction_dir)
    extraction_dir.mkdir(parents=True, exist_ok=True)

    with py7zr.SevenZipFile(archive_path, mode="r") as archive:
        archive.extract(path=extraction_dir, targets=[gpkg_member])

    candidates = [
        p for p in extraction_dir.rglob(expected_gpkg)
        if p.is_file()
    ]
    if len(candidates) != 1:
        raise ValueError(
            f"Après extraction, {len(candidates)} fichier(s) "
            f"{expected_gpkg!r} trouvé(s), un seul attendu."
        )

    gpkg_path = candidates[0].resolve()
    root = extraction_dir.resolve()
    if root not in gpkg_path.parents:
        raise ValueError("Le GeoPackage extrait sort du répertoire d'extraction.")
    if gpkg_path.stat().st_size <= 0:
        raise ValueError("GeoPackage extrait vide.")
    return gpkg_path


def validate_geopackage(
    gpkg_path: Path,
    expected_layers: list[str],
    expected_crs: str = "EPSG:2154",
) -> dict[str, Any]:
    """Vérifie l'ouverture du GPKG, l'inventaire complet et le CRS."""
    gpkg_path = Path(gpkg_path)
    if not gpkg_path.is_file():
        raise FileNotFoundError(f"GeoPackage absent : {gpkg_path}")

    listed = pyogrio.list_layers(gpkg_path)
    actual_layers = [str(row[0]) for row in listed]
    actual_set = set(actual_layers)
    expected_set = set(expected_layers)

    missing = sorted(expected_set - actual_set)
    unexpected = sorted(actual_set - expected_set)
    if missing:
        raise ValueError(f"Couches attendues absentes du GeoPackage : {missing}")
    # Un GeoPackage IGN peut contenir des tables techniques ou de métadonnées
    # supplémentaires (ex. layer_styles, info_metadonnees). Elles ne sont pas
    # des couches métier du contrat et ne doivent pas invalider le produit.

    layer_details: dict[str, Any] = {}
    for layer_name in expected_layers:
        info = pyogrio.read_info(gpkg_path, layer=layer_name)
        crs = info.get("crs")
        if crs and str(crs).upper() != expected_crs.upper():
            # Les CRS peuvent être rendus sous forme WKT ou nom long :
            # on demande à pyogrio/GDAL l'autorité EPSG.
            from pyproj import CRS
            authority = CRS.from_user_input(crs).to_authority()
            actual_auth = f"{authority[0]}:{authority[1]}" if authority else str(crs)
            if actual_auth.upper() != expected_crs.upper():
                raise ValueError(
                    f"CRS inattendu pour {layer_name}: {actual_auth}, "
                    f"attendu {expected_crs}"
                )

        layer_details[layer_name] = {
            "geometry_type": info.get("geometry_type"),
            "crs": str(crs) if crs else None,
            "feature_count": int(info.get("features") or 0),
        }

    return {
        "geopackage_valid": True,
        "geopackage_size_bytes": gpkg_path.stat().st_size,
        "expected_layer_count": len(expected_layers),
        "actual_layer_count": len(actual_layers),
        "unexpected_auxiliary_layers": unexpected,
        "layers": layer_details,
    }
