"""Contrat commun V2 des modalités d'acquisition d'un dataset.

Dataset décrit le contenu source exploitable. Acquisition décrit le point
 d'accès, le périmètre demandé, le conditionnement distribué, l'exécution
 et la persistance Bronze. Aucun format de couche ni encodage métier n'est
 redéfini ici.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

import yaml

from scripts.common.dataset_contract import DatasetContract


class AcquisitionContractError(ValueError):
    """Erreur de structure ou de cohérence du contrat Acquisition."""


def _mapping(value: Any, path: str, *, required: bool = False) -> dict[str, Any]:
    if value is None and not required:
        return {}
    if not isinstance(value, Mapping):
        expected = "un mapping YAML" if required else "un mapping YAML ou une absence"
        raise AcquisitionContractError(
            f"Section '{path}' invalide : {expected} attendu, reçu {type(value).__name__}."
        )
    return deepcopy(dict(value))


def _required_string(mapping: Mapping[str, Any], key: str, path: str) -> str:
    value = mapping.get(key)
    if not isinstance(value, str) or not value.strip():
        raise AcquisitionContractError(
            f"Champ obligatoire '{path}.{key}' absent ou invalide : chaîne non vide attendue."
        )
    return value.strip()


def _optional_string(mapping: Mapping[str, Any], key: str, path: str) -> None:
    if key in mapping and mapping[key] is not None:
        value = mapping[key]
        if not isinstance(value, str) or not value.strip():
            raise AcquisitionContractError(
                f"'{path}.{key}' doit être une chaîne non vide lorsqu'il est renseigné."
            )


def _positive_integer(value: Any, path: str, *, allow_zero: bool = False) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise AcquisitionContractError(f"'{path}' doit être un entier.")
    if value < 0 if allow_zero else value <= 0:
        comparator = "positif ou nul" if allow_zero else "strictement positif"
        raise AcquisitionContractError(f"'{path}' doit être {comparator}.")


def _boolean(mapping: Mapping[str, Any], key: str, path: str) -> None:
    if key in mapping and not isinstance(mapping[key], bool):
        raise AcquisitionContractError(f"'{path}.{key}' doit être booléen.")



def _validate_scope(scope: Mapping[str, Any]) -> None:
    scope_type = _required_string(scope, "type", "selection.scope").lower()

    if scope_type not in {"department", "commune", "region", "national"}:
        raise AcquisitionContractError(
            "'selection.scope.type' doit valoir "
            "department, commune, region ou national."
        )

    # Le périmètre national peut être déclaré sans codes.
    # Dans la version actuelle, son exécution reste matérialisée
    # par une liste explicite de départements lorsqu'elle est fournie.
    if scope_type == "national":
        values = scope.get("codes")
        if values is not None and (
            not isinstance(values, list) or not values
        ):
            raise AcquisitionContractError(
                "'selection.scope.codes' doit être une liste non vide "
                "lorsqu'elle est renseignée pour le type 'national'."
            )
        return

    values = scope.get("codes")

    if not isinstance(values, list) or not values:
        raise AcquisitionContractError(
            f"'selection.scope.codes' doit être une liste non vide "
            f"pour le type '{scope_type}'."
        )

@dataclass(frozen=True, slots=True)
class AcquisitionContract:
    """Vue structurée et sans perte d'un fichier acquisition.yaml V2."""

    raw: dict[str, Any]

    @property
    def contract(self) -> dict[str, Any]:
        return deepcopy(self.raw.get("contract", {}))

    @property
    def dataset_ref(self) -> str:
        return str(self.raw["dataset_ref"])

    @property
    def source(self) -> dict[str, Any]:
        return deepcopy(self.raw.get("source", {}))

    @property
    def selection(self) -> dict[str, Any]:
        return deepcopy(self.raw.get("selection", {}))

    @property
    def distribution(self) -> dict[str, Any]:
        return deepcopy(self.raw.get("distribution", {}))

    @property
    def execution(self) -> dict[str, Any]:
        return deepcopy(self.raw.get("execution", {}))

    @property
    def storage(self) -> dict[str, Any]:
        return deepcopy(self.raw.get("storage", {}))

    @property
    def selected_layers(self) -> tuple[str, ...]:
        return tuple(self.selection.get("layers", []))

    @property
    def scope(self) -> dict[str, Any]:
        return deepcopy(self.selection.get("scope", {}))

    @property
    def vintage(self) -> str:
        return str(self.selection["vintage"])

    @property
    def package_format(self) -> str:
        return str(self.distribution["package_format"])

    def resolve_layers(self, override: list[str] | None = None) -> tuple[str, ...]:
        """Applique une surcharge autorisée, sans sortir de la sélection déclarée."""
        configured = list(self.selected_layers)
        if override is None:
            return tuple(configured)
        if not self.selection.get("allow_layer_override", False):
            raise AcquisitionContractError(
                "La surcharge des couches est désactivée par acquisition.yaml."
            )
        if not isinstance(override, list) or not override:
            raise AcquisitionContractError("La liste des couches demandées doit être non vide.")
        if any(not isinstance(layer, str) or not layer.strip() for layer in override):
            raise AcquisitionContractError("La surcharge contient un nom de couche vide ou invalide.")
        if len(set(override)) != len(override):
            raise AcquisitionContractError("La surcharge contient des couches dupliquées.")
        unknown = sorted(set(override) - set(configured))
        if unknown:
            raise AcquisitionContractError(
                f"Couches non autorisées par la sélection d'acquisition : {unknown}."
            )
        return tuple(override)

    def validate_against(self, dataset: DatasetContract) -> None:
        """Valide les références dataset_ref et les couches sélectionnées."""
        if self.dataset_ref != dataset.dataset_id:
            raise AcquisitionContractError(
                f"dataset_ref='{self.dataset_ref}' ne correspond pas au dataset chargé "
                f"('{dataset.dataset_id}')."
            )

        configured = set(self.selected_layers)
        available = set(dataset.get_layer_names())
        unknown = sorted(configured - available)
        if unknown:
            raise AcquisitionContractError(
                f"Couches d'acquisition absentes du DatasetContract : {unknown}."
            )
        if self.selection.get("require_all_configured_layers", False):
            omitted = sorted(available - configured)
            if omitted:
                raise AcquisitionContractError(
                    "Toutes les couches du DatasetContract doivent être sélectionnées ; "
                    f"couches omises : {omitted}."
                )

    def to_dict(self) -> dict[str, Any]:
        return deepcopy(self.raw)

    @classmethod
    def from_mapping(cls, config: Mapping[str, Any]) -> "AcquisitionContract":
        raw = _mapping(config, "<racine>", required=True)
        _validate_contract(raw)
        return cls(raw=raw)


