from __future__ import annotations

from dataclasses import dataclass
import requests


@dataclass(frozen=True)
class UrlCheck:
    available: bool
    status_code: int | None
    content_length: int | None
    final_url: str
    error: str | None = None


def check_archive_url(url: str, timeout: int = 60) -> UrlCheck:
    """Vérifie une URL d'archive sans télécharger le fichier complet."""
    if not url or not url.startswith(("https://", "http://")):
        raise ValueError("archive_url doit être une URL HTTP(S).")

    try:
        # HEAD est préférable ; certains serveurs le refusent.
        response = requests.head(url, allow_redirects=True, timeout=timeout)
        if response.status_code in (403, 405, 501):
            response.close()
            response = requests.get(
                url,
                headers={"Range": "bytes=0-0"},
                stream=True,
                allow_redirects=True,
                timeout=timeout,
            )

        status = response.status_code
        length_header = response.headers.get("Content-Length")
        length = int(length_header) if length_header and length_header.isdigit() else None
        final_url = response.url
        response.close()

        available = status in (200, 206)
        return UrlCheck(
            available=available,
            status_code=status,
            content_length=length,
            final_url=final_url,
            error=None if available else f"HTTP {status}",
        )
    except requests.RequestException as exc:
        return UrlCheck(False, None, None, url, str(exc))
