#!/usr/bin/env python
"""
Acquisition exploratoire brute de la BD TOPO IGN (GeoPackage départemental).

Ce script :
- résout la ressource et l'archive dans le catalogue de téléchargement IGN ;
- télécharge l'archive .7z sans modifier son contenu ;
- conserve l'archive originale ;
- extrait le(s) GeoPackage dans le répertoire cible ;
- calcule les SHA-256 et écrit un manifeste JSON.

Aucun chargement PostgreSQL, aucune transformation, aucun framework d'ingestion.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote, unquote, urljoin, urlparse

import requests

BASE_URL = "https://data.geopf.fr/telechargement"
CHUNK_SIZE = 1024 * 1024
TIMEOUT = (30, 180)
USER_AGENT = "ban-geolocalisation-bdtopo-exploration/0.2"
ATOM_NS = {"atom": "http://www.w3.org/2005/Atom"}


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def get_feed(session: requests.Session, url: str, params: dict | None = None) -> ET.Element:
    response = session.get(url, params=params, timeout=TIMEOUT)
    response.raise_for_status()
    try:
        return ET.fromstring(response.content)
    except ET.ParseError as exc:
        excerpt = response.text[:500]
        raise RuntimeError(
            f"La réponse IGN n'est pas un flux Atom/XML. URL={response.url}; "
            f"début de réponse={excerpt!r}"
        ) from exc


def atom_entries(root: ET.Element) -> list[ET.Element]:
    return root.findall(".//atom:entry", ATOM_NS)


def entry_text(entry: ET.Element, path: str) -> str:
    node = entry.find(path, ATOM_NS)
    return (node.text or "").strip() if node is not None else ""


def entry_links(entry: ET.Element) -> list[dict]:
    result = []
    for node in entry.findall("atom:link", ATOM_NS):
        result.append({
            "rel": node.attrib.get("rel", ""),
            "href": node.attrib.get("href", ""),
            "type": node.attrib.get("type", ""),
        })
    return result


def resolve_archive(
    session: requests.Session, department: str, edition: str
) -> tuple[str, str, str]:
    """Résout l'archive depuis GetResource(BDTOPO), puis GetSubResource."""
    zone = f"D{department.zfill(3)}"
    edition_date = edition if re.fullmatch(r"\d{4}-\d{2}-\d{2}", edition) else f"{edition}-15"
    expected_name = f"BDTOPO_3-5_TOUSTHEMES_GPKG_LAMB93_{zone}_{edition_date}"

    # GetResource : les dossiers/éditions du produit BDTOPO.
    resource_root = get_feed(
        session,
        f"{BASE_URL}/resource/BDTOPO",
        params={"lang": "fre", "zone": zone, "format": "GPKG", "page": 1, "limit": 50},
    )

    matches = []
    for entry in atom_entries(resource_root):
        title = entry_text(entry, "atom:title")
        identifier = entry_text(entry, "atom:id")
        links = entry_links(entry)
        searchable = f"{title} {identifier} " + " ".join(x["href"] for x in links)
        if expected_name.casefold() in searchable.casefold():
            matches.append((title or expected_name, identifier, links))

    if not matches:
        # Diagnostic utile : ne pas masquer les noms réellement renvoyés par IGN.
        available = [
            {"title": entry_text(e, "atom:title"), "id": entry_text(e, "atom:id")}
            for e in atom_entries(resource_root)
        ]
        raise RuntimeError(
            f"Sous-ressource {expected_name} absente de GetResource(BDTOPO). "
            f"Entrées reçues : {json.dumps(available, ensure_ascii=False)}"
        )
    if len(matches) > 1:
        raise RuntimeError(f"Plusieurs sous-ressources correspondent à {expected_name}.")

    resource_title, identifier, links = matches[0]
    # L'API documente GetSubResource sous /resource/{resourceName}/{subResourceName}.
    # On privilégie le nom canonique de l'édition plutôt qu'un lien Atom ambigu.
    subresource_name = expected_name
    subresource_url = f"{BASE_URL}/resource/BDTOPO/{quote(subresource_name, safe='')}"
    subfeed = get_feed(session, subresource_url, params={"page": 1, "limit": 50})

    file_candidates = []
    for entry in atom_entries(subfeed):
        title = entry_text(entry, "atom:title")
        identifier = entry_text(entry, "atom:id")
        for value in [title, identifier] + [x["href"] for x in entry_links(entry)]:
            if value and ".7z" in value.lower():
                parsed_name = Path(unquote(urlparse(value).path)).name
                filename = parsed_name if parsed_name.lower().endswith(".7z") else title
                if filename and filename.lower().endswith(".7z"):
                    file_candidates.append(filename)
                break

    # Le fichier GPKG départemental porte normalement le nom du dossier d'édition.
    if not file_candidates:
        expected_filename = expected_name + ".7z"
        # Certains flux Atom ne donnent pas l'extension dans title/id.
        file_candidates = [expected_filename]

    file_candidates = sorted(set(file_candidates))
    if len(file_candidates) != 1:
        raise RuntimeError(
            "Plusieurs archives .7z trouvées dans le sous-catalogue : "
            + ", ".join(file_candidates)
        )

    filename = file_candidates[0]
    download_url = (
        f"{BASE_URL}/download/BDTOPO/{quote(subresource_name, safe='')}/"
        f"{quote(filename, safe='')}"
    )
    return resource_title, download_url, filename