def _validate_contract(config: dict[str, Any]) -> None:
    contract = _mapping(config.get("contract"), "contract", required=True)
    if contract.get("name") != "acquisition":
        raise AcquisitionContractError("contract.name doit valoir 'acquisition'.")
    version = _required_string(contract, "version", "contract")
    if version != "2.0":
        raise AcquisitionContractError(
            f"Version de contrat Acquisition non supportée : {version!r}. Version attendue : '2.0'."
        )
    _required_string(config, "dataset_ref", "<racine>")

    source = _mapping(config.get("source"), "source", required=True)
    source_type = _required_string(source, "type", "source").lower()
    if source_type not in {"http", "http_catalog"}:
        raise AcquisitionContractError("'source.type' doit valoir 'http' ou 'http_catalog'.")
    _required_string(source, "endpoint", "source")
    if "headers" in source and not isinstance(source["headers"], Mapping):
        raise AcquisitionContractError("'source.headers' doit être un mapping.")
    if "query_params" in source and not isinstance(source["query_params"], Mapping):
        raise AcquisitionContractError("'source.query_params' doit être un mapping.")

    selection = _mapping(config.get("selection"), "selection", required=True)
    _required_string(selection, "vintage", "selection")
    scope = _mapping(selection.get("scope"), "selection.scope", required=True)
    _validate_scope(scope)
    layers = selection.get("layers")
    if not isinstance(layers, list) or not layers:
        raise AcquisitionContractError("'selection.layers' doit être une liste non vide.")
    if any(not isinstance(layer, str) or not layer.strip() for layer in layers):
        raise AcquisitionContractError("'selection.layers' contient un nom vide ou invalide.")
    if len(set(layers)) != len(layers):
        raise AcquisitionContractError("'selection.layers' contient des doublons.")
    _boolean(selection, "allow_layer_override", "selection")
    _boolean(selection, "require_all_configured_layers", "selection")

    distribution = _mapping(config.get("distribution"), "distribution", required=True)
    package_format = _required_string(distribution, "package_format", "distribution").lower()
    if package_format not in {"none", "gzip", "zip", "7z", "tar", "tar.gz"}:
        raise AcquisitionContractError(
            "'distribution.package_format' doit valoir none, gzip, zip, 7z, tar ou tar.gz."
        )
    _boolean(distribution, "preserve_archive", "distribution")
    _boolean(distribution, "extract", "distribution")
    if distribution.get("extract", False) and package_format == "none":
        raise AcquisitionContractError(
            "'distribution.extract' ne peut pas être vrai lorsque package_format vaut 'none'."
        )

    execution = _mapping(config.get("execution"), "execution", required=True)
    for field in ("timeout_seconds", "chunk_size_bytes"):
        _positive_integer(execution.get(field), f"execution.{field}")
    _positive_integer(execution.get("retries"), "execution.retries", allow_zero=True)
    for flag in (
        "resolve_vintage_before_download",
        "validate_http_status",
        "validate_package",
        "write_manifest",
        "compute_sha256",
    ):
        _boolean(execution, flag, "execution")

    storage = _mapping(config.get("storage"), "storage", required=True)
    _required_string(storage, "bronze_root", "storage")
    _required_string(storage, "object_store", "storage")
    _required_string(storage, "manifest_path", "storage")
    _boolean(storage, "preserve_source_files", "storage")


def load_acquisition_contract(path: Path | str) -> AcquisitionContract:
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Configuration acquisition introuvable : {path}")
    with path.open("r", encoding="utf-8") as stream:
        config = yaml.safe_load(stream)
    if not isinstance(config, Mapping):
        raise AcquisitionContractError(
            f"Configuration YAML invalide : {path} (mapping racine attendu)."
        )
    return AcquisitionContract.from_mapping(config)
