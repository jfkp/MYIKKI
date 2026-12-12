from __future__ import annotations

import argparse
import json
import logging
import os
import re
import shutil
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

from scripts.common.config_loader import load_yaml
from scripts.common.content_store import calculate_sha256, publish_content
from scripts.common.metadata import (
    create_acquisition,
    complete_acquisition,
    register_content_object,
    register_dataset_version,
    register_acquisition_dataset,
)
from scripts.common.paths import PROJECT_ROOT
from scripts.bdtopo.catalog import check_archive_url
from scripts.bdtopo.validate import (
    inspect_archive,
    extract_geopackage,
    validate_geopackage,
)

logger = logging.getLogger("bdtopo.acquire")


# ---------------------------------------------------------------------
# Fonctions communes
# ---------------------------------------------------------------------


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )
    os.replace(temporary, path)


def download_archive(
    url: str,
    destination: Path,
    timeout: int,
    retries: int,
    chunk_size: int,
) -> dict[str, Any]:
    """Télécharge une archive en flux, avec nouvelles tentatives."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    part_path = destination.with_suffix(destination.suffix + ".part")
    last_error: str | None = None

    for attempt in range(1, retries + 2):
        try:
            part_path.unlink(missing_ok=True)
            with requests.get(url, stream=True, timeout=timeout) as response:
                response.raise_for_status()
                with part_path.open("wb") as stream:
                    for chunk in response.iter_content(chunk_size=chunk_size):
                        if chunk:
                            stream.write(chunk)

            if not part_path.is_file() or part_path.stat().st_size == 0:
                raise ValueError("Le téléchargement a produit un fichier vide.")

            os.replace(part_path, destination)
            return {
                "path": destination,
                "file_size_bytes": destination.stat().st_size,
                "sha256": calculate_sha256(destination),
                "attempts": attempt,
                "downloaded_at": utc_now(),
            }
        except Exception as exc:
            last_error = str(exc)
            logger.warning(
                "Téléchargement échoué (%s/%s) : %s",
                attempt,
                retries + 1,
                last_error,
            )
            part_path.unlink(missing_ok=True)
            if attempt <= retries:
                time.sleep(min(2**attempt, 30))

    raise RuntimeError(
        f"Échec du téléchargement après {retries + 1} tentative(s) : {last_error}"
    )


# ---------------------------------------------------------------------
# Résolution du périmètre et des couches
# ---------------------------------------------------------------------


def resolve_scope(
    scope_config: dict[str, Any],
    departments_override: list[str] | None = None,
) -> tuple[str, list[str]]:
    """
    Résout le périmètre d'acquisition.

    department : un ou plusieurs départements explicitement sélectionnés.
    national   : périmètre national représenté par une liste explicite de codes.

    Le mode national n'effectue pas de découverte automatique des codes.
    --departments remplace les codes du YAML et transforme cette exécution
    ponctuelle en acquisition de périmètre department.
    """
    scope_type = str(scope_config.get("type", "")).strip().lower()

    if departments_override is not None:
        scope_type = "department"
        raw_codes: list[Any] = departments_override
    else:
        raw_codes = scope_config.get("codes")

    if scope_type not in {"department", "national"}:
        raise ValueError(
            f"Type de périmètre non supporté : {scope_type!r}. "
            "Valeurs acceptées : 'department' ou 'national'."
        )

    if not isinstance(raw_codes, list) or not raw_codes:
        raise ValueError(
            "Le périmètre doit contenir au moins un code dans scope.codes "
            "ou via --departments."
        )

    # Même règle de validation que le module Cadastre.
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
            raise ValueError(
                f"Code départemental invalide : {raw_code!r} "
                f"(normalisé : {code!r})."
            )

        if code in seen:
            logger.warning("Département dupliqué ignoré : %s", code)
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
    """Résout la sélection de couches, en conservant l'ordre du YAML."""
    if not isinstance(configured_layers, list) or not configured_layers:
        raise ValueError("Aucune couche n'est configurée dans acquisition.layers.")

    configured = [str(layer).strip() for layer in configured_layers]
    if any(not layer for layer in configured):
        raise ValueError("Le YAML contient un nom de couche vide.")
    if len(configured) != len(set(configured)):
        raise ValueError("Le YAML contient des couches configurées en doublon.")

    if layers_override is None:
        return configured

    requested = [str(layer).strip() for layer in layers_override]
    if not requested or any(not layer for layer in requested):
        raise ValueError("--layers doit contenir au moins un nom de couche non vide.")

    unknown = sorted(set(requested) - set(configured))
    if unknown:
        raise ValueError(
            "Couches inconnues ou non configurées dans le YAML : "
            + ", ".join(unknown)
        )

    # Déduplication en conservant l'ordre donné en CLI.
    return list(dict.fromkeys(requested))


