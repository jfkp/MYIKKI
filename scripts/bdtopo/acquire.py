from __future__ import annotations

import argparse
import json
import logging
import os
import re
import shutil
import time
import uuid
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import quote

import requests

from scripts.common.config_bundle import load_config_bundle
from scripts.common.content_store import calculate_sha256, publish_content
from scripts.common.metadata import (
    create_acquisition,
    complete_acquisition,
    find_reusable_dataset,
    get_content_object,
    register_acquisition_dataset,
    register_content_object,
    register_dataset_version,
)
from scripts.common.paths import PROJECT_ROOT
from scripts.bdtopo.catalog import check_archive_url
from scripts.bdtopo.validate import (
    extract_geopackage,
    inspect_archive,
    validate_geopackage,
)

logger = logging.getLogger("bdtopo.acquire")
BASE_URL = "https://data.geopf.fr/telechargement"
ATOM_NS = {"atom": "http://www.w3.org/2005/Atom"}
USER_AGENT = "ban-geolocalisation-bdtopo-acquisition/2.0"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    os.replace(tmp, path)


def normalize_department(value: Any) -> str:
    if isinstance(value, bool):
        raise ValueError(f"Code départemental invalide : {value!r}")
    code = str(value).strip().upper()
    if code.isdigit() and len(code) == 1:
        code = code.zfill(2)
    pattern = r"^(?:0[1-9]|1[0-9]|2[1-9]|[3-8][0-9]|9[0-5]|2A|2B|97[1-6])$"
    if not re.fullmatch(pattern, code):
        raise ValueError(f"Code départemental invalide : {value!r}")
    return code


def resolve_scope(scope_config: dict[str, Any], departments_override: list[str] | None = None) -> tuple[str, list[str]]:
    scope_type = str(scope_config.get("type", "")).strip().lower()
    raw_codes = departments_override if departments_override is not None else scope_config.get("codes")
    if departments_override is not None:
        scope_type = "department"
    if scope_type not in {"department", "national"}:
        raise ValueError(f"Type de périmètre non supporté : {scope_type!r}.")
    if not isinstance(raw_codes, list) or not raw_codes:
        raise ValueError("Le périmètre doit contenir au moins un code dans selection.scope.codes.")
    codes = list(dict.fromkeys(normalize_department(x) for x in raw_codes))
    if len(codes) != len(raw_codes):
        logger.warning("Les codes départementaux en doublon ont été ignorés.")
    return scope_type, codes


def resolve_layers(configured: tuple[str, ...], override: list[str] | None, allow_override: bool) -> list[str]:
    base = list(configured)
    if not base or len(base) != len(set(base)):
        raise ValueError("Le contrat Dataset/Acquisition doit définir des couches distinctes.")
    if override is None:
        return base
    if not allow_override:
        raise ValueError("La surcharge des couches est désactivée dans acquisition.yaml.")
    if not override or any(not isinstance(x, str) or not x.strip() for x in override):
        raise ValueError("--layers doit contenir au moins un nom de couche non vide.")
    if len(override) != len(set(override)):
        raise ValueError("--layers contient des doublons.")
    unknown = sorted(set(override) - set(base))
    if unknown:
        raise ValueError(f"Couches non configurées : {unknown}.")
    return list(override)


def department_zone(department: str) -> str:
    return f"D{int(department):03d}" if department.isdigit() else f"D{department}"


def _feed(session: requests.Session, url: str, params: dict[str, Any] | None = None) -> ET.Element:
    response = session.get(url, params=params, timeout=(30, 180))
    response.raise_for_status()
    try:
        return ET.fromstring(response.content)
    except ET.ParseError as exc:
        raise RuntimeError(f"Réponse IGN non XML/Atom : {response.url}") from exc


def _entries(root: ET.Element) -> list[ET.Element]:
    return root.findall(".//atom:entry", ATOM_NS)


def _entry_text(entry: ET.Element, field: str) -> str:
    node = entry.find(field, ATOM_NS)
    return (node.text or "").strip() if node is not None else ""


