from __future__ import annotations

import gzip
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator



class GeoJSONReader:
    """Lecture streaming d'un FeatureCollection GeoJSON, compressé ou non."""

    @contextmanager
    def _open(self, path: Path, compression: str) -> Iterator[Any]:
        if compression == "gzip":
            with gzip.open(path, "rb") as source:
                yield source
        elif compression in {"none", ""}:
            with path.open("rb") as source:
                yield source
        else:
            raise ValueError(f"Compression non supportée : {compression!r}.")

    def read(self, path: Path, compression: str = "none") -> Iterator[dict[str, Any]]:
        """Retourne les features une par une via ijson.items."""
        import ijson

        with self._open(path, compression) as source:
            yield from ijson.items(source, "features.item")
