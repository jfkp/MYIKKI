
from __future__ import annotations

import argparse
import json
import hashlib
import logging
import os
import time
import uuid

from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

import requests
import re
from scripts.common.config_loader import load_yaml
from scripts.common.paths import (
    CADASTRE_ACQUISITION_CONFIG,
    PROJECT_ROOT,
)
from scripts.cadastre.validate import validate_dataset
from scripts.cadastre.content_store import publish_content
from scripts.cadastre.metadata import (
    create_acquisition,
    find_reusable_dataset,
    register_content_object,
    register_dataset_version,
    register_acquisition_dataset,
    complete_acquisition,
)

from scripts.cadastre.catalog import (
    build_layer_url,
    check_url,
    resolve_vintage,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------
# Utilitaires
# ---------------------------------------------------------------------

def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_vintage(value: str) -> date:
    """Convertit le millésime ISO en date Python."""
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"Millésime invalide : {value!r}. Format attendu : YYYY-MM-DD."
        ) from exc


def verify_reusable_dataset(
    candidate: dict[str, Any],
    url: str,
    source_filename: str,
) -> tuple[dict[str, Any] | None, str | None]:
    """Vérifie existence, taille et SHA-256 avant réutilisation."""
    content_path_value = (
        candidate.get("content_path")
        or candidate.get("storage_path")
        or candidate.get("bronze_path")
    )
    expected_sha256 = str(
        candidate.get("sha256") or candidate.get("content_hash") or ""
    ).strip().lower()
    expected_size = candidate.get(
        "file_size_bytes",
        candidate.get(
            "object_file_size_bytes",
            candidate.get("version_file_size_bytes"),
        ),
    )

    if not content_path_value:
        return None, "Aucun chemin physique dans les métadonnées."
    if not expected_sha256:
        return None, "Aucun SHA-256 dans les métadonnées."
    if expected_size is None:
        return None, "Aucune taille de fichier dans les métadonnées."

    content_path = Path(content_path_value)
    if not content_path.is_file():
        return None, f"Fichier Bronze absent : {content_path}"

    actual_size = content_path.stat().st_size
    if actual_size != int(expected_size):
        return None, (
            f"Taille incohérente : fichier={actual_size}, "
            f"métadonnées={expected_size}."
        )

    digest = hashlib.sha256()
    with content_path.open("rb") as file:
        for chunk in iter(lambda: file.read(8 * 1024 * 1024), b""):
            digest.update(chunk)

    actual_sha256 = digest.hexdigest().lower()
    if actual_sha256 != expected_sha256:
        return None, (
            f"SHA-256 incohérent : fichier={actual_sha256}, "
            f"métadonnées={expected_sha256}."
        )

    verified_at = utc_now()
    logger.info(
        "[REUSE VERIFIED] %s | %s octets | SHA256 %s",
        content_path,
        actual_size,
        actual_sha256,
    )
    return {
        "status": "SUCCESS",
        "url": url,
        "source_filename": source_filename,
        "path": str(content_path),
        "content_path": str(content_path),
        "content_identity": "sha256",
        "content_reused": True,
        "dataset_reused": True,
        "acquisition_method": "REUSED",
        "reused_from_acquisition_id": str(candidate.get("acquisition_id")),
        "reused_dataset_version_id": candidate.get("dataset_version_id"),
        "file_size_bytes": actual_size,
        "sha256": actual_sha256,
        "attempts": 0,
        "acquired_at": verified_at,
        "reuse_verification": {
            "file_exists": True,
            "size_matches": True,
            "sha256_matches": True,
            "verified_at": verified_at,
        },
    }, None


def write_manifest(
    path: Path,
    manifest: dict[str, Any],
) -> None:
    """Écriture atomique du manifeste."""

    temporary_path = path.with_suffix(".tmp")

    with temporary_path.open("w", encoding="utf-8") as file:
        json.dump(
            manifest,
            file,
            ensure_ascii=False,
            indent=2,
        )

    os.replace(temporary_path, path)


# ---------------------------------------------------------------------
# Résolution du périmètre et des couches
# ---------------------------------------------------------------------