def download_file(session: requests.Session, url: str, destination: Path, retries: int) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_name(destination.name + ".part")

    for attempt in range(1, retries + 1):
        try:
            offset = partial.stat().st_size if partial.exists() else 0
            headers = {"Range": f"bytes={offset}-"} if offset else {}
            with session.get(url, stream=True, headers=headers, timeout=TIMEOUT) as response:
                if offset and response.status_code == 200:
                    offset = 0
                    partial.unlink(missing_ok=True)
                elif offset and response.status_code == 206:
                    content_range = response.headers.get("Content-Range", "")
                    if not content_range.startswith(f"bytes {offset}-"):
                        raise RuntimeError(f"Content-Range incohérent : {content_range}")
                response.raise_for_status()

                mode = "ab" if offset and response.status_code == 206 else "wb"
                total_header = response.headers.get("Content-Length")
                total = int(total_header) + offset if total_header and total_header.isdigit() else None
                received = offset
                with partial.open(mode) as stream:
                    for chunk in response.iter_content(CHUNK_SIZE):
                        if chunk:
                            stream.write(chunk)
                            received += len(chunk)
                if total is not None and received != total:
                    raise IOError(f"Téléchargement incomplet : {received}/{total} octets")
            partial.replace(destination)
            return
        except Exception as exc:
            print(f"Tentative {attempt}/{retries} échouée : {exc}", file=sys.stderr)
            if attempt == retries:
                raise
            time.sleep(min(2 ** attempt, 10))


def extract_geopackage(archive: Path, output_dir: Path) -> list[Path]:
    try:
        import py7zr
    except ImportError as exc:
        raise RuntimeError(
            "Dépendance manquante. Installer avec : python -m pip install py7zr"
        ) from exc

    with py7zr.SevenZipFile(archive, mode="r") as z:
        members = [name for name in z.getnames() if name.lower().endswith(".gpkg")]
        if not members:
            raise RuntimeError(f"Aucun fichier .gpkg dans l'archive {archive.name}")
        z.extract(path=output_dir, targets=members)

    extracted = [output_dir / member for member in members]
    for path in extracted:
        if not path.is_file():
            raise RuntimeError(f"Fichier attendu après extraction introuvable : {path}")
        with path.open("rb") as stream:
            if stream.read(16) != b"SQLite format 3\x00":
                raise RuntimeError(f"Signature SQLite/GeoPackage invalide : {path}")
    return extracted


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Télécharge et extrait la livraison brute BD TOPO IGN pour exploration."
    )
    parser.add_argument("--department", default="34", help="Département, ex. 34.")
    parser.add_argument("--edition", default="2026-09-15",
                        help="Date d'édition YYYY-MM-DD ou millésime YYYY-MM.")
    parser.add_argument("--output-dir", default="data/raw/bdtopo/files",
                        help="Répertoire de conservation de l'archive et des GPKG.")
    parser.add_argument("--retries", type=int, default=3)
    parser.add_argument("--force", action="store_true",
                        help="Retélécharge l'archive et réextrait les GPKG.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    output_dir = Path(args.output_dir)
    edition_date = args.edition if len(args.edition) == 10 else f"{args.edition}-15"
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT, "Accept": "application/atom+xml"})

    try:
        print("=== Résolution catalogue IGN ===")
        resource_title, archive_url, archive_name = resolve_archive(
            session, args.department, args.edition
        )
        print(f"Ressource : {resource_title}")
        print(f"Archive : {archive_name}")
        print(f"URL de téléchargement : {archive_url}")

        archive_path = output_dir / archive_name
        if archive_path.exists() and not args.force:
            print(f"Archive déjà présente, téléchargement ignoré : {archive_path}")
        else:
            print("\n=== Téléchargement de l'archive originale ===")
            download_file(session, archive_url, archive_path, args.retries)

        print("\n=== Extraction des GeoPackage ===")
        gpkg_paths = extract_geopackage(archive_path, output_dir)

        manifest = {
            "product": "BD TOPO",
            "source": "IGN / Géoplateforme",
            "department_code": args.department,
            "zone": f"D{args.department.zfill(3)}",
            "edition": edition_date,
            "resource_title": resource_title,
            "format": "GPKG",
            "archive": {
                "path": archive_path.as_posix(),
                "filename": archive_path.name,
                "size_bytes": archive_path.stat().st_size,
                "sha256": sha256_file(archive_path),
                "download_url": archive_url,
            },
            "geopackages": [
                {
                    "path": path.as_posix(),
                    "filename": path.name,
                    "size_bytes": path.stat().st_size,
                    "sha256": sha256_file(path),
                }
                for path in gpkg_paths
            ],
            "acquired_at_utc": now_utc(),
            "purpose": "Exploration notebook uniquement ; aucun chargement PostgreSQL.",
        }
        manifest_path = output_dir / f"bdtopo_{args.department}_{args.edition}.manifest.json"
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
        )

        print("\n=== Acquisition exploratoire terminée ===")
        print(f"Archive : {archive_path.resolve()}")
        for path in gpkg_paths:
            print(f"GeoPackage : {path.resolve()}")
        print(f"Manifeste : {manifest_path.resolve()}")
        return 0
    except Exception as exc:
        print(f"\nERREUR : {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
