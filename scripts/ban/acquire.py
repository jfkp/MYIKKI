from __future__ import annotations

import argparse
import csv
import gzip
import json
import logging
import os
import re
import shutil
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.ban.config import load_ban_acquisition_configuration
from scripts.common.content_store import calculate_sha256, publish_content
from scripts.common.metadata import (
    complete_acquisition,
    create_acquisition,
    get_content_object,
    register_acquisition_dataset,
    register_content_object,
    register_dataset_version,
)

logger = logging.getLogger("ban-acquisition")
CHUNK_SIZE = 1024 * 1024
DEPARTMENT_CODE_RE = re.compile(r"^[0-9A-Z]{2,3}$")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _project_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else PROJECT_ROOT / path


def _normalise_department_codes(values: list[str] | None) -> list[str]:
    if not values:
        raise ValueError("Au moins un code département doit être fourni.")
    result: list[str] = []
    seen: set[str] = set()
    for raw_value in values:
        for candidate in str(raw_value).split(","):
            code = candidate.strip().upper()
            if not code:
                continue
            if not DEPARTMENT_CODE_RE.fullmatch(code):
                raise ValueError(f"Code département BAN invalide : {candidate!r}")
            if code not in seen:
                seen.add(code)
                result.append(code)
    if not result:
        raise ValueError("La liste des départements est vide.")
    return result


def resolve_targets(
    config: dict[str, Any],
    *,
    departments: list[str] | None = None,
    national: bool = False,
) -> list[dict[str, str]]:
    """Construit les cibles départementales ou nationales à acquérir."""
    if national and departments:
        raise ValueError("--national et --departments ne peuvent pas être utilisés ensemble.")

    source = config["source"]
    scope_config = source["scope"]
    urls = source["urls"]
    country_code = str(source["country_code"]).strip().upper()

    if national:
        scope_type = str(scope_config.get("national_type", "country"))
        scope_code = str(scope_config.get("national_code", country_code)).strip().upper()
        return [{
            "scope_type": scope_type,
            "scope_code": scope_code,
            "url": str(urls["national"]),
            "filename": str(config["acquisition"]["output"]["national_filename"]),
        }]

    if departments is None:
        configured_mode = scope_config.get("default_mode", "departments")
        if configured_mode == "national":
            return resolve_targets(config, national=True)
        configured_codes = scope_config.get("codes")
        if configured_codes is None:
            configured_codes = [scope_config.get("code")]
        departments = [str(code) for code in configured_codes]

    codes = _normalise_department_codes(departments)
    template = str(urls["department_template"])
    filename_template = str(config["acquisition"]["output"]["department_filename_template"])
    targets: list[dict[str, str]] = []
    for code in codes:
        targets.append({
            "scope_type": "department",
            "scope_code": code,
            "url": template.format(scope_code=code, country_code=country_code),
            "filename": filename_template.format(scope_code=code, country_code=country_code),
        })
    return targets


def _download_file(url: str, temporary_path: Path) -> tuple[int, str]:
    """Télécharge en streaming vers un fichier temporaire unique."""
    temporary_path.parent.mkdir(parents=True, exist_ok=True)
    downloaded = 0
    try:
        with requests.get(
            url,
            stream=True,
            timeout=(15, 180),
            headers={"User-Agent": "BAN-Geolocalisation/1.0"},
        ) as response:
            response.raise_for_status()
            expected_size_header = response.headers.get("Content-Length")
            with temporary_path.open("xb") as output:
                for chunk in response.iter_content(chunk_size=CHUNK_SIZE):
                    if chunk:
                        output.write(chunk)
                        downloaded += len(chunk)
                output.flush()
                os.fsync(output.fileno())
            if expected_size_header is not None:
                expected_size = int(expected_size_header)
                if downloaded != expected_size:
                    raise ValueError(
                        f"Taille HTTP incohérente : téléchargé={downloaded}, "
                        f"Content-Length={expected_size}."
                    )
            if downloaded <= 0:
                raise ValueError("Le serveur a fourni un fichier vide.")
            return downloaded, response.url
    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise


