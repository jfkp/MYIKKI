from __future__ import annotations

import argparse
import logging
import re
import time
import uuid
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

import requests

from scripts.common.config_bundle import load_config_bundle
from scripts.common.content_store import calculate_sha256, publish_content
from scripts.common.metadata import (
    complete_acquisition,
    create_acquisition,
    find_reusable_dataset,
    register_acquisition_dataset,
    register_acquired_dataset,
)
from scripts.common.paths import PROJECT_ROOT

# Adaptateurs propres au catalogue et au format Cadastre.
# Ils seront déplacés dans scripts/adapters lors de la mutualisation du moteur.
from scripts.cadastre.catalog import build_layer_url, check_url, resolve_vintage
from scripts.cadastre.validate import validate_dataset

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Utilitaires
# ---------------------------------------------------------------------------

def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_vintage(value: str) -> date:
    """Valide le millésime Cadastre au format ISO YYYY-MM-DD."""
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"Millésime Cadastre non résolu ou invalide : {value!r}. "
            "Le catalogue doit retourner une date YYYY-MM-DD."
        ) from exc


def _safe_relative_path(value: str, field_name: str) -> Path:
    """Interdit les chemins absolus et les remontées hors de la racine Bronze."""
    candidate = Path(value)
    if candidate.is_absolute() or ".." in candidate.parts:
        raise ValueError(
            f"{field_name} doit être un chemin relatif à la racine Bronze : {value!r}"
        )
    return candidate


def _resolve_scope(
    scope_config: dict[str, Any],
    *,
    scope_override: str | None = None,
    departments_override: list[str] | None = None,
) -> tuple[str, list[str]]:
    """Résout le périmètre effectif, avec priorité aux paramètres CLI.

    Les paramètres CLI remplacent uniquement les dimensions qu'ils précisent.
    Sans surcharge, la configuration Acquisition V2 reste la référence.
    Le national Cadastre est matérialisé par une liste explicite de départements.
    """
    scope_type = str(scope_override or scope_config.get("type", "")).strip().lower()
    if scope_type not in {"department", "national"}:
        raise ValueError(
            "L'adaptateur Cadastre Etalab prend en charge les périmètres "
            f"'department' et 'national' (reçu : {scope_type!r})."
        )

    raw_codes = (
        departments_override
        if departments_override is not None
        else scope_config.get("codes")
    )
    if not isinstance(raw_codes, list) or not raw_codes:
        if scope_type == "national":
            raise ValueError(
                "Périmètre national non résolu : fournissez --departments "
                "ou renseignez selection.scope.codes dans acquisition.yaml. "
                "La découverte automatique des départements n'est pas activée."
            )
        raise ValueError(
            "Périmètre départemental non résolu : fournissez --departments "
            "ou renseignez selection.scope.codes dans acquisition.yaml."
        )

    department_pattern = re.compile(
        r"^(?:"
        r"0[1-9]|1[0-9]|"
        r"2[1-9]|[3-8][0-9]|9[0-5]|"
        r"2A|2B|"
        r"97[1-6]"
        r")$"
    )

    departments: list[str] = []
    seen: set[str] = set()
    for raw_code in raw_codes:
        if isinstance(raw_code, bool):
            raise ValueError(f"Code départemental invalide : {raw_code!r}")
        code = str(raw_code).strip().upper()
        if not code:
            raise ValueError("Un code départemental est vide.")
        if code.isdigit() and len(code) == 1:
            code = code.zfill(2)
        if not department_pattern.fullmatch(code):
            raise ValueError(f"Code départemental invalide : {raw_code!r}")
        if code not in seen:
            seen.add(code)
            departments.append(code)

    if not departments:
        raise ValueError("Le périmètre résolu ne contient aucun département.")
    return scope_type, departments


def _resolve_layers(
    bundle: Any,
    layers_override: list[str] | None,
) -> list[str]:
    """Applique les règles de surcharge déclarées dans Acquisition V2."""
    layers = list(bundle.acquisition.resolve_layers(layers_override))
    if not layers:
        raise ValueError("Aucune couche à acquérir.")
    return layers