def resolve_scope(
    scope_config: dict[str, Any],
) -> tuple[str, list[str]]:
    """
    Résout et valide le périmètre d'acquisition.

    department :
        Un ou plusieurs départements explicitement sélectionnés.

    national :
        Liste explicite des départements à acquérir.
        La découverte automatique n'est pas prise en charge ici.
    """

    scope_type = scope_config.get("type")

    if scope_type not in {"department", "national"}:
        raise ValueError(
            f"Type de périmètre non supporté : {scope_type!r}. "
            "Valeurs acceptées : 'department' ou 'national'."
        )

    raw_codes = scope_config.get("codes")

    if not isinstance(raw_codes, list) or not raw_codes:
        raise ValueError(
            "scope.codes doit contenir au moins un code départemental."
        )

    # Formats départementaux pris en charge.
    department_pattern = re.compile(
        r"^(?:"
        r"0[1-9]|1[0-9]|"
        r"2[1-9]|[3-8][0-9]|9[0-5]|"
        r"2A|2B|"
        r"97[1-6]"
        r")$"
    )

    departments = []
    seen = set()

    for raw_code in raw_codes:

        if isinstance(raw_code, bool):
            raise ValueError(
                f"Code départemental invalide : {raw_code!r}"
            )

        code = str(raw_code).strip().upper()

        if not code:
            raise ValueError("Un code départemental est vide.")

        # Normalisation des codes numériques sur deux caractères.
        if code.isdigit() and len(code) == 1:
            code = code.zfill(2)

        if not department_pattern.fullmatch(code):
            raise ValueError(
                f"Code départemental invalide : {raw_code!r} "
                f"(normalisé : {code!r})."
            )

        if code in seen:
            logger.warning(
                "Code départemental dupliqué ignoré : %s",
                code,
            )
            continue

        seen.add(code)
        departments.append(code)

    logger.info(
        "Périmètre résolu : %s | %s département(s) : %s",
        scope_type,
        len(departments),
        ", ".join(departments),
    )

    return scope_type, departments


def resolve_layers(
    configured_layers: list[str],
    layers_override: list[str] | None = None,
) -> list[str]:
    """Résout les couches à acquérir et contrôle leur configuration."""

    if not configured_layers:
        raise ValueError(
            "Aucune couche n'est configurée dans acquisition.layers."
        )

    if layers_override is None:
        layers = list(configured_layers)
    else:
        unknown_layers = set(layers_override) - set(configured_layers)

        if unknown_layers:
            raise ValueError(
                f"Couches non configurées : {sorted(unknown_layers)}"
            )

        if not layers_override:
            raise ValueError(
                "La liste des couches à acquérir ne peut pas être vide."
            )

        # Suppression des doublons en conservant l'ordre.
        layers = list(dict.fromkeys(layers_override))

    if not layers:
        raise ValueError("Aucune couche à acquérir.")

    return layers


# ---------------------------------------------------------------------
# Téléchargement et publication Bronze
# ---------------------------------------------------------------------