def _validate_gzip_file(path: Path) -> None:
    """Lit intégralement le flux GZIP pour vérifier décompression et CRC."""
    with gzip.open(path, "rb") as stream:
        while stream.read(CHUNK_SIZE):
            pass


def _validate_csv_file(
    path: Path,
    *,
    encoding: str,
    delimiter: str,
    expected_columns: list[str],
) -> tuple[int, int]:
    """Valide l'en-tête exact et le nombre de champs de chaque enregistrement."""
    records_read = 0
    with gzip.open(path, mode="rt", encoding=encoding, newline="") as stream:
        reader = csv.reader(stream, delimiter=delimiter, strict=True)
        header = next(reader, None)
        if not header:
            raise ValueError("En-tête CSV absent ou vide.")
        if len(header) != len(set(header)):
            raise ValueError("L'en-tête CSV contient des colonnes dupliquées.")
        if header != expected_columns:
            missing = sorted(set(expected_columns) - set(header))
            unexpected = sorted(set(header) - set(expected_columns))
            raise ValueError(
                "En-tête CSV incompatible avec acquisition.yaml. "
                f"Colonnes manquantes={missing}; colonnes inattendues={unexpected}; "
                f"ordre attendu={expected_columns}; ordre reçu={header}."
            )
        expected_count = len(header)
        for record_number, row in enumerate(reader, start=1):
            if len(row) != expected_count:
                raise ValueError(
                    f"Enregistrement CSV {record_number} : {len(row)} champs, "
                    f"{expected_count} attendus."
                )
            records_read += 1
    return records_read, len(expected_columns)


def _verify_registered_content(
    content_object: dict[str, Any],
    *,
    expected_sha256: str,
    expected_size: int,
    expected_compression: str,
) -> str:
    """Vérifie intégralement l'objet global avant sa réutilisation."""
    storage_path = content_object.get("storage_path")
    if not storage_path:
        raise RuntimeError(f"Objet {expected_sha256} enregistré sans storage_path.")
    path = Path(storage_path)
    if not path.is_file():
        raise FileNotFoundError(
            f"Objet déjà enregistré mais fichier absent : {path}. "
            "Aucune deuxième copie n'est créée automatiquement."
        )
    actual_size = path.stat().st_size
    if actual_size != expected_size or content_object.get("file_size_bytes") != expected_size:
        raise RuntimeError(
            f"Taille incohérente pour l'objet {expected_sha256} : "
            f"fichier={actual_size}, registre={content_object.get('file_size_bytes')}, "
            f"téléchargement={expected_size}."
        )
    if content_object.get("compression") != expected_compression:
        raise RuntimeError(
            f"Compression incohérente pour l'objet {expected_sha256} : "
            f"registre={content_object.get('compression')}, source={expected_compression}."
        )
    actual_hash = calculate_sha256(path)
    if actual_hash != expected_sha256:
        raise RuntimeError(f"SHA-256 incorrect pour l'objet enregistré {path}: {actual_hash}.")
    return str(storage_path)


def _publish_or_reuse_content(
    temporary_path: Path,
    *,
    content_root: Path,
    suffix: str,
    sha256: str,
    file_size_bytes: int,
    compression: str,
) -> tuple[str, bool]:
    """Réutilise d'abord le registre global, puis publie si le hash est inconnu."""
    existing = get_content_object(sha256)
    if existing is not None:
        storage_path = _verify_registered_content(
            existing,
            expected_sha256=sha256,
            expected_size=file_size_bytes,
            expected_compression=compression,
        )
        temporary_path.unlink(missing_ok=True)
        logger.info("Objet Content Store réutilisé : %s", storage_path)
        return storage_path, True

    object_path, reused_in_root = publish_content(
        temporary_path=temporary_path,
        content_root=content_root,
        expected_sha256=sha256,
        suffix=suffix,
    )
    storage_path = str(object_path.resolve())
    register_content_object(
        sha256=sha256,
        storage_path=storage_path,
        file_size_bytes=file_size_bytes,
        compression=compression,
    )
    return storage_path, reused_in_root