def _file_definition(bundle: Any, layer: str) -> dict[str, Any]:
    """Récupère le format et le nom physique déclarés dans Dataset V2."""
    definition = bundle.dataset.get_layer_file(layer)
    required = ("format", "compression", "filename_pattern")
    missing = [key for key in required if not definition.get(key)]
    if missing:
        raise ValueError(
            f"Définition physique incomplète pour la couche {layer!r} : {missing}"
        )
    return definition


def _filename_for_layer(
    bundle: Any,
    layer: str,
    department: str,
) -> str:
    definition = _file_definition(bundle, layer)
    pattern = definition["filename_pattern"]
    try:
        filename = pattern.format(
            department=department,
            layer=layer,
            vintage=bundle.acquisition.vintage,
        )
    except (KeyError, ValueError) as exc:
        raise ValueError(
            f"filename_pattern invalide pour la couche {layer!r} : {pattern!r}"
        ) from exc

    if Path(filename).name != filename:
        raise ValueError(
            f"filename_pattern doit produire un nom de fichier, pas un chemin : {filename!r}"
        )
    return filename


def _validate_runtime_configuration(
    bundle: Any,
    layers: list[str],
) -> dict[str, Any]:
    """Vérifie les capacités effectivement prises en charge par cet adaptateur."""
    source = bundle.acquisition.source
    distribution = bundle.acquisition.distribution
    execution = bundle.acquisition.execution
    storage = bundle.acquisition.storage

    source_adapter = source.get("adapter") or source.get("url_resolution", {}).get("adapter")
    if source_adapter != "cadastre_etalab":
        raise ValueError(
            "Cet exécutable attend source.adapter='cadastre_etalab' "
            f"(reçu : {source_adapter!r})."
        )

    if distribution.get("package_format") != "gzip":
        raise NotImplementedError(
            "L'acquisition Cadastre actuelle attend distribution.package_format='gzip'."
        )
    if distribution.get("extract", False):
        raise NotImplementedError(
            "L'extraction d'archives n'est pas utilisée pour le GeoJSON GZIP Cadastre."
        )

    for layer in layers:
        definition = _file_definition(bundle, layer)
        if definition["format"].lower() != "geojson":
            raise NotImplementedError(
                f"Format non pris en charge pour Cadastre : {definition['format']!r}."
            )
        if definition["compression"].lower() != "gzip":
            raise NotImplementedError(
                f"Compression non prise en charge pour Cadastre : "
                f"{definition['compression']!r}."
            )

    if storage.get("content_addressable", True) is not True:
        raise NotImplementedError(
            "Cette version de l'acquisition Cadastre utilise le stockage Bronze "
            "adressé par contenu."
        )
    if execution.get("compute_sha256", False) is not True:
        raise ValueError(
            "execution.compute_sha256 doit être true avec le stockage adressé par contenu."
        )
    if execution.get("validate_package", False) is not True:
        raise ValueError(
            "execution.validate_package doit être true pour valider les GeoJSON GZIP."
        )

    return {
        "source": source,
        "distribution": distribution,
        "execution": execution,
        "storage": storage,
    }


# ---------------------------------------------------------------------------
# Réutilisation des contenus Bronze
# ---------------------------------------------------------------------------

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
        or candidate.get("version_bronze_path")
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

    actual_sha256 = calculate_sha256(content_path).lower()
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
        "validation": {
            "status": "SUCCESS",
            "file_exists": True,
            "size_matches": True,
            "sha256_matches": True,
            "validated_at": verified_at,
        },
    }, None


# ---------------------------------------------------------------------------
# Manifeste
# ---------------------------------------------------------------------------