def _department_token(department: str) -> str:
    """Construit le segment IGN : D034, D02A, D02B, D971, etc."""
    if department.isdigit():
        return f"D{int(department):03d}"
    return f"D{department}"


def build_department_resources(
    dataset: dict[str, Any],
    department: str,
) -> dict[str, str]:
    """Décline les chemins IGN du département modèle du YAML."""
    token = _department_token(department)
    template_token = str(dataset.get("department_token", "D034")).upper()

    required = ("product_directory", "archive_filename", "archive_url", "gpkg_filename")
    missing = [key for key in required if not dataset.get(key)]
    if missing:
        raise ValueError(
            "Configuration dataset incomplète ; champs requis pour construire "
            "les ressources par département : " + ", ".join(missing)
        )

    def replace_department(value: Any) -> str:
        text = str(value)
        if "{department}" in text or "{department_token}" in text:
            return text.format(
                department=department,
                department_token=token,
                vintage=str(dataset.get("vintage", "")),
            )
        if template_token not in text:
            raise ValueError(
                f"Impossible de décliner la ressource {text!r} pour le département "
                f"{department} : segment modèle {template_token!r} absent. "
                "Renseigner dataset.department_token ou un placeholder {department_token}."
            )
        return text.replace(template_token, token)

    return {
        "product_directory": replace_department(dataset["product_directory"]),
        "archive_filename": replace_department(dataset["archive_filename"]),
        "archive_url": replace_department(dataset["archive_url"]),
        "gpkg_filename": replace_department(dataset["gpkg_filename"]),
    }


# ---------------------------------------------------------------------
# Acquisition multi-départementale
# ---------------------------------------------------------------------


