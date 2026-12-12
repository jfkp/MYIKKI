
from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from urllib.parse import urlparse

import requests

logger = logging.getLogger(__name__)


@dataclass
class LayerAvailability:
    department: str
    layer: str
    url: str
    available: bool
    status_code: int | None = None
    error: str | None = None


def build_layer_url(
    base_url: str,
    vintage: str,
    department: str,
    layer: str,
    file_format: str = "geojson",
) -> str:
    """
    Construit l'URL d'un fichier cadastral Etalab.

    Exemple :
    .../2026-09-01/geojson/departements/34/
    cadastre-34-parcelles.json.gz
    """
    department = str(department).strip().upper()

    if not department:
        raise ValueError("Le code départemental est obligatoire.")

    return (
        f"{base_url.rstrip('/')}/"
        f"{vintage}/"
        f"{file_format}/departements/{department}/"
        f"cadastre-{department}-{layer}.json.gz"
    )


def _extract_department_and_layer(url: str) -> tuple[str, str]:
    """
    Extrait le département et la couche depuis une URL Etalab.
    """
    parts = urlparse(url).path.strip("/").split("/")

    department = ""
    layer = ""

    if "departements" in parts:
        index = parts.index("departements")

        if index + 1 < len(parts):
            department = parts[index + 1]

    if parts:
        filename = parts[-1]

        if department:
            prefix = f"cadastre-{department}-"
            layer = filename.removeprefix(prefix)
        else:
            layer = filename.removeprefix("cadastre-")

        layer = layer.removesuffix(".json.gz")

    return department, layer


def _check_response(
    url: str,
    timeout: int,
) -> tuple[bool, int | None, str | None]:
    """
    Vérifie une URL avec HEAD puis GET Range si nécessaire.

    Retourne :
    (available, status_code, error)
    """
    try:
        with requests.head(
            url,
            allow_redirects=True,
            timeout=timeout,
        ) as response:
            if response.status_code == 200:
                return True, response.status_code, None

        # Certains serveurs ne gèrent pas correctement HEAD.
        with requests.get(
            url,
            headers={"Range": "bytes=0-0"},
            stream=True,
            allow_redirects=True,
            timeout=timeout,
        ) as response:
            available = response.status_code in (200, 206)
            status_code = response.status_code

            return (
                available,
                status_code,
                None if available else f"HTTP {status_code}",
            )

    except requests.RequestException as exc:
        return False, None, str(exc)


def check_url(
    url: str,
    timeout: int = 30,
) -> LayerAvailability:
    """
    Vérifie la disponibilité d'un fichier distant.

    Essaie HEAD puis GET avec Range si HEAD n'est pas concluant.
    """
    department, layer = _extract_department_and_layer(url)

    available, status_code, error = _check_response(
        url=url,
        timeout=timeout,
    )

    return LayerAvailability(
        department=department,
        layer=layer,
        url=url,
        available=available,
        status_code=status_code,
        error=error,
    )


def discover_department(
    base_url: str,
    vintage: str,
    department: str,
    layers: list[str],
    file_format: str = "geojson",
    timeout: int = 30,
) -> list[LayerAvailability]:
    """
    Vérifie la disponibilité de toutes les couches
    d'un département pour un millésime donné.
    """
    results = []

    for layer in layers:
        url = build_layer_url(
            base_url=base_url,
            vintage=vintage,
            department=department,
            layer=layer,
            file_format=file_format,
        )

        result = check_url(url, timeout=timeout)
        results.append(result)

        status = "OK" if result.available else "INDISPONIBLE"

        logger.info(
            "%s - département %s - %s%s",
            status,
            department,
            layer,
            (
                f" ({result.error})"
                if result.error
                else ""
            ),
        )

    return results


def resolve_vintage(
    base_url: str,
    department: str,
    layer: str = "parcelles",
    file_format: str = "geojson",
    timeout: int = 30,
) -> str:
    """
    Résout l'alias latest à partir de l'URL effective
    après redirection HTTP.

    Si le serveur conserve latest dans l'URL, retourne
    latest : aucune date n'est inventée.
    """
    url = build_layer_url(
        base_url=base_url,
        vintage="latest",
        department=department,
        layer=layer,
        file_format=file_format,
    )

    try:
        # HEAD en premier.
        with requests.head(
            url,
            allow_redirects=True,
            timeout=timeout,
        ) as response:
            if response.status_code == 200:
                final_url = response.url
            else:
                final_url = None

        # GET Range si HEAD n'est pas concluant.
        if final_url is None:
            with requests.get(
                url,
                headers={"Range": "bytes=0-0"},
                stream=True,
                allow_redirects=True,
                timeout=timeout,
            ) as response:
                response.raise_for_status()
                final_url = response.url

    except requests.RequestException as exc:
        raise RuntimeError(
            f"Impossible de résoudre le millésime latest "
            f"pour le département {department}, couche {layer} : {exc}"
        ) from exc

    original_parts = urlparse(url).path.strip("/").split("/")
    final_parts = urlparse(final_url).path.strip("/").split("/")

    if final_parts == original_parts:
        return "latest"

    try:
        index = final_parts.index("etalab-cadastre")
        resolved = final_parts[index + 1]

    except (ValueError, IndexError):
        logger.warning(
            "Impossible d'extraire le millésime depuis l'URL finale : %s",
            final_url,
        )
        return "latest"

    # Validation du format de millésime YYYY-MM-DD.
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", resolved):
        return resolved

    if resolved == "latest":
        return "latest"

    logger.warning(
        "Le segment résolu ne correspond pas à un millésime attendu : %s",
        resolved,
    )

    return "latest"