def _entry_links(entry: ET.Element) -> list[dict[str, str]]:
    return [{"href": n.attrib.get("href", ""), "rel": n.attrib.get("rel", ""), "type": n.attrib.get("type", "")}
            for n in entry.findall("atom:link", ATOM_NS)]


def resolve_ign_archive(session: requests.Session, department: str, edition: str, product_version: str) -> tuple[str, str, str, str]:
    """Résout l'édition puis l'archive via GetResource/GetSubResource IGN."""
    zone = department_zone(department)
    edition_date = edition if re.fullmatch(r"\d{4}-\d{2}-\d{2}", edition) else f"{edition}-15"
    version_token = product_version.replace(".", "-")
    expected = f"BDTOPO_{version_token}_TOUSTHEMES_GPKG_LAMB93_{zone}_{edition_date}"
    root = _feed(session, f"{BASE_URL}/resource/BDTOPO", {
        "lang": "fre", "zone": zone, "format": "GPKG", "page": 1, "limit": 50,
    })
    matches = []
    for entry in _entries(root):
        title, ident, links = _entry_text(entry, "atom:title"), _entry_text(entry, "atom:id"), _entry_links(entry)
        searchable = " ".join([title, ident, *(x["href"] for x in links)])
        if expected.casefold() in searchable.casefold():
            matches.append((title or expected, links))
    if len(matches) != 1:
        available = [_entry_text(e, "atom:title") for e in _entries(root)]
        raise RuntimeError(f"Ressource IGN {expected!r} : {len(matches)} correspondance(s). Catalogue : {available}")
    resource_title, _ = matches[0]
    sub_url = f"{BASE_URL}/resource/BDTOPO/{quote(expected, safe='')}"
    subfeed = _feed(session, sub_url, {"page": 1, "limit": 50})
    archive_matches: list[tuple[str, str]] = []
    for entry in _entries(subfeed):
        title, ident, links = _entry_text(entry, "atom:title"), _entry_text(entry, "atom:id"), _entry_links(entry)
        for candidate in [title, ident, *(x["href"] for x in links)]:
            candidate = candidate.strip()
            if ".7z" in candidate.lower():
                filename = PurePosixPath(candidate.split("?")[0].replace("\\", "/")).name
                if filename.lower().endswith(".7z"):
                    hrefs = [x["href"] for x in links if x["href"]]
                    archive_matches.append((filename, hrefs[0] if hrefs else ""))
                    break
    unique = list(dict.fromkeys(name for name, _ in archive_matches))
    if len(unique) > 1:
        raise RuntimeError(f"Plusieurs archives IGN .7z correspondent à {expected} : {unique}")
    filename = unique[0] if unique else f"{expected}.7z"
    # URL canonique documentée par l'API IGN ; aucune URL départementale n'est inventée.
    url = f"{BASE_URL}/download/BDTOPO/{quote(expected, safe='')}/{quote(filename, safe='')}"
    return resource_title, expected, filename, url


def download_archive(url: str, destination: Path, timeout: int, retries: int, chunk_size: int) -> dict[str, Any]:
    destination.parent.mkdir(parents=True, exist_ok=True)
    part = destination.with_suffix(destination.suffix + ".part")
    last_error = None
    for attempt in range(1, retries + 2):
        try:
            part.unlink(missing_ok=True)
            with requests.get(url, stream=True, timeout=(min(30, timeout), timeout), headers={"User-Agent": USER_AGENT}) as response:
                response.raise_for_status()
                with part.open("wb") as stream:
                    for chunk in response.iter_content(chunk_size=chunk_size):
                        if chunk:
                            stream.write(chunk)
            if not part.is_file() or part.stat().st_size == 0:
                raise ValueError("Le téléchargement a produit un fichier vide.")
            os.replace(part, destination)
            return {"path": destination, "file_size_bytes": destination.stat().st_size,
                    "sha256": calculate_sha256(destination), "attempts": attempt, "downloaded_at": utc_now()}
        except Exception as exc:
            last_error = str(exc)
            logger.warning("Téléchargement échoué (%s/%s) : %s", attempt, retries + 1, exc)
            part.unlink(missing_ok=True)
            if attempt <= retries:
                time.sleep(min(2 ** attempt, 30))
    raise RuntimeError(f"Échec du téléchargement après {retries + 1} tentative(s) : {last_error}")


