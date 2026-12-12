"""Façade de compatibilité Cadastre vers le Content Store commun.

Le suffixe historique '.json.gz' est conservé par défaut dans
scripts.common.content_store.publish_content().
"""

from scripts.common.content_store import (
    CHUNK_SIZE,
    DEFAULT_CONTENT_SUFFIX,
    calculate_sha256,
    publish_content,
    validate_sha256,
)

__all__ = [
    "CHUNK_SIZE",
    "DEFAULT_CONTENT_SUFFIX",
    "calculate_sha256",
    "publish_content",
    "validate_sha256",
]