def write_manifest(path: Path, manifest: dict[str, Any]) -> None:
    """Écriture atomique du manifeste JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(path.suffix + ".tmp")

    with temporary_path.open("w", encoding="utf-8") as stream:
        import json
        json.dump(manifest, stream, ensure_ascii=False, indent=2)

    temporary_path.replace(path)


# ---------------------------------------------------------------------------
# Téléchargement et publication Bronze
# ---------------------------------------------------------------------------

def download_layer(
    *,
    url: str,
    destination: Path,
    content_root: Path,
    timeout: int,
    retries: int,
    chunk_size: int,
    content_suffix: str,
) -> dict[str, Any]:
    """Télécharge, valide, calcule le hash et publie le GeoJSON GZIP dans Bronze."""
    temporary_path = destination.with_suffix(destination.suffix + ".part")
    last_error: str | None = None

    for attempt in range(1, retries + 2):
        try:
            temporary_path.unlink(missing_ok=True)

            with requests.get(url, stream=True, timeout=timeout) as response:
                response.raise_for_status()
                with temporary_path.open("wb") as stream:
                    for chunk in response.iter_content(chunk_size=chunk_size):
                        if chunk:
                            stream.write(chunk)

            validation = validate_dataset(temporary_path)
            required_checks = (
                "file_exists",
                "gzip_valid",
                "json_valid",
                "geojson_valid",
            )
            failed_checks = [
                check for check in required_checks
                if validation.get(check) is not True
            ]
            if failed_checks:
                raise ValueError(
                    "Validation du fichier échouée : " + ", ".join(failed_checks)
                )

            sha256 = validation.get("sha256")
            if not sha256:
                # Sécurité : le stockage adressé par contenu exige un hash.
                sha256 = calculate_sha256(temporary_path)

            content_path, content_reused = publish_content(
                temporary_path=temporary_path,
                content_root=content_root,
                expected_sha256=sha256,
                suffix=content_suffix,
            )

            logger.info(
                "Contenu %s : %s | %s features | SHA256 %s",
                "réutilisé" if content_reused else "nouveau",
                content_path.name,
                validation.get("feature_count", 0),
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
                "uncompressed_size_bytes": validation["uncompressed_size_bytes"],
                "sha256": sha256,
                "feature_count": validation["feature_count"],
                "null_geometry_count": validation["null_geometry_count"],
                "validation": {
                    **validation,
                    "status": "SUCCESS",
                    "validated_at": utc_now(),
                },
                "attempts": attempt,
                "acquired_at": utc_now(),
                "acquisition_method": "DOWNLOADED",
                "dataset_reused": False,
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
        "acquisition_method": "DOWNLOADED",
        "dataset_reused": False,
    }


# ---------------------------------------------------------------------------
# Prévalidation du catalogue
# ---------------------------------------------------------------------------

def preflight_datasets(
    *,
    base_url: str,
    vintage: str,
    dataset_pairs: list[tuple[str, str]],
    timeout: int,
) -> list[Any]:
    """Vérifie la disponibilité distante des seuls fichiers à télécharger."""
    results = []

    for department, layer in dataset_pairs:
        url = build_layer_url(
            base_url=base_url,
            vintage=vintage,
            department=department,
            layer=layer,
            file_format="geojson",
        )
        result = check_url(url, timeout=timeout)
        results.append(result)

        if result.available:
            logger.info(
                "[PREFLIGHT OK] Département %s | Couche %s | HTTP %s",
                department,
                layer,
                result.status_code,
            )
        else:
            logger.error(
                "[PREFLIGHT FAILED] Département %s | Couche %s | HTTP %s | %s",
                department,
                layer,
                result.status_code,
                result.error,
            )

    unavailable = [result for result in results if not result.available]
    if unavailable:
        raise RuntimeError(
            f"Prévalidation échouée : {len(unavailable)} fichier(s) "
            f"indisponible(s) sur {len(results)}."
        )

    logger.info("Prévalidation réussie : %s fichier(s) disponibles.", len(results))
    return results


# ---------------------------------------------------------------------------
# Persistance des métadonnées PostgreSQL
# ---------------------------------------------------------------------------

def persist_dataset_result(
    *,
    acquisition_id: uuid.UUID,
    source_name: str,
    vintage: str,
    country_code: str,
    scope_type: str,
    scope_code: str,
    resource_name: str,
    result: dict[str, Any],
    file_format: str,
    compression: str,
) -> None:
    """Persiste l'objet physique, la version logique et le résultat d'acquisition."""
    if result["status"] == "FAILED":
        register_acquisition_dataset(
            acquisition_id=acquisition_id,
            resource_name=resource_name,
            country_code=country_code,
            scope_type=scope_type,
            scope_code=scope_code,
            dataset_version_id=None,
            acquisition_status="FAILED",
            source_url=result["url"],
            sha256=None,
            file_size_bytes=None,
            bronze_path=None,
            attempts=result.get("attempts", 0),
            error_message=result.get("error"),
        )
        return

    sha256 = result["sha256"]
    content_path = result["content_path"]
    file_size_bytes = result["file_size_bytes"]

    register_acquired_dataset(
        acquisition_id=acquisition_id,
        source_name=source_name,
        vintage=vintage,
        resource_name=resource_name,
        country_code=country_code,
        scope_type=scope_type,
        scope_code=scope_code,
        file_format=file_format,
        compression=compression,
        sha256=sha256,
        storage_path=content_path,
        file_size_bytes=file_size_bytes,
        source_url=result["url"],
        attempts=result.get("attempts", 0),
    )


# ---------------------------------------------------------------------------
# Acquisition Cadastre pilotée par les contrats V2
# ---------------------------------------------------------------------------

def acquire(
    layers_override: list[str] | None = None,
    *,
    scope_override: str | None = None,
    departments_override: list[str] | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """
    Exécute une acquisition Cadastre à partir du ConfigBundle V2.

    La configuration est générique ; le catalogue Etalab et le validateur
    GeoJSON/GZIP restent des adaptateurs spécifiques à cette source/format.
    """
    bundle = load_config_bundle("cadastre")

    # Résoudre les couches avant de valider les capacités de l'adaptateur :
    # les surcharges CLI doivent être contrôlées exactement comme le YAML.
    layers = _resolve_layers(bundle, layers_override)
    runtime = _validate_runtime_configuration(bundle, layers)

    source = runtime["source"]
    execution = runtime["execution"]
    storage = runtime["storage"]

    scope_type, departments = _resolve_scope(
        bundle.acquisition.scope,
        scope_override=scope_override,
        departments_override=departments_override,
    )

    source_name = bundle.dataset.provider.get("source_name")
    if not source_name:
        raise ValueError("dataset.provider.source_name est obligatoire.")

    base_url = source["endpoint"].rstrip("/")
    country_code = str(source.get("country_code", "FR")).strip().upper()
    if len(country_code) != 2 or not country_code.isalpha():
        raise ValueError(f"Code pays invalide : {country_code!r}")

    timeout = int(execution["timeout_seconds"])
    retries = int(execution["retries"])
    chunk_size = int(execution["chunk_size_bytes"])
    if timeout <= 0 or retries < 0 or chunk_size <= 0:
        raise ValueError("Paramètres execution invalides.")

    configured_vintage = bundle.acquisition.vintage
    vintage = configured_vintage

    if configured_vintage == "latest" and execution.get(
        "resolve_vintage_before_download", False
    ):
        vintage = resolve_vintage(
            base_url=base_url,
            department=departments[0],
            layer=layers[0],
            file_format="geojson",
            timeout=timeout,
        )

    # Le versionnement logique Cadastre exige un millésime daté.
    # Si le catalogue conserve l'alias latest, on échoue sans inventer de date.
    parse_vintage(vintage)

    # Résolution des chemins exclusivement depuis Acquisition V2.
    bronze_root_relative = _safe_relative_path(
        storage["bronze_root"], "storage.bronze_root"
    )
    object_store_relative = _safe_relative_path(
        storage["object_store"], "storage.object_store"
    )
    manifest_relative_template = _safe_relative_path(
        storage["manifest_path"].format(acquisition_id="__ACQUISITION_ID__"),
        "storage.manifest_path",
    )

    bronze_root = PROJECT_ROOT / bronze_root_relative
    content_root = bronze_root / object_store_relative

    # Préparation des candidats réutilisables.
    prepared_results: dict[str, dict[str, Any]] = {}
    pending_downloads: list[tuple[str, str]] = []

    for department in departments:
        for layer in layers:
            dataset_key = f"{department}/{layer}"
            filename = _filename_for_layer(bundle, layer, department)
            file_definition = _file_definition(bundle, layer)
            url = build_layer_url(
                base_url=base_url,
                vintage=vintage,
                department=department,
                layer=layer,
                file_format=file_definition["format"],
            )

            candidate = find_reusable_dataset(
                source_name=source_name,
                resource_name=layer,
                country_code=country_code,
                scope_type="department",
                scope_code=department,
                vintage=vintage,
                file_format=file_definition["format"],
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
                        department,
                        layer,
                        candidate.get("acquisition_id"),
                    )
                    continue

                logger.warning(
                    "[REUSE REJECTED] Département %s | couche %s : %s",
                    department,
                    layer,
                    reuse_error,
                )

            pending_downloads.append((department, layer))

    preflight_results = []
    if pending_downloads and execution.get("validate_http_status", True):
        preflight_results = preflight_datasets(
            base_url=base_url,
            vintage=vintage,
            dataset_pairs=pending_downloads,
            timeout=timeout,
        )
    elif not pending_downloads:
        logger.info(
            "Tous les datasets sélectionnés sont réutilisables : "
            "aucun contrôle distant ni téléchargement requis."
        )

    if dry_run:
        # Aucun identifiant d'acquisition, répertoire, manifeste ou écriture DB
        # n'est créé en mode dry-run.
        datasets_preview: dict[str, dict[str, Any]] = {}
        for department in departments:
            for layer in layers:
                key = f"{department}/{layer}"
                file_definition = _file_definition(bundle, layer)
                url = build_layer_url(
                    base_url=base_url,
                    vintage=vintage,
                    department=department,
                    layer=layer,
                    file_format=file_definition["format"],
                )

                if key in prepared_results:
                    prior = prepared_results[key]
                    datasets_preview[key] = {
                        "department_code": department,
                        "layer": layer,
                        "source_url": url,
                        "planned_action": "REUSE",
                        "status": "READY",
                        "reused_from_acquisition_id": prior.get(
                            "reused_from_acquisition_id"
                        ),
                        "stored_path": prior.get("content_path"),
                        "sha256": prior.get("sha256"),
                        "file_size_bytes": prior.get("file_size_bytes"),
                    }
                else:
                    datasets_preview[key] = {
                        "department_code": department,
                        "layer": layer,
                        "source_url": url,
                        "planned_action": "DOWNLOAD",
                        "status": "READY",
                    }

        return {
            "dry_run": True,
            "acquisition_id": None,
            "dataset_id": bundle.dataset_id,
            "domain": bundle.domain,
            "source": source_name,
            "configured_vintage": configured_vintage,
            "vintage": vintage,
            "format": "geojson",
            "compression": "gzip",
            "scope": {
                "type": scope_type,
                "codes": departments,
                "department_count": len(departments),
            },
            "layers": layers,
            "expected_dataset_count": len(departments) * len(layers),
            "reuse_candidate_count": len(prepared_results),
            "planned_reuse_count": len(prepared_results),
            "planned_download_count": len(pending_downloads),
            "preflight_checked_count": len(preflight_results),
            "preflight_status": (
                "SUCCESS" if preflight_results or not pending_downloads
                else "SKIPPED"
            ),
            "status": "DRY_RUN",
            "datasets": datasets_preview,
            "side_effects": {
                "database_writes": False,
                "bronze_writes": False,
                "manifest_write": False,
                "downloads": False,
            },
        }

    
    # L'identifiant est créé une seule fois. Le manifeste et le répertoire
    # d'acquisition partagent le même dossier parent.
    acquisition_id = uuid.uuid4()
    acquisition_id_str = str(acquisition_id)
    started_at = utc_now()

    manifest_relative = _safe_relative_path(
        storage["manifest_path"].format(
            acquisition_id=acquisition_id_str
        ),
        "storage.manifest_path",
    )
    manifest_path = bronze_root / manifest_relative
    acquisition_dir = manifest_path.parent

    expected_datasets = len(departments) * len(layers)
    manifest: dict[str, Any] = {
        "acquisition_id": acquisition_id_str,
        "dataset_id": bundle.dataset_id,
        "domain": bundle.domain,
        "source": source_name,
        "configured_vintage": configured_vintage,
        "vintage": vintage,
        "format": "geojson",
        "compression": "gzip",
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

    # Initialisation : créer d'abord le répertoire, puis enregistrer
    # l'acquisition RUNNING en base, et enfin écrire le manifeste RUNNING.
    acquisition_created = False

    try:
        acquisition_dir.mkdir(parents=True, exist_ok=False)

        create_acquisition(
            acquisition_id=acquisition_id,
            source_name=source_name,
            vintage=vintage,
            scope_type=scope_type,
            scope_codes=departments,
            manifest_path=str(manifest_path),
        )
        acquisition_created = True

        if execution.get("write_manifest", True):
            write_manifest(manifest_path, manifest)

    except Exception as exc:
        if acquisition_created:
            try:
                complete_acquisition(
                    acquisition_id=acquisition_id,
                    acquisition_status="FAILED",
                    manifest_path=str(manifest_path),
                    error_message=f"Échec de l'initialisation : {exc}",
                )
            except Exception:
                logger.exception(
                    "Impossible de clôturer l'acquisition %s après un échec "
                    "d'initialisation",
                    acquisition_id_str,
                )

        logger.exception(
            "Échec de l'initialisation de l'acquisition %s",
            acquisition_id_str,
        )
        raise

    except Exception as exc:
        # Si l'acquisition a été créée en base, tenter de la clôturer FAILED.
        # Une erreur de clôture ne doit pas masquer l'erreur d'initialisation.
        if acquisition_created:
            try:
                complete_acquisition(
                    acquisition_id=acquisition_id,
                    acquisition_status="FAILED",
                    manifest_path=str(manifest_path),
                    error_message=f"Échec de l'initialisation : {exc}",
                )
            except Exception:
                logger.exception(
                    "Impossible de clôturer l'acquisition %s après un échec "
                    "d'initialisation",
                    acquisition_id_str,
                )

        logger.exception(
            "Échec de l'initialisation de l'acquisition %s",
            acquisition_id_str,
        )
        raise

    logger.info(
        "Début acquisition %s - millésime %s",
        acquisition_id_str,
        vintage,
    )
    logger.info("Périmètre : %s | Départements : %s", scope_type, len(departments))
    logger.info("Couches sélectionnées : %s", ", ".join(layers))

    try:
        for department in departments:
            department_dir = acquisition_dir / vintage / department
            department_dir.mkdir(parents=True, exist_ok=True)

            for layer in layers:
                filename = _filename_for_layer(bundle, layer, department)
                destination = department_dir / filename
                dataset_key = f"{department}/{layer}"
                file_definition = _file_definition(bundle, layer)

                url = build_layer_url(
                    base_url=base_url,
                    vintage=vintage,
                    department=department,
                    layer=layer,
                    file_format=file_definition["format"],
                )

                if dataset_key in prepared_results:
                    result = prepared_results[dataset_key]
                    logger.info(
                        "[REUSE] Département %s - couche %s : aucun téléchargement",
                        department,
                        layer,
                    )
                else:
                    logger.info(
                        "[DOWNLOAD] Département %s - couche %s",
                        department,
                        layer,
                    )
                    content_suffix = "".join(Path(filename).suffixes)
                    result = download_layer(
                        url=url,
                        destination=destination,
                        content_root=content_root,
                        timeout=timeout,
                        retries=retries,
                        chunk_size=chunk_size,
                        content_suffix=content_suffix,
                    )

                persist_dataset_result(
                    acquisition_id=acquisition_id,
                    source_name=source_name,
                    vintage=vintage,
                    country_code=country_code,
                    scope_type="department",
                    scope_code=department,
                    resource_name=layer,
                    result=result,
                    file_format=file_definition["format"],
                    compression=file_definition["compression"],
                )

                # Champs de manifeste explicites pour l'audit.
                result.setdefault("layer", layer)
                result.setdefault("department_code", department)
                result.setdefault("source_url", result.get("url"))
                result.setdefault("stored_path", result.get("content_path"))
                result["download_status"] = result.get(
                    "acquisition_method", "FAILED"
                )
                result.setdefault(
                    "validation_status",
                    result.get("validation", {}).get("status", "NOT_RUN"),
                )
                manifest["datasets"][dataset_key] = result

                if execution.get("write_manifest", True):
                    write_manifest(manifest_path, manifest)

    except Exception as exc:
        logger.exception(
            "Erreur pendant l'acquisition %s",
            acquisition_id_str,
        )

        manifest["status"] = "FAILED"
        manifest["error"] = str(exc)
        manifest["completed_at"] = utc_now()

        # L'échec d'écriture du manifeste ne doit jamais empêcher
        # la tentative de clôture des métadonnées PostgreSQL.
        if execution.get("write_manifest", True):
            try:
                write_manifest(manifest_path, manifest)
            except Exception:
                logger.exception(
                    "Impossible d'écrire le manifeste FAILED de l'acquisition %s",
                    acquisition_id_str,
                )

        # La clôture PostgreSQL est toujours tentée.
        try:
            complete_acquisition(
                acquisition_id=acquisition_id,
                acquisition_status="FAILED",
                manifest_path=str(manifest_path),
                error_message=str(exc),
            )
        except Exception:
            logger.exception(
                "Impossible de finaliser les métadonnées de l'acquisition %s",
                acquisition_id_str,
            )

        # Conserve l'exception métier initiale, même si les opérations
        # de finalisation ont également échoué.
        raise
    successful = sum(
        1 for item in manifest["datasets"].values()
        if item["status"] == "SUCCESS"
    )
    failed = sum(
        1 for item in manifest["datasets"].values()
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

    manifest_write_error: Exception | None = None

    # L'écriture du manifeste et la clôture PostgreSQL sont deux opérations
    # indépendantes : une erreur d'écriture ne doit pas laisser l'acquisition
    # en RUNNING dans les métadonnées.
    if execution.get("write_manifest", True):
        try:
            write_manifest(manifest_path, manifest)
        except Exception as exc:
            manifest_write_error = exc
            manifest["status"] = "FAILED"
            manifest["error"] = (
                f"Échec de l'écriture du manifeste final : {exc}"
            )
            logger.exception(
                "Impossible d'écrire le manifeste final de l'acquisition %s",
                acquisition_id_str,
            )

    # La base est clôturée même si l'écriture du manifeste a échoué.
    complete_acquisition(
        acquisition_id=acquisition_id,
        acquisition_status=manifest["status"],
        manifest_path=str(manifest_path),
        error_message=(
            str(manifest_write_error)
            if manifest_write_error is not None
            else None
        ),
    )

    if manifest_write_error is not None:
        raise manifest_write_error

    logger.info(
        "Fin acquisition %s - statut %s",
        acquisition_id_str,
        manifest["status"],
    )
    manifest["manifest_path"] = str(manifest_path)
    return manifest


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Acquisition des données cadastrales Etalab (contrats V2)."
    )
    parser.add_argument(
        "--layers",
        nargs="+",
        help=(
            "Couches à acquérir. Sans cette option, les couches sélectionnées "
            "dans acquisition.yaml sont acquises."
        ),
    )
    parser.add_argument(
        "--scope",
        choices=("department", "national"),
        help=(
            "Type de périmètre. Remplace selection.scope.type dans le YAML. "
            "Sans cette option, le type configuré est conservé."
        ),
    )
    parser.add_argument(
        "--departments",
        nargs="+",
        metavar="CODE",
        help=(
            "Liste des départements à traiter (ex. --departments 30 34 66). "
            "Remplace selection.scope.codes dans le YAML."
        ),
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help=(
            "Prévisualise le périmètre, la réutilisation et la disponibilité "
            "des URL sans télécharger, écrire en Bronze ou modifier PostgreSQL."
        ),
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    manifest = acquire(
        layers_override=args.layers,
        scope_override=args.scope,
        departments_override=args.departments,
        dry_run=args.dry_run,
    )

    print("\nRésultat de l'acquisition")
    print("-------------------------")
    print(f"Mode           : {'DRY-RUN' if manifest.get('dry_run') else 'ACQUISITION'}")
    print(f"Acquisition ID : {manifest['acquisition_id'] or 'NON CRÉÉE'}")
    print(f"Millésime      : {manifest['vintage']}")
    print(f"Périmètre      : {manifest['scope']['type']}")
    print(f"Départements   : {manifest['scope']['department_count']}")
    print(f"Couches        : {', '.join(manifest['layers'])}")
    print(f"Statut         : {manifest['status']}")
    print(f"Réussites      : {manifest.get('successful_dataset_count', 0)}")
    print(f"Échecs         : {manifest.get('failed_dataset_count', 0)}")
    print(f"Datasets réutilisés : {manifest.get('reused_dataset_count', 0)}")
    print(f"Datasets téléchargés : {manifest.get('downloaded_dataset_count', 0)}")
    if manifest.get("dry_run"):
        print(f"Téléchargements prévus : {manifest.get('planned_download_count', 0)}")
        print(f"Réutilisations prévues : {manifest.get('planned_reuse_count', 0)}")
        print(f"Contrôles URL           : {manifest.get('preflight_checked_count', 0)}")
        print("Aucune écriture ni aucun téléchargement effectué.")
    else:
        print(f"Manifeste      : {manifest.get('manifest_path')}")

    if manifest["status"] not in {"SUCCESS", "DRY_RUN"}:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