def download_layer(
    url: str,
    destination: Path,
    content_root: Path,
    timeout: int,
    retries: int,
    chunk_size: int,
) -> dict[str, Any]:
    """
    Télécharge une couche dans un fichier temporaire.

    Étapes :
      1. Téléchargement en flux.
      2. Validation du fichier.
      3. Calcul et contrôle du SHA-256.
      4. Publication dans le stockage adressé par contenu.
      5. Réutilisation de l'objet si son SHA-256 existe déjà.
    """

    temporary_path = destination.with_suffix(
        destination.suffix + ".part"
    )

    last_error = None

    for attempt in range(1, retries + 2):

        try:
            temporary_path.unlink(missing_ok=True)

            # 1. Téléchargement.
            with requests.get(
                url,
                stream=True,
                timeout=timeout,
            ) as response:

                response.raise_for_status()

                with temporary_path.open("wb") as file:
                    for chunk in response.iter_content(
                        chunk_size=chunk_size
                    ):
                        if chunk:
                            file.write(chunk)

            # 2. Validation du fichier.
            validation = validate_dataset(temporary_path)

            required_checks = (
                "file_exists",
                "gzip_valid",
                "json_valid",
                "geojson_valid",
            )

            failed_checks = [
                check
                for check in required_checks
                if not validation.get(check, False)
            ]

            if failed_checks:
                raise ValueError(
                    "Validation du fichier échouée : "
                    + ", ".join(failed_checks)
                )

            # 3. Vérification du SHA-256.
            sha256 = validation.get("sha256")

            if not sha256:
                raise ValueError(
                    "Le SHA-256 n'a pas été calculé."
                )

            # 4. Publication dans le stockage Bronze.
            content_path, content_reused = publish_content(
                temporary_path=temporary_path,
                content_root=content_root,
                expected_sha256=sha256,
            )

            content_status = (
                "réutilisé" if content_reused else "nouveau"
            )

            logger.info(
                "Contenu %s : %s | %s features | SHA256 %s",
                content_status,
                content_path.name,
                validation["feature_count"],
                sha256,
            )

            return {
                "status": "SUCCESS",
                "url": url,
                "source_filename": destination.name,
                "path": str(content_path),
                "content_path": str(content_path),
                "content_identity": "sha256",
                "content_reused": content_reused,
                "file_size_bytes": validation["file_size_bytes"],
                "uncompressed_size_bytes": validation[
                    "uncompressed_size_bytes"
                ],
                "sha256": sha256,
                "feature_count": validation["feature_count"],
                "null_geometry_count": validation[
                    "null_geometry_count"
                ],
                "validation": {
                    **validation,
                    "status": "SUCCESS",
                    "validated_at": utc_now(),
                },
                "attempts": attempt,
                "acquired_at": utc_now(),
            }

        except Exception as exc:

            last_error = str(exc)

            logger.warning(
                "Échec acquisition/validation (%s/%s) : %s - %s",
                attempt,
                retries + 1,
                url,
                last_error,
            )

            temporary_path.unlink(missing_ok=True)

            if attempt <= retries:
                time.sleep(min(2 ** attempt, 30))

    return {
        "status": "FAILED",
        "url": url,
        "source_filename": destination.name,
        "error": last_error,
        "validation": {
            "status": "FAILED",
            "error": last_error,
        },
        "attempts": retries + 1,
        "acquired_at": utc_now(),
    }


# ---------------------------------------------------------------------
# Persistance des métadonnées PostgreSQL
# ---------------------------------------------------------------------

def persist_dataset_result(
    acquisition_id: uuid.UUID,
    source_name: str,
    vintage: str,
    country_code: str,
    department: str,
    layer: str,
    result: dict[str, Any],
    compression: str,
) -> None:
    """
    Persiste le résultat d'une acquisition de couche.

    Pour une couche réussie :
      - enregistre l'objet physique ;
      - enregistre ou réutilise la version logique ;
      - associe le dataset à l'acquisition.

    Pour une couche en échec :
      - enregistre uniquement le résultat d'acquisition FAILED.
    """

    if result["status"] == "FAILED":

        register_acquisition_dataset(
            acquisition_id=acquisition_id,
            resource_name=layer,
            country_code=country_code,
            scope_type="department",
            scope_code=department,
            dataset_version_id=None,
            acquisition_status="FAILED",
            source_url=result["url"],
            sha256=None,
            file_size_bytes=None,
            bronze_path=None,
            attempts=result.get("attempts"),
            error_message=result.get("error"),
        )

        return

    sha256 = result["sha256"]
    content_path = result["content_path"]
    file_size_bytes = result["file_size_bytes"]
    source_url = result["url"]

    # 1. Objet physique Bronze.
    register_content_object(
        sha256=sha256,
        storage_path=content_path,
        file_size_bytes=file_size_bytes,
        compression=compression,
    )

    # 2. Version logique du dataset.
    dataset_version_id = register_dataset_version(
        source_name=source_name,
        resource_name=layer,
        country_code=country_code,
        scope_type="department",
        scope_code=department,
        vintage=vintage,
        file_format="geojson",
        compression=compression,
        sha256=sha256,
        file_size_bytes=file_size_bytes,
        bronze_path=content_path,
    )

    # 3. Association à l'acquisition.
    register_acquisition_dataset(
        acquisition_id=acquisition_id,
        resource_name=layer,
        country_code=country_code,
        scope_type="department",
        scope_code=department,
        dataset_version_id=dataset_version_id,
        acquisition_status="SUCCESS",
        source_url=source_url,
        sha256=sha256,
        file_size_bytes=file_size_bytes,
        bronze_path=content_path,
        attempts=result.get("attempts"),
    )


