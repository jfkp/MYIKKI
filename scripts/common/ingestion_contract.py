"""Contrat modulaire d'ingestion V2.

Décrit l'organisation de l'ingestion vers Silver et Gold. Ne redéfinit pas
le dataset source, les paramètres d'acquisition ou les paramètres de connexion.
Aucun accès PostgreSQL, SQL ou transformation de données n'est effectué ici.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

import yaml


class IngestionContractError(ValueError):
    """Erreur de structure ou de cohérence du contrat d'ingestion."""


def _mapping(value: Any, path: str, *, required: bool = False) -> dict[str, Any]:
    if value is None and not required:
        return {}
    if not isinstance(value, Mapping):
        expected = "un mapping YAML" if required else "un mapping YAML ou une absence"
        raise IngestionContractError(
            f"Section '{path}' invalide : {expected} attendu, reçu {type(value).__name__}."
        )
    return deepcopy(dict(value))


def _required_string(mapping: Mapping[str, Any], key: str, path: str) -> str:
    value = mapping.get(key)
    if not isinstance(value, str) or not value.strip():
        raise IngestionContractError(
            f"Champ obligatoire '{path}.{key}' absent ou invalide : chaîne non vide attendue."
        )
    return value.strip()


def _named_mapping(value: Any, path: str, *, allow_empty: bool) -> dict[str, Any]:
    result = _mapping(value, path, required=True)
    if not allow_empty and not result:
        raise IngestionContractError(f"'{path}' ne peut pas être vide.")
    for name, definition in result.items():
        if not isinstance(name, str) or not name.strip():
            raise IngestionContractError(f"'{path}' contient un nom vide ou invalide.")
        if not isinstance(definition, Mapping):
            raise IngestionContractError(
                f"'{path}.{name}' doit être un mapping YAML, "
                f"reçu {type(definition).__name__}."
            )
    return result


@dataclass(frozen=True, slots=True)
class IngestionContract:
    """Vue structurée et sans perte d'un fichier ingestion.yaml V2."""

    raw: dict[str, Any]

    @property
    def contract(self) -> dict[str, Any]:
        return deepcopy(self.raw["contract"])

    @property
    def dataset_ref(self) -> str:
        return str(self.raw["dataset_ref"])

    @property
    def target(self) -> dict[str, Any]:
        return deepcopy(self.raw["target"])

    @property
    def silver(self) -> dict[str, Any]:
        return deepcopy(self.raw["silver"])

    @property
    def gold(self) -> dict[str, Any]:
        return deepcopy(self.raw["gold"])

    @property
    def transformations(self) -> dict[str, Any]:
        return deepcopy(self.raw["transformations"])

    @property
    def quality(self) -> dict[str, Any]:
        return deepcopy(self.raw["quality"])

    @property
    def loading(self) -> dict[str, Any]:
        return deepcopy(self.raw["loading"])

    @property
    def publication(self) -> dict[str, Any]:
        return deepcopy(self.raw["publication"])

    @property
    def metadata(self) -> dict[str, Any]:
        return deepcopy(self.raw["metadata"])

    @property
    def silver_tables(self) -> dict[str, Any]:
        return deepcopy(self.silver["tables"])

    @property
    def gold_objects(self) -> dict[str, Any]:
        return deepcopy(self.gold["objects"])

    def get_silver_table(self, name: str) -> dict[str, Any]:
        try:
            return deepcopy(self.silver_tables[name])
        except KeyError as exc:
            raise KeyError(f"Table Silver non déclarée : {name}") from exc

    def get_gold_object(self, name: str) -> dict[str, Any]:
        try:
            return deepcopy(self.gold_objects[name])
        except KeyError as exc:
            raise KeyError(f"Objet Gold non déclaré : {name}") from exc

    def to_dict(self) -> dict[str, Any]:
        return deepcopy(self.raw)

    @classmethod
    def from_mapping(cls, config: Mapping[str, Any]) -> "IngestionContract":
        raw = _mapping(config, "<racine>", required=True)
        _validate_contract(raw)
        return cls(raw=raw)


def _validate_contract(config: dict[str, Any]) -> None:
    contract = _mapping(config.get("contract"), "contract", required=True)
    if contract.get("name") != "ingestion":
        raise IngestionContractError("contract.name doit valoir 'ingestion'.")
    version = _required_string(contract, "version", "contract")
    if version != "2.0":
        raise IngestionContractError(
            f"Version de contrat ingestion non supportée : {version!r}. Version attendue : '2.0'."
        )

    _required_string(config, "dataset_ref", "<racine>")

    target = _mapping(config.get("target"), "target", required=True)
    silver_schema = _required_string(target, "silver_schema", "target")
    gold_schema = _required_string(target, "gold_schema", "target")
    if silver_schema == gold_schema:
        raise IngestionContractError(
            "'target.silver_schema' et 'target.gold_schema' doivent être distincts."
        )
    if "metadata_schema" in target:
        _required_string(target, "metadata_schema", "target")

    silver = _mapping(config.get("silver"), "silver", required=True)
    _named_mapping(silver.get("tables"), "silver.tables", allow_empty=False)

    gold = _mapping(config.get("gold"), "gold", required=True)
    _named_mapping(gold.get("objects"), "gold.objects", allow_empty=True)

    transformations = _mapping(
        config.get("transformations"), "transformations", required=True
    )
    _named_mapping(
        transformations.get("definitions", {}), "transformations.definitions",
        allow_empty=True,
    )

    quality = _mapping(config.get("quality"), "quality", required=True)
    checks = quality.get("checks")
    if not isinstance(checks, list):
        raise IngestionContractError("'quality.checks' doit être une liste.")
    for index, check in enumerate(checks):
        if not isinstance(check, Mapping):
            raise IngestionContractError(
                f"'quality.checks[{index}]' doit être un mapping YAML."
            )
        _required_string(check, "name", f"quality.checks[{index}]")
        _required_string(check, "type", f"quality.checks[{index}]")

    loading = _mapping(config.get("loading"), "loading", required=True)
    strategy = _required_string(loading, "strategy", "loading")
    supported = {"truncate_reload", "upsert", "append", "replace_partition"}
    if strategy not in supported:
        raise IngestionContractError(f"Stratégie de chargement non supportée : {strategy!r}.")
    if "transactional" in loading and not isinstance(loading["transactional"], bool):
        raise IngestionContractError("'loading.transactional' doit être booléen.")

    publication = _mapping(config.get("publication"), "publication", required=True)
    if "enabled" not in publication or not isinstance(publication["enabled"], bool):
        raise IngestionContractError("'publication.enabled' doit être booléen.")
    if publication["enabled"]:
        _required_string(publication, "snapshot_table", "publication")
        _required_string(publication, "status_column", "publication")

    metadata = _mapping(config.get("metadata"), "metadata", required=True)
    _required_string(metadata, "schema", "metadata")


def load_ingestion_contract(path: Path | str) -> IngestionContract:
    """Charge et valide un fichier YAML ingestion V2."""
    config_path = Path(path)
    if not config_path.is_file():
        raise FileNotFoundError(f"Configuration ingestion introuvable : {config_path}")
    with config_path.open("r", encoding="utf-8") as stream:
        config = yaml.safe_load(stream)
    if not isinstance(config, Mapping):
        raise IngestionContractError(
            f"Configuration YAML invalide : {config_path} (mapping racine attendu)."
        )
    return IngestionContract.from_mapping(config)