def acquire(
    config_path: Path | None = None,
    departments_override: list[str] | None = None,
    layers_override: list[str] | None = None,
) -> dict[str, Any]:
    config_path = config_path or (
        PROJECT_ROOT / "config" / "bdtopo" / "acquisition.yaml"
    )
    config = load_yaml(config_path)

    source = config["source"]
    dataset = config["dataset"]
    scope_config = config["scope"]
    settings = config["acquisition"]
    storage = config["storage"]
    metadata = config["metadata"]

    source_name = str(metadata["source_name"])
    vintage = str(dataset["vintage"])
    scope_type, departments = resolve_scope(scope_config, departments_override)
    country_code = str(
        scope_config.get("country_code", metadata.get("country_code", "FR"))
    ).strip().upper()
    if len(country_code) != 2 or not country_code.isalpha():
        raise ValueError(f"Code pays invalide : {country_code!r}")

    # Le contrat complet doit toujours contenir les 56 couches IGN.
    configured_layers = settings.get("layers", settings.get("expected_layers"))
    if not isinstance(configured_layers, list):
        raise ValueError(
            "La configuration doit définir acquisition.layers "
            "(ou acquisition.expected_layers)."
        )
    if len(configured_layers) != 56 or len(set(configured_layers)) != 56:
        raise ValueError(
            "Le contrat BD TOPO doit contenir exactement 56 couches distinctes ; "
            f"reçu {len(configured_layers)} élément(s), {len(set(configured_layers))} distinct(s)."
        )

    selected_layers = resolve_layers(configured_layers, layers_override)

    timeout = int(settings["timeout_seconds"])
    retries = int(settings["retries"])
    chunk_size = int(settings["chunk_size"])
    if timeout <= 0 or retries < 0 or chunk_size <= 0:
        raise ValueError("timeout_seconds/chunk_size doivent être positifs et retries >= 0.")

    compression = str(source.get("compression", source.get("archive_format", "7z"))).lower()
    if compression != "7z":
        raise ValueError(f"Compression d'archive non supportée : {compression!r}")

    bronze_root = PROJECT_ROOT / storage["bronze_dir"]
    raw_root = PROJECT_ROOT / storage["raw_dir"]
    if storage.get("extracted_dir"):
        extracted_root = Path(storage["extracted_dir"])
        if not extracted_root.is_absolute():
            extracted_root = PROJECT_ROOT / extracted_root
    else:
        # Dans la configuration historique, extracted_subdir est relatif à Bronze.
        extracted_root = bronze_root / storage.get("extracted_subdir", "extracted")

    content_root = bronze_root / "objects" / "sha256"
    acquisitions_root = bronze_root / "acquisitions"
    acquisition_id = uuid.uuid4()
    acquisition_dir = acquisitions_root / str(acquisition_id)
    manifest_path = acquisition_dir / "manifest.json"
    acquisition_dir.mkdir(parents=True, exist_ok=False)

    manifest: dict[str, Any] = {
        "acquisition_id": str(acquisition_id),
        "source": source_name,
        "product": source.get("product"),
        "product_version": source.get("product_version", source.get("version")),
        "vintage": vintage,
        "scope": {
            "type": scope_type,
            "codes": departments,
            "country_code": country_code,
        },
        "configured_layer_count": len(configured_layers),
        "selected_layer_count": len(selected_layers),
        "selected_layers": selected_layers,
        "departments": {},
        "status": "RUNNING",
        "started_at": utc_now(),
        "completed_at": None,
    }
    write_json(manifest_path, manifest)

    create_acquisition(
        acquisition_id=acquisition_id,
        source_name=source_name,
        vintage=vintage,
        scope_type=scope_type,
        scope_codes=departments,
        manifest_path=str(manifest_path),
    )

    try:
        for department in departments:
            resources = build_department_resources(dataset, department)
            archive_url = resources["archive_url"]
            archive_filename = resources["archive_filename"]
            gpkg_filename = resources["gpkg_filename"]

            department_work_dir = raw_root / str(acquisition_id) / department
            archive_work = department_work_dir / archive_filename
            extracted_dir = extracted_root / str(acquisition_id) / department
            extracted_dir.mkdir(parents=True, exist_ok=False)

            department_result: dict[str, Any] = {
                "department": department,
                "status": "RUNNING",
                "archive": {
                    "filename": archive_filename,
                    "url": archive_url,
                    "format": compression,
                    "sha256": None,
                    "file_size_bytes": None,
                    "content_store_path": None,
                },
                "geopackage": {
                    "filename": gpkg_filename,
                    "path": None,
                    "crs": source.get("crs", "EPSG:2154"),
                },
                "layers": {},
                "started_at": utc_now(),
                "completed_at": None,
            }
            manifest["departments"][department] = department_result
            write_json(manifest_path, manifest)

            logger.info(
                "Département %s : acquisition de l'archive et traitement de %s couche(s).",
                department,
                len(selected_layers),
            )

            preflight = check_archive_url(archive_url, timeout=min(timeout, 60))
            if not preflight.available:
                raise RuntimeError(
                    f"Archive BD TOPO indisponible pour le département {department} : "
                    f"HTTP={preflight.status_code}, erreur={preflight.error}, "
                    f"URL finale={preflight.final_url}"
                )
            department_result["preflight"] = {
                "status_code": preflight.status_code,
                "content_length": preflight.content_length,
                "final_url": preflight.final_url,
                "checked_at": utc_now(),
            }

            downloaded = download_archive(
                url=archive_url,
                destination=archive_work,
                timeout=timeout,
                retries=retries,
                chunk_size=chunk_size,
            )

            archive_check = inspect_archive(archive_work, gpkg_filename)
            sha256 = str(downloaded["sha256"])
            file_size_bytes = int(downloaded["file_size_bytes"])

            bronze_path, content_reused = publish_content(
                temporary_path=archive_work,
                content_root=content_root,
                expected_sha256=sha256,
                suffix=".7z",
            )
            bronze_path = Path(bronze_path)

            register_content_object(
                sha256=sha256,
                storage_path=str(bronze_path),
                file_size_bytes=file_size_bytes,
                compression="7z",
            )

            gpkg_member = archive_check["gpkg_member"]
            gpkg_path = extract_geopackage(
                archive_path=bronze_path,
                extraction_dir=extracted_dir,
                gpkg_member=gpkg_member,
                expected_gpkg=gpkg_filename,
            )

            # La validation porte sur la sélection demandée. Le contrôle de
            # l'archive et l'extraction portent toujours sur le GeoPackage complet.
            gpkg_validation = validate_geopackage(
                gpkg_path=gpkg_path,
                expected_layers=selected_layers,
                expected_crs=str(source.get("crs", "EPSG:2154")),
            )

            for layer_name in selected_layers:
                version_id = register_dataset_version(
                    source_name=source_name,
                    resource_name=layer_name,
                    country_code=country_code,
                    scope_type="department",
                    scope_code=department,
                    vintage=vintage,
                    file_format="gpkg",
                    compression="7z",
                    sha256=sha256,
                    file_size_bytes=file_size_bytes,
                    bronze_path=str(bronze_path),
                )
                association_id = register_acquisition_dataset(
                    acquisition_id=acquisition_id,
                    resource_name=layer_name,
                    country_code=country_code,
                    scope_type="department",
                    scope_code=department,
                    acquisition_status="SUCCESS",
                    source_url=archive_url,
                    dataset_version_id=version_id,
                    sha256=sha256,
                    file_size_bytes=file_size_bytes,
                    bronze_path=str(bronze_path),
                    attempts=int(downloaded["attempts"]),
                )
                department_result["layers"][layer_name] = {
                    "status": "SUCCESS",
                    "dataset_version_id": version_id,
                    "acquisition_dataset_id": association_id,
                    "sha256": sha256,
                    "file_size_bytes": file_size_bytes,
                }

            department_result["archive"].update(
                {
                    "sha256": sha256,
                    "file_size_bytes": file_size_bytes,
                    "content_store_path": str(bronze_path),
                    "content_reused": content_reused,
                    "attempts": downloaded["attempts"],
                    "downloaded_at": downloaded["downloaded_at"],
                    **archive_check,
                }
            )
            department_result["geopackage"].update(
                {"path": str(gpkg_path), **gpkg_validation}
            )
            department_result["status"] = "SUCCESS"
            department_result["completed_at"] = utc_now()
            write_json(manifest_path, manifest)

            # Nettoyage du seul fichier de travail : l'objet Bronze est conservé.
            archive_work.unlink(missing_ok=True)
            try:
                if department_work_dir.exists() and not any(department_work_dir.iterdir()):
                    department_work_dir.rmdir()
            except OSError:
                logger.warning("Nettoyage impossible : %s", department_work_dir)

            logger.info(
                "Département %s terminé : %s couche(s), SHA256=%s",
                department,
                len(selected_layers),
                sha256,
            )

        manifest["status"] = "SUCCESS"
        manifest["completed_at"] = utc_now()
        write_json(manifest_path, manifest)
        complete_acquisition(
            acquisition_id=acquisition_id,
            acquisition_status="SUCCESS",
            manifest_path=str(manifest_path),
        )

        logger.info(
            "Acquisition BD TOPO terminée : %s | %s département(s) | %s couche(s) sélectionnée(s)",
            acquisition_id,
            len(departments),
            len(selected_layers),
        )
        return manifest

    except Exception as exc:
        logger.exception("Échec acquisition BD TOPO %s", acquisition_id)
        manifest["status"] = "FAILED"
        manifest["error_message"] = str(exc)
        manifest["completed_at"] = utc_now()
        write_json(manifest_path, manifest)
        try:
            complete_acquisition(
                acquisition_id=acquisition_id,
                acquisition_status="FAILED",
                manifest_path=str(manifest_path),
                error_message=str(exc)[:4000],
            )
        except Exception:
            logger.exception("Impossible de clôturer l'acquisition en FAILED.")
        # Élimine les téléchargements temporaires incomplets ; le content store
        # Bronze n'est pas touché.
        shutil.rmtree(raw_root / str(acquisition_id), ignore_errors=True)
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description="Acquisition Bronze BD TOPO IGN")
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Chemin du YAML d'acquisition.",
    )
    parser.add_argument(
        "--departments",
        nargs="+",
        default=None,
        metavar="CODE",
        help=(
            "Départements à acquérir. Remplace scope.codes du YAML et exécute "
            "un périmètre department. Exemple : --departments 34 30."
        ),
    )
    parser.add_argument(
        "--layers",
        nargs="+",
        default=None,
        metavar="COUCHE",
        help=(
            "Sous-ensemble des couches configurées à valider et à enregistrer. "
            "Sans ce paramètre, les 56 couches du YAML sont sélectionnées."
        ),
    )
    parser.add_argument("--log-level", default="INFO")
    args = parser.parse_args()

    logging.basicConfig(
        level=getattr(logging, args.log_level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )

    result = acquire(
        config_path=args.config,
        departments_override=args.departments,
        layers_override=args.layers,
    )
    manifest_path = (
        PROJECT_ROOT
        / "data"
        / "bronze"
        / "bdtopo"
        / "acquisitions"
        / result["acquisition_id"]
        / "manifest.json"
    )
    print(
        json.dumps(
            {
                "acquisition_id": result["acquisition_id"],
                "status": result["status"],
                "scope": result["scope"],
                "department_count": len(result["departments"]),
                "selected_layer_count": result["selected_layer_count"],
                "selected_layers": result["selected_layers"],
                "manifest_path": str(manifest_path),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
