
from pathlib import Path
import logging

from scripts.cadastre.validate import (
    validate_dataset,
    ValidationError,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)

ACQUISITION_DIR = Path(
    "data/bronze/cadastre/acquisitions/"
    "22bc715a-9134-4b06-9830-ee7bab909b0e/"
    "2026-09-01/34"
)

for path in sorted(ACQUISITION_DIR.glob("*.json.gz")):
    print(f"\nValidation : {path.name}")

    try:
        result = validate_dataset(path)

        print("Statut             : SUCCESS")
        print(f"Taille compressée  : {result['file_size_bytes']:,}")
        print(f"Taille décompressée: {result['uncompressed_size_bytes']:,}")
        print(f"Nombre de features : {result['feature_count']:,}")
        print(f"Géométries nulles  : {result['null_geometry_count']:,}")
        print(f"SHA-256            : {result['sha256']}")

    except ValidationError as exc:
        print(f"Statut : FAILED")
        print(f"Erreur : {exc}")
