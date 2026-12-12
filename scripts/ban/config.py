from __future__ import annotations

from copy import deepcopy
from typing import Any
import re

from scripts.common.config_loader import load_yaml
from scripts.common.paths import BAN_ACQUISITION_CONFIG, BAN_INGESTION_CONFIG


SUPPORTED_SOURCE_TYPES = {"text", "numeric", "integer"}
_DEPARTMENT_CODE_RE = re.compile(r"^[0-9A-Z]{2,3}$")


def load_ban_acquisition_configuration() -> dict[str, Any]:
    """Charge et valide la configuration d'acquisition BAN."""
    config = load_yaml(BAN_ACQUISITION_CONFIG)
    if not isinstance(config, dict):
        raise ValueError("La configuration BAN acquisition doit être un mapping YAML.")

    source = config.get("source")
    acquisition = config.get("acquisition")
    storage = config.get("storage")
    if not isinstance(source, dict) or not isinstance(acquisition, dict):
        raise ValueError("Les sections source et acquisition sont obligatoires.")
    if not isinstance(storage, dict):
        raise ValueError("La section storage est obligatoire dans acquisition.yaml.")

    for key in ("name", "resource_name", "country_code", "format", "compression", "vintage"):
        value = source.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"source.{key} doit être une chaîne non vide.")

    scope = source.get("scope")
    if not isinstance(scope, dict):
        raise ValueError("source.scope doit être un mapping YAML.")
    if scope.get("default_mode", "departments") not in {"departments", "national"}:
        raise ValueError("source.scope.default_mode doit être departments ou national.")
    if not isinstance(scope.get("codes", [scope.get("code")]), list):
        raise ValueError("source.scope.codes doit être une liste.")
    department_codes = scope.get("codes", [scope.get("code")])
    if not department_codes or not all(
        isinstance(code, (str, int)) and str(code).strip()
        for code in department_codes
    ):
        raise ValueError("source.scope.codes doit contenir au moins un code valide.")
    for code in department_codes:
        if not _DEPARTMENT_CODE_RE.fullmatch(str(code).strip().upper()):
            raise ValueError(f"Code département BAN invalide : {code!r}")

    urls = source.get("urls")
    if not isinstance(urls, dict):
        raise ValueError("source.urls doit définir department_template et national.")
    department_template = urls.get("department_template")
    national_url = urls.get("national")
    if not isinstance(department_template, str) or "{scope_code}" not in department_template:
        raise ValueError("source.urls.department_template doit contenir {scope_code}.")
    if not isinstance(national_url, str) or not national_url.startswith("https://"):
        raise ValueError("source.urls.national doit être une URL HTTPS.")

    columns = source.get("csv_schema", {}).get("columns")
    if not isinstance(columns, list) or not columns:
        raise ValueError("source.csv_schema.columns doit être une liste non vide.")
    names: list[str] = []
    for column in columns:
        if not isinstance(column, dict):
            raise ValueError("Chaque colonne CSV doit être un mapping YAML.")
        name = column.get("name")
        column_type = column.get("type")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Chaque colonne CSV doit avoir un nom non vide.")
        if column_type not in SUPPORTED_SOURCE_TYPES:
            raise ValueError(
                f"Type source non supporté pour {name!r}: {column_type!r}. "
                f"Types autorisés : {sorted(SUPPORTED_SOURCE_TYPES)}"
            )
        names.append(name)
    if len(names) != len(set(names)):
        raise ValueError("Le schéma CSV contient des noms de colonnes dupliqués.")

    output = acquisition.get("output")
    validation = acquisition.get("validation")
    manifest = acquisition.get("manifest")
    content_store = storage.get("content_store")
    if not isinstance(output, dict) or not output.get("directory"):
        raise ValueError("acquisition.output.directory est obligatoire.")
    if not output.get("filename") or not output.get("latest_directory"):
        raise ValueError("acquisition.output.filename et latest_directory sont obligatoires.")
    if not output.get("department_filename_template") or not output.get("national_filename"):
        raise ValueError("Les noms de fichiers latest par périmètre sont obligatoires.")
    if not isinstance(validation, dict):
        raise ValueError("acquisition.validation doit être un mapping YAML.")
    if not isinstance(manifest, dict) or not manifest.get("directory"):
        raise ValueError("acquisition.manifest.directory est obligatoire.")
    if not isinstance(content_store, dict) or not content_store.get("root"):
        raise ValueError("storage.content_store.root est obligatoire.")
    if content_store.get("identity") != "sha256":
        raise ValueError("storage.content_store.identity doit être 'sha256'.")
    if content_store.get("suffix") != ".csv.gz":
        raise ValueError("Le suffixe du Content Store BAN doit être '.csv.gz'.")
    if source["format"].lower() != "csv" or source["compression"].lower() != "gzip":
        raise ValueError("Cette acquisition BAN attend un CSV compressé en GZIP.")

    return config


def load_ban_ingestion_configuration() -> dict[str, Any]:
    """Charge et valide la configuration PostgreSQL, Silver et Gold BAN."""
    config = load_yaml(BAN_INGESTION_CONFIG)
    if not isinstance(config, dict):
        raise ValueError("La configuration BAN ingestion doit être un mapping YAML.")
    storage = config.get("storage")
    if not isinstance(storage, dict):
        raise ValueError("La section storage est obligatoire dans ingestion.yaml.")
    if not storage.get("database"):
        raise ValueError("storage.database est obligatoire.")
    for section in ("metadata", "silver", "gold"):
        if not isinstance(storage.get(section), dict):
            raise ValueError(f"storage.{section} doit être un mapping YAML.")
    if not isinstance(config.get("loading"), dict):
        raise ValueError("La section loading est obligatoire dans ingestion.yaml.")
    return config


def load_ban_configuration() -> dict[str, Any]:
    """Charge les deux YAML et expose une vue fusionnée pour les scripts BAN historiques."""
    acquisition_config = load_ban_acquisition_configuration()
    ingestion_config = load_ban_ingestion_configuration()

    merged = deepcopy(ingestion_config)
    merged["source"] = deepcopy(acquisition_config["source"])
    merged["acquisition"] = deepcopy(acquisition_config["acquisition"])

    merged_storage = merged.setdefault("storage", {})
    acquisition_storage = acquisition_config["storage"]
    merged_storage["bronze_root"] = acquisition_storage.get("bronze_root")
    merged_storage["content_store"] = deepcopy(acquisition_storage["content_store"])

    source_names = {
        column["name"] for column in merged["source"]["csv_schema"]["columns"]
    }
    silver_columns = merged_storage["silver"].get("columns", {})
    silver_sources = {
        column.get("source")
        for column in silver_columns.values()
        if isinstance(column, dict) and column.get("source")
    }
    missing_mappings = sorted(source_names - silver_sources)
    if missing_mappings:
        raise ValueError(
            "Colonnes CSV non mappées dans storage.silver.columns : "
            + ", ".join(missing_mappings)
        )
    return merged
