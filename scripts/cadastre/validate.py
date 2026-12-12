
from __future__ import annotations

import gzip
import hashlib
import logging
import zlib

from pathlib import Path
from typing import Any

import ijson

logger = logging.getLogger(__name__)

CHUNK_SIZE = 1024 * 1024

GEOJSON_GEOMETRY_TYPES = {
    "Point",
    "MultiPoint",
    "LineString",
    "MultiLineString",
    "Polygon",
    "MultiPolygon",
    "GeometryCollection",
}


class ValidationError(Exception):
    """Erreur de validation d'un fichier Cadastre."""


def validate_file_exists(path: Path) -> None:
    """Vérifie que le fichier existe et n'est pas vide."""

    if not path.exists():
        raise ValidationError(f"Fichier absent : {path}")

    if not path.is_file():
        raise ValidationError(
            f"Le chemin n'est pas un fichier : {path}"
        )

    if path.stat().st_size == 0:
        raise ValidationError(
            f"Fichier vide : {path}"
        )


def calculate_sha256(path: Path) -> str:
    """Calcule le SHA-256 du fichier compressé."""

    digest = hashlib.sha256()

    with path.open("rb") as source:
        for chunk in iter(
            lambda: source.read(CHUNK_SIZE),
            b"",
        ):
            digest.update(chunk)

    return digest.hexdigest()


def validate_gzip(path: Path) -> int:
    """
    Vérifie l'intégrité du flux gzip par lecture complète.

    Retourne la taille décompressée en octets.
    """

    uncompressed_size = 0

    try:
        with gzip.open(path, "rb") as source:
            for chunk in iter(
                lambda: source.read(CHUNK_SIZE),
                b"",
            ):
                uncompressed_size += len(chunk)

    except (OSError, EOFError, zlib.error) as exc:
        raise ValidationError(
            f"Fichier gzip invalide : {exc}"
        ) from exc

    if uncompressed_size == 0:
        raise ValidationError(
            "Le contenu décompressé est vide."
        )

    return uncompressed_size


def validate_geojson_root(path: Path) -> None:
    """
    Vérifie la structure racine du GeoJSON en flux.

    Vérifie :
    - racine JSON de type objet ;
    - type = FeatureCollection ;
    - présence d'un tableau features.

    Le parcours complet par ijson.parse vérifie également
    la syntaxe JSON jusqu'à la fin du document.
    """

    root_is_object = False
    feature_collection_found = False
    features_array_found = False

    try:
        with gzip.open(path, "rb") as source:
            for prefix, event, value in ijson.parse(source):

                if prefix == "" and event == "start_map":
                    root_is_object = True

                elif prefix == "type" and event == "string":
                    if value == "FeatureCollection":
                        feature_collection_found = True

                elif prefix == "features" and event == "start_array":
                    features_array_found = True

    except (OSError, EOFError, zlib.error, ijson.JSONError) as exc:
        raise ValidationError(
            f"Structure JSON invalide : {exc}"
        ) from exc

    if not root_is_object:
        raise ValidationError(
            "La racine GeoJSON doit être un objet JSON."
        )

    if not feature_collection_found:
        raise ValidationError(
            "Le type GeoJSON doit être FeatureCollection."
        )

    if not features_array_found:
        raise ValidationError(
            "La propriété 'features' doit être un tableau."
        )


def validate_feature(
    feature: Any,
    index: int,
) -> int:
    """
    Vérifie une Feature GeoJSON.

    Retourne 1 si sa géométrie est nulle, sinon 0.
    """

    if not isinstance(feature, dict):
        raise ValidationError(
            f"Feature {index} : un objet JSON était attendu."
        )

    if feature.get("type") != "Feature":
        raise ValidationError(
            f"Feature {index} : type différent de Feature."
        )

    if "properties" not in feature:
        raise ValidationError(
            f"Feature {index} : propriété 'properties' absente."
        )

    properties = feature["properties"]

    if properties is not None and not isinstance(properties, dict):
        raise ValidationError(
            f"Feature {index} : properties doit être un objet ou null."
        )

    if "geometry" not in feature:
        raise ValidationError(
            f"Feature {index} : propriété 'geometry' absente."
        )

    geometry = feature["geometry"]

    if geometry is None:
        return 1

    if not isinstance(geometry, dict):
        raise ValidationError(
            f"Feature {index} : geometry doit être un objet ou null."
        )

    geometry_type = geometry.get("type")

    if (
        not isinstance(geometry_type, str)
        or geometry_type not in GEOJSON_GEOMETRY_TYPES
    ):
        raise ValidationError(
            f"Feature {index} : type de géométrie invalide "
            f"({geometry_type!r})."
        )

    if geometry_type == "GeometryCollection":
        if not isinstance(geometry.get("geometries"), list):
            raise ValidationError(
                f"Feature {index} : geometries doit être un tableau."
            )

    elif "coordinates" not in geometry:
        raise ValidationError(
            f"Feature {index} : coordonnées absentes."
        )

    return 0


def validate_geojson(path: Path) -> dict[str, Any]:
    """
    Valide un GeoJSON gzip sans charger le document complet
    en mémoire.

    Les features sont lues et contrôlées une par une.
    """

    validate_geojson_root(path)

    feature_count = 0
    null_geometry_count = 0

    try:
        with gzip.open(path, "rb") as source:
            for index, feature in enumerate(
                ijson.items(source, "features.item")
            ):
                null_geometry_count += validate_feature(
                    feature,
                    index,
                )
                feature_count += 1

    except (OSError, EOFError, zlib.error, ijson.JSONError) as exc:
        raise ValidationError(
            f"Erreur pendant le parcours des features : {exc}"
        ) from exc

    return {
        "feature_count": feature_count,
        "null_geometry_count": null_geometry_count,
    }


def validate_dataset(path: Path) -> dict[str, Any]:
    """
    Exécute l'ensemble des contrôles physiques et GeoJSON.

    Lève ValidationError au premier échec.
    """

    logger.info(
        "Validation du fichier : %s",
        path.name,
    )

    validate_file_exists(path)

    compressed_size = path.stat().st_size

    uncompressed_size = validate_gzip(path)

    sha256 = calculate_sha256(path)

    geojson_stats = validate_geojson(path)

    result = {
        "file_exists": True,
        "gzip_valid": True,
        "json_valid": True,
        "geojson_valid": True,
        "file_size_bytes": compressed_size,
        "uncompressed_size_bytes": uncompressed_size,
        "sha256": sha256,
        **geojson_stats,
    }

    logger.info(
        "Validation réussie : %s | %s features | SHA256=%s",
        path.name,
        geojson_stats["feature_count"],
        sha256,
    )

    return result