def preflight_datasets(
    base_url: str,
    vintage: str,
    departments: list[str],
    layers: list[str],
    file_format: str,
    timeout: int,
    dataset_pairs: list[tuple[str, str]] | None = None,
) -> list:
    """Vérifie la disponibilité des fichiers à télécharger."""
    results = []
    pairs = (
        dataset_pairs
        if dataset_pairs is not None
        else [
            (department, layer)
            for department in departments
            for layer in layers
        ]
    )

    for department, layer in pairs:
        url = build_layer_url(
            base_url=base_url,
            vintage=vintage,
            department=department,
            layer=layer,
            file_format=file_format,
        )
        result = check_url(url, timeout=timeout)
        results.append(result)

        if result.available:
            logger.info(
                "[PREFLIGHT OK] Département %s | Couche %s | HTTP %s",
                department, layer, result.status_code,
            )
        else:
            logger.error(
                "[PREFLIGHT FAILED] Département %s | Couche %s | "
                "HTTP %s | %s",
                department, layer, result.status_code, result.error,
            )

    unavailable = [result for result in results if not result.available]
    if unavailable:
        raise RuntimeError(
            f"Prévalidation échouée : {len(unavailable)} fichier(s) "
            f"indisponible(s) sur {len(results)}."
        )

    logger.info("Prévalidation réussie : %s fichier(s) disponibles.", len(results))
    return results


# ---------------------------------------------------------------------
# Acquisition
# ---------------------------------------------------------------------

