
import csv
import gzip
import hashlib
import logging
import sys

from pathlib import Path

import requests


# --------------------------------------------------
# Project paths and shared configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Permet les imports communs en exécution directe
# comme en exécution sous forme de module.
SCRIPTS_DIR = PROJECT_ROOT / "scripts"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from common.paths import PROJECT_ROOT, BAN_CONFIG_FILE
from common.config_loader import load_yaml


CHUNK_SIZE = 1024 * 1024

REQUIRED_COLUMNS = {
    "id",
    "numero",
    "nom_voie",
    "code_postal",
    "code_insee",
    "x",
    "y",
    "lon",
    "lat",
    "type_position",
    "certification_commune",
}


# --------------------------------------------------
# Logging
# --------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

logger = logging.getLogger("ban-acquisition")


# --------------------------------------------------
# SHA256
# --------------------------------------------------

def calculate_sha256(file_path):
    sha256 = hashlib.sha256()

    with file_path.open("rb") as file:
        while chunk := file.read(CHUNK_SIZE):
            sha256.update(chunk)

    return sha256.hexdigest()


# --------------------------------------------------
# Download
# --------------------------------------------------

def download_file(url, destination):
    temp_file = destination.with_suffix(
        destination.suffix + ".part"
    )

    downloaded_size = 0

    try:
        logger.info("Téléchargement : %s", url)

        with requests.get(
            url,
            stream=True,
            timeout=(15, 120),
            headers={"User-Agent": "BAN-Geolocalisation/1.0"},
        ) as response:

            response.raise_for_status()

            expected_size = response.headers.get(
                "Content-Length"
            )

            with temp_file.open("wb") as output:
                for chunk in response.iter_content(
                    chunk_size=CHUNK_SIZE
                ):
                    if chunk:
                        output.write(chunk)
                        downloaded_size += len(chunk)

        if downloaded_size == 0:
            raise ValueError("Fichier téléchargé vide")

        if (
            expected_size is not None
            and downloaded_size != int(expected_size)
        ):
            raise ValueError(
                f"Taille incohérente : "
                f"{downloaded_size} / {expected_size}"
            )

        logger.info(
            "Téléchargement terminé : %s octets",
            downloaded_size,
        )

        return temp_file

    except Exception:
        temp_file.unlink(missing_ok=True)
        raise


# --------------------------------------------------
# GZIP and CSV validation
# --------------------------------------------------

def validate_file(file_path, config):
    source_config = config["source"]
    validation_config = config["acquisition"]["validation"]

    if validation_config.get("check_compression", True):
        if source_config["compression"] == "gzip":
            logger.info("Vérification GZIP")

            with gzip.open(file_path, "rb") as file:
                while file.read(CHUNK_SIZE):
                    pass

    if validation_config.get("check_csv_structure", True):
        logger.info("Vérification de la structure CSV")

        encoding = source_config["encoding"]
        delimiter = source_config["delimiter"]

        with gzip.open(
            file_path,
            mode="rt",
            encoding=encoding,
            newline="",
        ) as file:

            reader = csv.reader(
                file,
                delimiter=delimiter,
                strict=True,
            )

            header = next(reader, None)

            if not header:
                raise ValueError("En-tête CSV absent")

            if len(header) != len(set(header)):
                raise ValueError(
                    "Colonnes CSV dupliquées"
                )

            missing_columns = REQUIRED_COLUMNS - set(header)

            if missing_columns:
                raise ValueError(
                    f"Colonnes obligatoires absentes : "
                    f"{sorted(missing_columns)}"
                )

            expected_fields = len(header)
            record_count = 0

            for row_number, row in enumerate(reader, start=2):
                if len(row) != expected_fields:
                    raise ValueError(
                        f"Nombre de champs incorrect "
                        f"à la ligne {row_number} : "
                        f"{len(row)} au lieu de {expected_fields}"
                    )

                record_count += 1

    logger.info(
        "Validation terminée : %s enregistrements, %s colonnes",
        record_count,
        expected_fields,
    )

    return record_count, expected_fields


# --------------------------------------------------
# Main
# --------------------------------------------------

def main():
    config = load_yaml(BAN_CONFIG_FILE)

    source_url = config["source"]["url"]

    output_config = config["acquisition"]["output"]

    output_directory = (
        PROJECT_ROOT / output_config["directory"]
    )

    output_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    destination = (
        output_directory / output_config["filename"]
    )

    logger.info("Fichier cible : %s", destination)

    temp_file = download_file(
        source_url,
        destination,
    )

    try:
        record_count, column_count = validate_file(
            temp_file,
            config,
        )

        checksum = calculate_sha256(temp_file)

        logger.info("SHA256 : %s", checksum)

        # Remplacement atomique du fichier précédent
        temp_file.replace(destination)

        logger.info("Fichier RAW mis à jour")
        logger.info("Nombre de lignes : %s", record_count)
        logger.info("Nombre de colonnes : %s", column_count)
        logger.info("SHA256 : %s", checksum)

    except Exception:
        temp_file.unlink(missing_ok=True)
        raise


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        logger.exception(
            "Échec de l'acquisition BAN : %s",
            error,
        )
        sys.exit(1)