def _safe_relative_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(PROJECT_ROOT.resolve()).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def _record_layer_metadata(acquisition_id: uuid.UUID, layers: list[str], source_name: str,
                           country_code: str, department: str, vintage: str, source_url: str,
                           gpkg_sha: str, gpkg_size: int, gpkg_path: Path, attempts: int) -> dict[str, Any]:
    results = {}
    for layer in layers:
        version_id = register_dataset_version(
            source_name=source_name, resource_name=layer, country_code=country_code,
            scope_type="department", scope_code=department, vintage=vintage,
            file_format="gpkg", compression=None, sha256=gpkg_sha,
            file_size_bytes=gpkg_size, bronze_path=str(gpkg_path),
        )
        association_id = register_acquisition_dataset(
            acquisition_id=acquisition_id, resource_name=layer, country_code=country_code,
            scope_type="department", scope_code=department, acquisition_status="SUCCESS",
            source_url=source_url, dataset_version_id=version_id, sha256=gpkg_sha,
            file_size_bytes=gpkg_size, bronze_path=str(gpkg_path), attempts=attempts,
        )
        results[layer] = {"status": "SUCCESS", "dataset_version_id": version_id,
                          "acquisition_dataset_id": association_id, "sha256": gpkg_sha,
                          "file_size_bytes": gpkg_size}
    return results


def _register_failed_layers(acquisition_id: uuid.UUID, layers: list[str], country_code: str,
                            department: str, source_url: str, error: str, attempts: int = 0) -> None:
    for layer in layers:
        try:
            register_acquisition_dataset(
                acquisition_id=acquisition_id, resource_name=layer, country_code=country_code,
                scope_type="department", scope_code=department, acquisition_status="FAILED",
                source_url=source_url, attempts=attempts, error_message=error[:4000],
            )
        except Exception:
            logger.exception("Impossible d'enregistrer l'échec de %s/%s", department, layer)


def _try_reuse(layers: list[str], source_name: str, vintage: str, country_code: str,
               department: str) -> dict[str, Any] | None:
    """Réutilise un GPKG existant seulement si toutes les couches pointent vers le même objet sain."""
    candidates = []
    for layer in layers:
        candidate = find_reusable_dataset(
            source_name=source_name, vintage=vintage, file_format="gpkg",
            resource_name=layer, country_code=country_code, scope_type="department", scope_code=department,
        )
        if not candidate:
            return None
        if candidate.get("version_compression") is not None and candidate.get("version_compression") != "none":
            return None
        path_value = candidate.get("storage_path") or candidate.get("version_bronze_path") or candidate.get("bronze_path")
        sha = candidate.get("sha256")
        size = candidate.get("object_file_size_bytes") or candidate.get("file_size_bytes")
        if not path_value or not sha:
            return None
        path = Path(path_value)
        # Le Content Store peut aussi contenir l'archive source (.7z).
        # Une dataset_version de format gpkg ne doit jamais réutiliser cette archive,
        # même si d'anciennes métadonnées associent son SHA au format gpkg.
        if path.suffix.lower() != ".gpkg":
            logger.warning(
                "Candidat de réutilisation ignoré pour %s/%s : le chemin référencé "
                "n'est pas un GeoPackage (.gpkg) : %s",
                department, layer, path,
            )
            return None
        if not path.is_file() or calculate_sha256(path) != sha:
            logger.warning(
                "Candidat de réutilisation ignoré pour %s/%s : fichier absent "
                "ou SHA-256 incohérent : %s",
                department, layer, path,
            )
            return None
        if size is not None and path.stat().st_size != int(size):
            logger.warning(
                "Candidat de réutilisation ignoré pour %s/%s : taille incohérente : %s",
                department, layer, path,
            )
            return None
        candidates.append({"sha256": sha, "path": path, "size": path.stat().st_size})
    first = candidates[0]
    if any(x["sha256"] != first["sha256"] or x["path"] != first["path"] for x in candidates[1:]):
        return None
    return first