def acquire(
    layers_override: list[str] | None = None,
) -> dict[str, Any]:
    """
    Exécute une acquisition Cadastre.

    Les périmètres department et national sont supportés.
    Les données sont téléchargées par département et par couche,
    puis référencées dans un manifeste unique.

    Le stockage Bronze est adressé par contenu (SHA-256).
    Les métadonnées sont également persistées dans PostgreSQL.
    """

    # 1. Chargement de la configuration.
    config = load_yaml(CADASTRE_ACQUISITION_CONFIG)

    source = config["source"]
    dataset = config["dataset"]
    scope_config = config["scope"]
    acquisition_config = config["acquisition"]
    storage = config["storage"]

    # 2. Résolution du périmètre.
    scope_type, departments = resolve_scope(scope_config)

    # 3. Résolution des couches.
    configured_layers = acquisition_config["layers"]

    layers = resolve_layers(
        configured_layers=configured_layers,
        layers_override=layers_override,
    )

    # 4. Paramètres de la source.
    base_url = source["base_url"]
    source_name = source["name"]
    country_code = str(source.get("country_code", "FR")).strip().upper()
    if len(country_code) != 2 or not country_code.isalpha():
        raise ValueError(
            f"Code pays invalide dans la configuration source : {country_code!r}"
        )
    file_format = source["format"]
    compression = source.get("compression", "gzip")

    if file_format != "geojson":
        raise ValueError(
            f"Format non supporté par cette acquisition : {file_format}"
        )

    if compression != "gzip":
        raise ValueError(
            f"Compression non supportée par cette acquisition : {compression}"
        )

    configured_vintage = dataset["vintage"]

    timeout = int(acquisition_config["timeout_seconds"])
    retries = int(acquisition_config["retries"])
    chunk_size = int(acquisition_config["chunk_size"])

    if timeout <= 0:
        raise ValueError("timeout_seconds doit être supérieur à zéro.")

    if retries < 0:
        raise ValueError("retries ne peut pas être négatif.")

    if chunk_size <= 0:
        raise ValueError("chunk_size doit être supérieur à zéro.")

    # 5. Résolution du millésime.
    vintage = configured_vintage

    if configured_vintage == "latest":
        vintage = resolve_vintage(
            base_url=base_url,
            department=departments[0],
            layer=layers[0],
            file_format=file_format,
            timeout=timeout,
        )

    parse_vintage(vintage)  # validation stricte du millésime Cadastre ISO

    # 6. Recherche des datasets réutilisables et vérification physique.
    prepared_results: dict[str, dict[str, Any]] = {}
    pending_downloads: list[tuple[str, str]] = []

    for department in departments:
        for layer in layers:
            dataset_key = f"{department}/{layer}"
            filename = f"cadastre-{department}-{layer}.json.gz"
            url = build_layer_url(
                base_url=base_url,
                vintage=vintage,
                department=department,
                layer=layer,
                file_format=file_format,
            )

            candidate = find_reusable_dataset(
                source_name=source_name,
                resource_name=layer,
                country_code=country_code,
                scope_type="department",
                scope_code=department,
                vintage=vintage,
                file_format=file_format,
            )

            if candidate is not None:
                reuse_result, reuse_error = verify_reusable_dataset(
                    candidate=candidate,
                    url=url,
                    source_filename=filename,
                )
                if reuse_result is not None:
                    prepared_results[dataset_key] = reuse_result
                    logger.info(
                        "[REUSE] Département %s | couche %s | acquisition source %s",
                        department, layer, candidate.get("acquisition_id"),
                    )
                    continue

                logger.warning(
                    "[REUSE REJECTED] Département %s | couche %s : %s",
                    department, layer, reuse_error,
                )

            pending_downloads.append((department, layer))

    # 7. Prévalidation uniquement des fichiers à télécharger.
    if pending_downloads:
        preflight_datasets(
            base_url=base_url,
            vintage=vintage,
            departments=departments,
            layers=layers,
            file_format=file_format,
            timeout=timeout,
            dataset_pairs=pending_downloads,
        )
    else:
        logger.info(
            "Tous les datasets sélectionnés sont réutilisables : "
            "aucun contrôle distant ni téléchargement requis."
        )

    # 8. Initialisation de l'acquisition.
    acquisition_id = uuid.uuid4()
    acquisition_id_str = str(acquisition_id)
    started_at = utc_now()

    bronze_root = PROJECT_ROOT / storage["bronze_dir"]

    content_root = (
        bronze_root
        / "objects"
        / "sha256"
    )

    acquisition_dir = (
        bronze_root
        / "acquisitions"
        / acquisition_id_str
    )

    acquisition_dir.mkdir(
        parents=True,
        exist_ok=False,
    )

    manifest_path = acquisition_dir / "manifest.json"

    expected_datasets = len(departments) * len(layers)

    manifest = {
        "acquisition_id": acquisition_id_str,
        "source": source_name,
        "configured_vintage": configured_vintage,
        "vintage": vintage,
        "format": file_format,
        "compression": compression,
        "scope": {
            "type": scope_type,
            "codes": departments,
            "department_count": len(departments),
        },
        "layers": layers,
        "expected_dataset_count": expected_datasets,
        "reuse_candidate_count": len(prepared_results),
        "storage": {
            "model": "content_addressable",
            "identity": "sha256",
            "content_root": str(content_root),
        },
        "status": "RUNNING",
        "started_at": started_at,
        "completed_at": None,
        "datasets": {},
    }

    write_manifest(manifest_path, manifest)

    # 7. Création de l'acquisition dans PostgreSQL.
    create_acquisition(
        acquisition_id=acquisition_id,
        source_name=source_name,
        vintage=vintage,
        scope_type=scope_type,
        scope_codes=departments,
        manifest_path=str(manifest_path),
    )

    logger.info(
        "Début acquisition %s - millésime %s",
        acquisition_id_str,
        vintage,
    )

    logger.info(
        "Périmètre : %s | Départements : %s",
        scope_type,
        len(departments),
    )

    logger.info(
        "Couches sélectionnées : %s",
        ", ".join(layers),
    )

    # 8. Téléchargement département / couche.
    try:
        for department in departments:

            department_dir = (
                acquisition_dir
                / vintage
                / department
            )

            department_dir.mkdir(
                parents=True,
                exist_ok=True,
            )

            for layer in layers:

                filename = f"cadastre-{department}-{layer}.json.gz"
                destination = department_dir / filename

                url = build_layer_url(
                    base_url=base_url,
                    vintage=vintage,
                    department=department,
                    layer=layer,
                    file_format=file_format,
                )

                dataset_key = f"{department}/{layer}"

                if dataset_key in prepared_results:
                    result = prepared_results[dataset_key]
                    logger.info(
                        "[REUSE] Département %s - couche %s : aucun téléchargement",
                        department, layer,
                    )
                else:
                    logger.info(
                        "[DOWNLOAD] Département %s - couche %s",
                        department, layer,
                    )
                    result = download_layer(
                        url=url,
                        destination=destination,
                        content_root=content_root,
                        timeout=timeout,
                        retries=retries,
                        chunk_size=chunk_size,
                    )
                    result["dataset_reused"] = False
                    result["acquisition_method"] = "DOWNLOADED"

                # Persistance PostgreSQL du résultat.
                persist_dataset_result(
                    acquisition_id=acquisition_id,
                    source_name=source_name,
                    vintage=vintage,
                    country_code=country_code,
                    department=department,
                    layer=layer,
                    result=result,
                    compression=compression,
                )

                manifest["datasets"][dataset_key] = result

                # Mise à jour du manifeste après chaque couche.
                write_manifest(manifest_path, manifest)

    except Exception as exc:
        logger.exception(
            "Erreur pendant l'acquisition %s",
            acquisition_id_str,
        )

        manifest["status"] = "FAILED"
        manifest["error"] = str(exc)
        manifest["completed_at"] = utc_now()

        write_manifest(manifest_path, manifest)

        try:
            complete_acquisition(
                acquisition_id=acquisition_id,
                acquisition_status="FAILED",
                manifest_path=str(manifest_path),
                error_message=str(exc),
            )
        except Exception:
            logger.exception(
                "Impossible de finaliser les métadonnées "
                "de l'acquisition %s",
                acquisition_id_str,
            )

        raise

    # 9. Bilan de l'acquisition.
    successful = sum(
        1
        for item in manifest["datasets"].values()
        if item["status"] == "SUCCESS"
    )

    failed = sum(
        1
        for item in manifest["datasets"].values()
        if item["status"] == "FAILED"
    )

    if failed == 0 and successful > 0:
        manifest["status"] = "SUCCESS"

    elif successful > 0 and failed > 0:
        manifest["status"] = "PARTIAL"

    else:
        manifest["status"] = "FAILED"

    manifest["successful_dataset_count"] = successful
    manifest["failed_dataset_count"] = failed
    manifest["reused_dataset_count"] = sum(
        1 for item in manifest["datasets"].values()
        if item.get("dataset_reused") is True and item.get("status") == "SUCCESS"
    )
    manifest["downloaded_dataset_count"] = sum(
        1 for item in manifest["datasets"].values()
        if item.get("acquisition_method") == "DOWNLOADED"
        and item.get("status") == "SUCCESS"
    )
    manifest["completed_at"] = utc_now()

    # 10. Finalisation du manifeste.
    write_manifest(manifest_path, manifest)

    # 11. Finalisation PostgreSQL.
    complete_acquisition(
        acquisition_id=acquisition_id,
        acquisition_status=manifest["status"],
        manifest_path=str(manifest_path),
        error_message=None,
    )

    logger.info(
        "Fin acquisition %s - statut %s",
        acquisition_id_str,
        manifest["status"],
    )

    return manifest