def _link_latest_file(source_path: Path, destination: Path) -> None:
    """Publie un pointeur latest atomique, de préférence sous forme de hardlink."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary_destination = destination.with_name(
        f".{destination.name}.{uuid.uuid4().hex}.tmp"
    )
    try:
        try:
            os.link(source_path, temporary_destination)
        except OSError:
            # Repli si le FS ne prend pas en charge les hardlinks.
            shutil.copyfile(source_path, temporary_destination)
        os.replace(temporary_destination, destination)
    finally:
        temporary_destination.unlink(missing_ok=True)


def _write_manifest(path: Path, manifest: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        with temporary_path.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(manifest, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary_path, path)
    finally:
        temporary_path.unlink(missing_ok=True)


def _process_target(
    *,
    acquisition_id: uuid.UUID,
    target: dict[str, str],
    source: dict[str, Any],
    config: dict[str, Any],
    expected_columns: list[str],
    incoming_directory: Path,
    content_root: Path,
    latest_directory: Path,
    acquisition_output_directory: Path,
    legacy_filename: str,
    legacy_single_department_code: str,
    write_legacy_alias: bool,
) -> dict[str, Any]:
    """Exécute un téléchargement et son enregistrement, isolément des autres cibles."""
    acquisition = config["acquisition"]
    output_config = acquisition["output"]
    validation_config = acquisition["validation"]
    source_name = source["name"]
    resource_name = source["resource_name"]
    country_code = source["country_code"].upper()
    scope_type = target["scope_type"]
    scope_code = target["scope_code"]
    source_url = target["url"]
    vintage = source["vintage"]
    file_format = source["format"].lower()
    compression = source["compression"].lower()
    encoding = source.get("encoding", "utf-8")
    delimiter = source.get("delimiter", ";")
    filename = target["filename"]

    temporary_path = incoming_directory / (
        f"{acquisition_id}-{scope_type}-{scope_code}-{uuid.uuid4().hex}.part"
    )
    association_id: int | None = None
    dataset_version_id: int | None = None
    sha256: str | None = None
    file_size_bytes: int | None = None
    content_path: str | None = None
    records_read: int | None = None
    column_count: int | None = None
    content_reused = False
    resolved_url: str | None = None
    latest_path: str | None = None
    content_ready = False

    try:
        association_id = register_acquisition_dataset(
            acquisition_id=acquisition_id,
            resource_name=resource_name,
            country_code=country_code,
            scope_type=scope_type,
            scope_code=scope_code,
            acquisition_status="RUNNING",
            source_url=source_url,
            attempts=1,
        )
        logger.info(
            "Début ressource BAN : %s/%s/%s (%s)",
            country_code, scope_type, scope_code, source_url,
        )
        downloaded_size, resolved_url = _download_file(source_url, temporary_path)
        logger.info(
            "Téléchargement terminé : périmètre=%s, octets=%s",
            scope_code, downloaded_size,
        )

        if validation_config.get("check_compression", True):
            if compression != "gzip":
                raise ValueError(f"Compression non prise en charge : {compression}")
            _validate_gzip_file(temporary_path)

        if validation_config.get("check_csv_structure", True):
            records_read, column_count = _validate_csv_file(
                temporary_path,
                encoding=encoding,
                delimiter=delimiter,
                expected_columns=expected_columns,
            )

        file_size_bytes = temporary_path.stat().st_size
        if file_size_bytes <= 0:
            raise ValueError("Le fichier téléchargé est vide.")
        sha256 = calculate_sha256(temporary_path)
        content_path, content_reused = _publish_or_reuse_content(
            temporary_path,
            content_root=content_root,
            suffix=str(config["storage"]["content_store"]["suffix"]),
            sha256=sha256,
            file_size_bytes=file_size_bytes,
            compression=compression,
        )
        content_ready = True

        dataset_version_id = register_dataset_version(
            source_name=source_name,
            resource_name=resource_name,
            country_code=country_code,
            scope_type=scope_type,
            scope_code=scope_code,
            vintage=vintage,
            file_format=file_format,
            compression=compression,
            sha256=sha256,
            file_size_bytes=file_size_bytes,
            bronze_path=content_path,
        )

        association_id = register_acquisition_dataset(
            acquisition_id=acquisition_id,
            resource_name=resource_name,
            country_code=country_code,
            scope_type=scope_type,
            scope_code=scope_code,
            acquisition_status="SUCCESS",
            source_url=source_url,
            dataset_version_id=dataset_version_id,
            sha256=sha256,
            file_size_bytes=file_size_bytes,
            bronze_path=content_path,
            attempts=1,
        )

        latest_path_obj = latest_directory / filename
        try:
            _link_latest_file(Path(content_path), latest_path_obj)
            latest_path = str(latest_path_obj.resolve())
        except Exception:
            # Le Content Store et les métadonnées sont la source de vérité.
            # Un pointeur latest défaillant est signalé, sans annuler l'acquisition.
            logger.exception("Impossible de mettre à jour le pointeur latest : %s", latest_path_obj)

        if write_legacy_alias and scope_type == "department" and scope_code == legacy_single_department_code:
            legacy_path = acquisition_output_directory / legacy_filename
            try:
                _link_latest_file(Path(content_path), legacy_path)
                logger.info("Alias historique latest mis à jour : %s", legacy_path)
            except Exception:
                logger.exception("Impossible de mettre à jour l'alias historique : %s", legacy_path)

        result = {
            "scope_type": scope_type,
            "scope_code": scope_code,
            "status": "SUCCESS",
            "source_url": source_url,
            "resolved_url": resolved_url,
            "filename": filename,
            "file_size_bytes": file_size_bytes,
            "sha256": sha256,
            "records_read": records_read,
            "column_count": column_count,
            "content_path": content_path,
            "content_reused": content_reused,
            "latest_path": latest_path,
            "dataset_version_id": dataset_version_id,
            "acquisition_dataset_id": association_id,
        }
        logger.info(
            "Ressource BAN réussie : %s/%s, version=%s, SHA-256=%s, reused=%s",
            scope_type, scope_code, dataset_version_id, sha256, content_reused,
        )
        return result

    except Exception as exc:
        temporary_path.unlink(missing_ok=True)
        error_message = f"{type(exc).__name__}: {exc}"[:10000]
        logger.exception("Échec ressource BAN %s/%s : %s", scope_type, scope_code, error_message)
        if association_id is not None:
            try:
                association_id = register_acquisition_dataset(
                    acquisition_id=acquisition_id,
                    resource_name=resource_name,
                    country_code=country_code,
                    scope_type=scope_type,
                    scope_code=scope_code,
                    acquisition_status="FAILED",
                    source_url=source_url,
                    dataset_version_id=dataset_version_id,
                    sha256=sha256 if content_ready else None,
                    file_size_bytes=file_size_bytes if content_ready else None,
                    bronze_path=content_path if content_ready else None,
                    attempts=1,
                    error_message=error_message,
                )
            except Exception:
                logger.exception("Impossible d'enregistrer l'association en FAILED (%s/%s).", scope_type, scope_code)
        return {
            "scope_type": scope_type,
            "scope_code": scope_code,
            "status": "FAILED",
            "source_url": source_url,
            "resolved_url": resolved_url,
            "filename": filename,
            "file_size_bytes": file_size_bytes,
            "sha256": sha256,
            "records_read": records_read,
            "column_count": column_count,
            "content_path": content_path,
            "content_reused": content_reused,
            "latest_path": latest_path,
            "dataset_version_id": dataset_version_id,
            "acquisition_dataset_id": association_id,
            "error_message": error_message,
        }


def acquire_ban(
    *,
    departments: list[str] | None = None,
    national: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Acquiert un ou plusieurs départements, ou le fichier national BAN."""
    config = load_ban_acquisition_configuration()
    source = config["source"]
    acquisition_config = config["acquisition"]
    output_config = acquisition_config["output"]
    validation_config = acquisition_config["validation"]
    manifest_config = acquisition_config["manifest"]
    content_config = config["storage"]["content_store"]

    if str(validation_config.get("checksum", "sha256")).lower() != "sha256":
        raise ValueError("Seul le checksum SHA-256 est pris en charge.")
    if acquisition_config.get("manifest", {}).get("retention", "all") != "all":
        raise ValueError("Cette version conserve tous les manifestes (retention=all).")

    targets = resolve_targets(config, departments=departments, national=national)
    expected_columns = [column["name"] for column in source["csv_schema"]["columns"]]
    source_name = source["name"]
    country_code = source["country_code"].upper()
    vintage = source["vintage"]
    scope_type = targets[0]["scope_type"]
    if any(target["scope_type"] != scope_type for target in targets):
        raise ValueError("Une acquisition ne peut pas mélanger plusieurs types de périmètre.")
    scope_codes = [target["scope_code"] for target in targets]

    if dry_run:
        plan = {
            "mode": "national" if scope_type == "country" else "departments",
            "source_name": source_name,
            "resource_name": source["resource_name"],
            "country_code": country_code,
            "scope_type": scope_type,
            "scope_codes": scope_codes,
            "targets": targets,
            "csv_columns": len(expected_columns),
            "content_store_root": str(_project_path(content_config["root"])),
        }
        logger.info("Simulation acquisition BAN :\n%s", json.dumps(plan, ensure_ascii=False, indent=2))
        return plan

    acquisition_id = uuid.uuid4()
    manifest_directory = _project_path(manifest_config["directory"])
    manifest_path = manifest_directory / f"acquisition_{acquisition_id}.json"
    acquisition_output_directory = _project_path(output_config["directory"])
    latest_directory = _project_path(output_config["latest_directory"])
    content_root = _project_path(content_config["root"])
    incoming_directory = content_root / ".incoming"
    legacy_filename = output_config["filename"]
    legacy_single_department_code = str(source.get("legacy_single_department_code", "34"))
    write_legacy_alias = (
        len(targets) == 1
        and targets[0]["scope_type"] == "department"
        and targets[0]["scope_code"] == legacy_single_department_code
    )

    started_at = utc_now()
    manifest: dict[str, Any] = {
        "manifest_version": 2,
        "acquisition_id": str(acquisition_id),
        "status": "RUNNING",
        "started_at": started_at,
        "source": {
            "name": source_name,
            "resource_name": source["resource_name"],
            "country_code": country_code,
            "vintage": vintage,
            "format": source["format"],
            "compression": source["compression"],
            "encoding": source.get("encoding", "utf-8"),
            "delimiter": source.get("delimiter", ";"),
        },
        "scope": {
            "type": scope_type,
            "codes": scope_codes,
        },
        "expected_columns": expected_columns,
        "datasets": [],
    }

    acquisition_created = False
    try:
        create_acquisition(
            acquisition_id=acquisition_id,
            source_name=source_name,
            vintage=vintage,
            scope_type=scope_type,
            scope_codes=scope_codes,
            manifest_path=str(manifest_path.resolve()),
        )
        acquisition_created = True
        logger.info(
            "Acquisition BAN créée : %s | périmètre=%s | codes=%s",
            acquisition_id, scope_type, ",".join(scope_codes),
        )

        results: list[dict[str, Any]] = []
        for target in targets:
            result = _process_target(
                acquisition_id=acquisition_id,
                target=target,
                source=source,
                config=config,
                expected_columns=expected_columns,
                incoming_directory=incoming_directory,
                content_root=content_root,
                latest_directory=latest_directory,
                acquisition_output_directory=acquisition_output_directory,
                legacy_filename=legacy_filename,
                legacy_single_department_code=legacy_single_department_code,
                write_legacy_alias=write_legacy_alias,
            )
            results.append(result)

        success_count = sum(item["status"] == "SUCCESS" for item in results)
        failure_count = len(results) - success_count
        if success_count == len(results):
            overall_status = "SUCCESS"
        elif success_count > 0:
            overall_status = "PARTIAL"
        else:
            overall_status = "FAILED"

        completed_at = utc_now()
        manifest.update({
            "status": overall_status,
            "completed_at": completed_at,
            "summary": {
                "target_count": len(results),
                "success_count": success_count,
                "failure_count": failure_count,
            },
            "datasets": results,
        })
        _write_manifest(manifest_path, manifest)

        error_message = None
        if failure_count:
            error_message = (
                f"Échec de {failure_count} ressource(s) sur {len(results)}. "
                "Consulter les détails dans le manifeste."
            )
        complete_acquisition(
            acquisition_id=acquisition_id,
            acquisition_status=overall_status,
            manifest_path=str(manifest_path.resolve()),
            error_message=error_message,
        )

        summary = {
            "acquisition_id": acquisition_id,
            "status": overall_status,
            "scope_type": scope_type,
            "scope_codes": scope_codes,
            "success_count": success_count,
            "failure_count": failure_count,
            "datasets": results,
            "manifest_path": str(manifest_path.resolve()),
        }
        logger.info(
            "Acquisition BAN terminée : id=%s, status=%s, succès=%s, échecs=%s",
            acquisition_id, overall_status, success_count, failure_count,
        )
        logger.info("Manifeste : %s", manifest_path.resolve())
        if len(targets) == 1 and write_legacy_alias:
            logger.info(
                "Alias latest historique : %s",
                (acquisition_output_directory / legacy_filename).resolve(),
            )
        elif len(targets) > 1:
            logger.info(
                "Pointeurs latest par département : %s",
                latest_directory.resolve(),
            )
        return summary

    except Exception as exc:
        if acquisition_created:
            error_message = f"{type(exc).__name__}: {exc}"[:10000]
            manifest.update({
                "status": "FAILED",
                "completed_at": utc_now(),
                "fatal_error": error_message,
            })
            try:
                _write_manifest(manifest_path, manifest)
            except Exception:
                logger.exception("Impossible d'écrire le manifeste d'échec BAN.")
            try:
                complete_acquisition(
                    acquisition_id=acquisition_id,
                    acquisition_status="FAILED",
                    manifest_path=str(manifest_path.resolve()),
                    error_message=error_message,
                )
            except Exception:
                logger.exception("Impossible de clôturer l'acquisition BAN en FAILED.")
        raise


def _parse_department_arguments(values: list[str] | None) -> list[str] | None:
    if values is None:
        return None
    return _normalise_department_codes(values)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Acquiert la BAN pour un ou plusieurs départements, ou pour la France entière. "
            "Sans option, utilise le périmètre configuré (département 34 par défaut)."
        )
    )
    parser.add_argument(
        "--departments",
        action="append",
        metavar="CODES",
        help="Liste de codes séparés par des virgules (ex. 34,30,13). Option répétable.",
    )
    parser.add_argument(
        "--national",
        action="store_true",
        help="Acquiert le fichier national France (scope country/FR).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Affiche les URL et les périmètres sans télécharger ni écrire en base.",
    )
    args = parser.parse_args()

    try:
        departments = _parse_department_arguments(args.departments)
        result = acquire_ban(
            departments=departments,
            national=args.national,
            dry_run=args.dry_run,
        )
        if args.dry_run:
            return 0
        status = result["status"]
        return 0 if status == "SUCCESS" else 2 if status == "PARTIAL" else 1
    except Exception:
        logger.exception("Le pipeline d'acquisition BAN s'est terminé en échec.")
        return 1


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )
    raise SystemExit(main())