def acquire(config_path: Path | None = None, departments_override: list[str] | None = None,
            layers_override: list[str] | None = None, scope_override: str | None = None,
            dry_run: bool = False) -> dict[str, Any]:
    if config_path is None:
        bundle = load_config_bundle("bdtopo")
    else:
        # Le bundle V2 valide obligatoirement les trois contrats et leurs références croisées.
        config_path = Path(config_path).resolve()
        from scripts.common.config_bundle import ConfigBundle
        bundle = ConfigBundle.load(
            dataset_path=config_path.parent / "dataset.yaml",
            acquisition_path=config_path,
            ingestion_path=config_path.parent / "ingestion.yaml",
        )

    dataset, contract = bundle.dataset, bundle.acquisition
    raw_dataset = dataset.to_dict()
    source_model = raw_dataset.get("dataset", {}).get("source_model", raw_dataset.get("source_model", {}))
    provider = dataset.provider
    source_cfg = contract.source
    execution = contract.execution
    storage = contract.storage
    distribution = contract.distribution
    scope_cfg = contract.scope

    scope_type, departments = resolve_scope(scope_cfg, departments_override)
    if scope_override:
        if scope_override not in {"department", "national"}:
            raise ValueError("--scope accepte department ou national.")
        scope_type = scope_override
    country_code = str(scope_cfg.get("country_code", "FR")).upper()
    layers = resolve_layers(contract.selected_layers, layers_override,
                            bool(contract.selection.get("allow_layer_override", False)))
    if contract.package_format.lower() != "7z":
        raise ValueError(f"Format d'archive non supporté : {contract.package_format!r}.")
    artifact_format = str(distribution.get("artifact_format", "gpkg")).lower()
    if artifact_format not in {"gpkg", "geopackage"}:
        raise ValueError(f"Format d'artefact non supporté : {artifact_format!r}.")
    if source_model.get("container") != "files":
        raise ValueError("Le DatasetContract BD TOPO doit déclarer source_model.container='files'.")

    timeout = int(execution.get("timeout_seconds", 300))
    retries = int(execution.get("retries", 3))
    chunk_size = int(execution.get("chunk_size_bytes", 1024 * 1024))
    if timeout <= 0 or retries < 0 or chunk_size <= 0:
        raise ValueError("Paramètres timeout/retries/chunk_size invalides.")

    vintage = contract.vintage
    source_name = str(provider.get("source_name") or source_cfg.get("name") or source_cfg.get("adapter") or "ign_bdtopo")
    product_version = str(source_cfg.get("product_version") or raw_dataset.get("dataset", {}).get("product", {}).get("edition") or "3.5")
    bronze_root = PROJECT_ROOT / str(storage["bronze_root"])
    object_root = bronze_root / str(storage.get("object_store", "objects/sha256"))
    acquisition_id = uuid.uuid4()
    manifest_template = str(storage.get("manifest_path", "acquisitions/{acquisition_id}/manifest.json"))
    manifest_rel = Path(manifest_template.format(acquisition_id=acquisition_id))
    manifest_path = bronze_root / manifest_rel
    work_root = bronze_root / ".work" / str(acquisition_id)

    manifest: dict[str, Any] = {
        "contract": contract.contract, "dataset_id": bundle.dataset_id,
        "acquisition_id": str(acquisition_id), "source": source_name,
        "product": source_cfg.get("product", "BD TOPO"), "product_version": product_version,
        "configured_vintage": vintage, "resolved_vintage": vintage,
        "scope": {"type": scope_type, "codes": departments, "country_code": country_code},
        "configured_layer_count": len(contract.selected_layers), "selected_layer_count": len(layers),
        "selected_layers": layers, "departments": {}, "status": "DRY_RUN" if dry_run else "RUNNING",
        "started_at": utc_now(), "completed_at": None,
    }
    if dry_run:
        manifest["dry_run"] = True
        manifest["message"] = "Aucun téléchargement, aucune écriture de métadonnées et aucun objet Bronze publiés."
        manifest["completed_at"] = utc_now()
        return manifest

    write_json(manifest_path, manifest)
    create_acquisition(acquisition_id=acquisition_id, source_name=source_name, vintage=vintage,
                       scope_type=scope_type, scope_codes=departments, manifest_path=str(manifest_path))

    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT, "Accept": "application/atom+xml"})
    successes = 0
    failures = 0
    try:
        for department in departments:
            result: dict[str, Any] = {
                "department_code": department, "status": "RUNNING", "source_url": None,
                "archive": {}, "geopackage": {}, "layers": {}, "started_at": utc_now(),
            }
            manifest["departments"][department] = result
            write_json(manifest_path, manifest)
            source_url = str(source_cfg.get("endpoint") or provider.get("base_url") or BASE_URL)
            attempts = 0
            try:
                reusable = _try_reuse(layers, source_name, vintage, country_code, department)
                if reusable:
                    gpkg_path = reusable["path"]
                    gpkg_sha = reusable["sha256"]
                    gpkg_size = reusable["size"]
                    gpkg_validation = validate_geopackage(gpkg_path, layers, "EPSG:2154")
                    layer_records = _record_layer_metadata(
                        acquisition_id, layers, source_name, country_code, department, vintage,
                        source_url, gpkg_sha, gpkg_size, gpkg_path, attempts,
                    )
                    result["reuse"] = True
                    result["geopackage"] = {"filename": gpkg_path.name, "stored_path": str(gpkg_path),
                                            "sha256": gpkg_sha, "file_size_bytes": gpkg_size,
                                            "validation": gpkg_validation}
                    result["layers"] = layer_records
                else:
                    resource_title, expected_resource, archive_filename, archive_url = resolve_ign_archive(
                        session, department, vintage, product_version
                    )
                    source_url = archive_url
                    result["source_resource"] = resource_title
                    result["source_url"] = archive_url
                    result["archive"]["filename"] = archive_filename
                    result["archive"]["format"] = "7z"
                    result["archive"]["source_url"] = archive_url
                    preflight = check_archive_url(archive_url, timeout=min(timeout, 60))
                    if not preflight.available:
                        raise RuntimeError(f"Archive IGN indisponible : HTTP={preflight.status_code}, {preflight.error}")
                    result["preflight"] = {"status_code": preflight.status_code,
                                           "content_length": preflight.content_length,
                                           "final_url": preflight.final_url, "checked_at": utc_now()}
                    work_dir = work_root / department
                    archive_work = work_dir / archive_filename
                    extraction_dir = work_dir / "extract"
                    downloaded = download_archive(archive_url, archive_work, timeout, retries, chunk_size)
                    attempts = int(downloaded["attempts"])
                    # Le nom interne du GPKG IGN diffère du nom de la ressource
                    # et du nom de l'archive : BDT_<version>_GPKG_LAMB93_<zone>-ED<date>.gpkg
                    edition_date = vintage if re.fullmatch(r"\d{4}-\d{2}-\d{2}", vintage) else f"{vintage}-15"
                    expected_gpkg = (
                        f"BDT_{product_version.replace('.', '-')}_GPKG_LAMB93_"
                        f"{department_zone(department)}-ED{edition_date}.gpkg"
                    )
                    archive_validation = inspect_archive(archive_work, expected_gpkg)
                    archive_sha, archive_size = downloaded["sha256"], downloaded["file_size_bytes"]
                    archive_object, archive_reused = publish_content(
                        archive_work, object_root, archive_sha, suffix=".7z")
                    archive_object = Path(archive_object)
                    register_content_object(sha256=archive_sha, storage_path=str(archive_object),
                                            file_size_bytes=archive_size, compression="7z")
                    gpkg_path_work = extract_geopackage(archive_object, extraction_dir,
                                                        archive_validation["gpkg_member"], expected_gpkg)
                    gpkg_validation = validate_geopackage(gpkg_path_work, layers, "EPSG:2154")
                    gpkg_sha = calculate_sha256(gpkg_path_work)
                    gpkg_size = gpkg_path_work.stat().st_size
                    gpkg_object, gpkg_reused = publish_content(
                        gpkg_path_work, object_root, gpkg_sha, suffix=".gpkg")
                    gpkg_object = Path(gpkg_object)
                    register_content_object(sha256=gpkg_sha, storage_path=str(gpkg_object),
                                            file_size_bytes=gpkg_size, compression=None)
                    layer_records = _record_layer_metadata(
                        acquisition_id, layers, source_name, country_code, department, vintage,
                        archive_url, gpkg_sha, gpkg_size, gpkg_object, attempts,
                    )
                    result["reuse"] = False
                    result["archive"].update({
                        "sha256": archive_sha, "file_size_bytes": archive_size,
                        "stored_path": str(archive_object), "content_reused": archive_reused,
                        "download_attempts": attempts, "validation": archive_validation,
                    })
                    result["geopackage"] = {
                        "filename": expected_gpkg, "sha256": gpkg_sha,
                        "file_size_bytes": gpkg_size, "stored_path": str(gpkg_object),
                        "content_reused": gpkg_reused, "validation": gpkg_validation,
                    }
                    result["layers"] = layer_records
                    shutil.rmtree(work_dir, ignore_errors=True)

                result["status"] = "SUCCESS"
                result["completed_at"] = utc_now()
                successes += 1
            except Exception as exc:
                failures += 1
                logger.exception("Échec du département %s", department)
                result["status"] = "FAILED"
                result["error_message"] = str(exc)
                result["completed_at"] = utc_now()
                _register_failed_layers(acquisition_id, layers, country_code, department,
                                        source_url or str(source_cfg.get("endpoint") or BASE_URL), str(exc), attempts)
                shutil.rmtree(work_root / department, ignore_errors=True)
            write_json(manifest_path, manifest)

        overall = "SUCCESS" if failures == 0 else "PARTIAL" if successes else "FAILED"
        manifest["status"] = overall
        manifest["summary"] = {"departments_total": len(departments), "success": successes,
                               "failed": failures, "layers_per_department": len(layers)}
        manifest["completed_at"] = utc_now()
        write_json(manifest_path, manifest)
        complete_acquisition(acquisition_id=acquisition_id, acquisition_status=overall,
                             manifest_path=str(manifest_path),
                             error_message=None if overall == "SUCCESS" else f"{failures} département(s) en échec.")
        return manifest
    except Exception as exc:
        manifest["status"] = "FAILED"
        manifest["error_message"] = str(exc)
        manifest["completed_at"] = utc_now()
        write_json(manifest_path, manifest)
        try:
            complete_acquisition(acquisition_id=acquisition_id, acquisition_status="FAILED",
                                 manifest_path=str(manifest_path), error_message=str(exc)[:4000])
        except Exception:
            logger.exception("Impossible de clôturer l'acquisition en FAILED.")
        raise
    finally:
        session.close()
        shutil.rmtree(work_root, ignore_errors=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Acquisition Bronze BD TOPO IGN — contrats V2")
    parser.add_argument("--config", type=Path, default=None, help="Chemin de acquisition.yaml V2.")
    parser.add_argument("--scope", choices=("department", "national"), default=None)
    parser.add_argument("--departments", nargs="+", metavar="CODE", default=None)
    parser.add_argument("--layers", nargs="+", metavar="COUCHE", default=None)
    parser.add_argument("--dry-run", action="store_true", help="Valide la configuration et le périmètre sans téléchargement ni écriture.")
    parser.add_argument("--log-level", default="INFO")
    args = parser.parse_args()
    logging.basicConfig(level=getattr(logging, args.log_level.upper(), logging.INFO),
                        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    try:
        result = acquire(config_path=args.config, departments_override=args.departments,
                         layers_override=args.layers, scope_override=args.scope, dry_run=args.dry_run)
        print(json.dumps({
            "acquisition_id": result.get("acquisition_id"),
            "status": result["status"],
            "scope_type": result.get("scope", {}).get("type"),
            "department_codes": result.get("scope", {}).get("codes", []),
            "departments_configured": len(result.get("scope", {}).get("codes", [])),
            "departments_processed": len(result.get("departments", {})),
            "selected_layers": result.get("selected_layer_count"),
        }, ensure_ascii=False, indent=2))
        return 0 if result["status"] in {"SUCCESS", "DRY_RUN"} else 2
    except Exception as exc:
        logger.exception("Acquisition BD TOPO interrompue : %s", exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