# ---------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------

def main() -> None:

    parser = argparse.ArgumentParser(
        description="Acquisition des données cadastrales Etalab."
    )

    parser.add_argument(
        "--layers",
        nargs="+",
        help=(
            "Liste des couches à acquérir. "
            "Sans cette option, toutes les couches configurées "
            "sont acquises."
        ),
    )

    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    manifest = acquire(
        layers_override=args.layers,
    )

    successful = manifest.get("successful_dataset_count", 0)
    failed = manifest.get("failed_dataset_count", 0)

    print("\nRésultat de l'acquisition")
    print("-------------------------")
    print(f"Acquisition ID : {manifest['acquisition_id']}")
    print(f"Millésime      : {manifest['vintage']}")
    print(f"Périmètre      : {manifest['scope']['type']}")
    print(
        f"Départements   : "
        f"{manifest['scope']['department_count']}"
    )
    print(f"Couches        : {', '.join(manifest['layers'])}")
    print(f"Statut         : {manifest['status']}")
    print(f"Réussites      : {successful}")
    print(f"Échecs         : {failed}")
    print(f"Datasets réutilisés : {manifest.get('reused_dataset_count', 0)}")
    print(f"Datasets téléchargés : {manifest.get('downloaded_dataset_count', 0)}")

    print(
        "Manifeste      : data/bronze/cadastre/"
        f"acquisitions/{manifest['acquisition_id']}/manifest.json"
    )

    if manifest["status"] != "SUCCESS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
