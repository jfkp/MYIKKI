from __future__ import annotations

from pathlib import Path
from typing import Any, Iterator, Protocol


class FeatureReader(Protocol):
    """Contrat minimal d'un reader de données source.

    Un reader ne transforme pas les attributs, ne valide pas les règles métier
    et n'effectue aucune écriture en base. Il expose un flux de features.
    """

    def read(self, path: Path, compression: str = "none") -> Iterator[dict[str, Any]]:
        """Diffuse les enregistrements source sans charger le jeu en mémoire."""
        ...
