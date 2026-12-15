from __future__ import annotations

from typing import Any, Protocol, Sequence


class SilverWriter(Protocol):
    """Contrat d'écriture Silver indépendant du moteur de base de données."""

    def build_insert_query(self, layer_config: dict[str, Any]) -> tuple[Any, list[str]]:
        """Construit la requête d'insertion et retourne les colonnes ordonnées."""
        ...

    def write_batch(
        self,
        cursor: Any,
        query: Any,
        rows: Sequence[tuple[Any, ...]],
    ) -> int:
        """Écrit un lot et retourne le nombre de lignes prises en charge."""
        ...
