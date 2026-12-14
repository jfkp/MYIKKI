"""Contrat commun V2 de description d'un dataset source.

Le contrat décrit le modèle logique et physique intrinsèque du dataset.
Il ne décrit ni les modalités de téléchargement (Acquisition), ni les
transformations ou cibles de stockage (Ingestion).
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

import yaml


class DatasetContractError(ValueError):
    """Erreur de structure ou de cohérence du contrat Dataset."""


def _mapping(value: Any, path: str, *, required: bool = False) -> dict[str, Any]:
    if value is None and not required:
        return {}
    if not isinstance(value, Mapping):
        expected = "un mapping YAML" if required else "un mapping YAML ou une absence"
        raise DatasetContractError(
            f"Section '{path}' invalide : {expected} attendu, reçu {type(value).__name__}."
        )
    return deepcopy(dict(value))


def _required_string(mapping: Mapping[str, Any], key: str, path: str) -> str:
    value = mapping.get(key)
    if not isinstance(value, str) or not value.strip():
        raise DatasetContractError(
            f"Champ obligatoire '{path}.{key}' absent ou invalide : chaîne non vide attendue."
        )
    return value.strip()


def _optional_string(mapping: Mapping[str, Any], key: str, path: str) -> None:
    if key in mapping and mapping[key] is not None:
        value = mapping[key]
        if not isinstance(value, str) or not value.strip():
            raise DatasetContractError(
                f"'{path}.{key}' doit être une chaîne non vide lorsqu'il est renseigné."
            )


def _validate_file_definitions(source_model: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    files = _mapping(source_model.get("files"), "dataset.source_model.files", required=True)
    if not files:
        raise DatasetContractError("dataset.source_model.files doit déclarer au moins un fichier.")

    validated: dict[str, dict[str, Any]] = {}
    for file_ref, definition in files.items():
        if not isinstance(file_ref, str) or not file_ref.strip():
            raise DatasetContractError("Une référence de fichier physique est vide ou invalide.")
        file_path = f"dataset.source_model.files.{file_ref}"
        file_config = _mapping(definition, file_path, required=True)
        _required_string(file_config, "format", file_path)
        _optional_string(file_config, "media_type", file_path)
        validated[file_ref] = file_config
    return validated


def _validate_geometry(layer: Mapping[str, Any], path: str) -> None:
    geometry = _mapping(layer.get("geometry"), f"{path}.geometry", required=True)
    geometry_type = geometry.get("type")

    # type: null représente explicitement une couche non spatiale.
    if geometry_type is not None:
        if isinstance(geometry_type, str) and geometry_type.strip():
            geometry_types = [geometry_type.strip()]
        elif (
            isinstance(geometry_type, list)
            and geometry_type
            and all(isinstance(item, str) and item.strip() for item in geometry_type)
        ):
            geometry_types = [item.strip() for item in geometry_type]
        else:
            raise DatasetContractError(
                f"'{path}.geometry.type' doit être null, une chaîne ou une liste non vide de chaînes."
            )
        if len(set(geometry_types)) != len(geometry_types):
            raise DatasetContractError(f"'{path}.geometry.type' contient des doublons.")

    _optional_string(geometry, "crs", f"{path}.geometry")
    dimensions = geometry.get("dimensions")
    if dimensions is not None:
        allowed_dimensions = {"XY", "XYZ", "XYM", "XYZM"}
        if not isinstance(dimensions, str) or dimensions.upper() not in allowed_dimensions:
            raise DatasetContractError(
                f"'{path}.geometry.dimensions' doit être l'une des valeurs {sorted(allowed_dimensions)}."
            )


def _validate_properties(layer: Mapping[str, Any], path: str) -> dict[str, dict[str, Any]]:
    properties = _mapping(layer.get("properties"), f"{path}.properties", required=True)
    if not properties:
        raise DatasetContractError(f"'{path}.properties' doit déclarer au moins une propriété.")

    validated: dict[str, dict[str, Any]] = {}
    for property_name, definition in properties.items():
        if not isinstance(property_name, str) or not property_name.strip():
            raise DatasetContractError(f"'{path}.properties' contient un nom de propriété vide.")
        property_path = f"{path}.properties.{property_name}"
        property_config = _mapping(definition, property_path, required=True)
        _required_string(property_config, "type", property_path)
        if "nullable" in property_config and not isinstance(property_config["nullable"], bool):
            raise DatasetContractError(f"'{property_path}.nullable' doit être booléen.")
        validated[property_name] = property_config
    return validated


def _validate_layer(
    name: str,
    value: Any,
    files: Mapping[str, Mapping[str, Any]],
    container: str,
) -> dict[str, Any]:
    path = f"dataset.layers.{name}"
    layer = _mapping(value, path, required=True)

    file_ref = _required_string(layer, "file_ref", path)
    if file_ref not in files:
        raise DatasetContractError(
            f"'{path}.file_ref' référence le fichier '{file_ref}' absent de dataset.source_model.files."
        )

    if container.lower() in {"geopackage", "gpkg"}:
        _required_string(layer, "source_layer", path)
        file_format = str(files[file_ref].get("format", "")).lower()
        if file_format not in {"gpkg", "geopackage"}:
            raise DatasetContractError(
                f"'{path}.file_ref' doit référencer un fichier au format gpkg/geopackage "
                f"pour le conteneur '{container}'."
            )

    _validate_geometry(layer, path)
    properties = _validate_properties(layer, path)

    identifiers = _mapping(layer.get("identifiers"), f"{path}.identifiers")
    if "business_identifier" in identifiers:
        identifier = _required_string(identifiers, "business_identifier", f"{path}.identifiers")
        if identifier not in properties:
            raise DatasetContractError(
                f"'{path}.identifiers.business_identifier' référence la propriété absente '{identifier}'."
            )

    return layer


def _validate_contract(config: dict[str, Any]) -> None:
    contract = _mapping(config.get("contract"), "contract", required=True)
    if contract.get("name") != "dataset":
        raise DatasetContractError("contract.name doit valoir 'dataset'.")
    version = _required_string(contract, "version", "contract")
    if version != "2.0":
        raise DatasetContractError(
            f"Version de contrat Dataset non supportée : {version!r}. Version attendue : '2.0'."
        )

    dataset = _mapping(config.get("dataset"), "dataset", required=True)
    for field in ("id", "domain", "name"):
        _required_string(dataset, field, "dataset")

    provider = _mapping(dataset.get("provider"), "dataset.provider", required=True)
    _required_string(provider, "name", "dataset.provider")
    _required_string(provider, "source_name", "dataset.provider")

    product = _mapping(dataset.get("product"), "dataset.product", required=True)
    _required_string(product, "name", "dataset.product")

    source_model = _mapping(dataset.get("source_model"), "dataset.source_model", required=True)
    container = _required_string(source_model, "container", "dataset.source_model")
    _optional_string(source_model, "encoding", "dataset.source_model")
    files = _validate_file_definitions(source_model)

    identifiers = _mapping(dataset.get("identifiers"), "dataset.identifiers")
    global_identifier = identifiers.get("business_identifier")
    if global_identifier is not None:
        global_identifier = _required_string(
            identifiers, "business_identifier", "dataset.identifiers"
        )

    layers = _mapping(dataset.get("layers"), "dataset.layers", required=True)
    if not layers:
        raise DatasetContractError("dataset.layers doit contenir au moins une couche.")

    validated_layers: dict[str, dict[str, Any]] = {}
    for name, layer in layers.items():
        if not isinstance(name, str) or not name.strip():
            raise DatasetContractError("Nom de couche vide ou invalide.")
        validated_layers[name] = _validate_layer(name, layer, files, container)

    if global_identifier is not None:
        for layer_name, layer in validated_layers.items():
            properties = _mapping(layer.get("properties"), f"dataset.layers.{layer_name}.properties")
            if global_identifier not in properties:
                raise DatasetContractError(
                    "dataset.identifiers.business_identifier='{}' n'existe pas dans la couche '{}'. "
                    "Déclarez plutôt un identifiant au niveau des couches concernées.".format(
                        global_identifier, layer_name
                    )
                )

    relationships = _mapping(config.get("relationships"), "relationships")
    references = relationships.get("references", [])
    if references is not None and not isinstance(references, list):
        raise DatasetContractError("relationships.references doit être une liste.")

    for index, reference in enumerate(references or []):
        ref_path = f"relationships.references[{index}]"
        ref = _mapping(reference, ref_path, required=True)
        for field in ("from_layer", "from_field", "to_layer", "to_field"):
            _required_string(ref, field, ref_path)

        from_layer = ref["from_layer"]
        to_layer = ref["to_layer"]
        if from_layer not in validated_layers or to_layer not in validated_layers:
            raise DatasetContractError(f"'{ref_path}' référence une couche non déclarée.")

        from_properties = _mapping(
            validated_layers[from_layer].get("properties"), f"dataset.layers.{from_layer}.properties"
        )
        to_properties = _mapping(
            validated_layers[to_layer].get("properties"), f"dataset.layers.{to_layer}.properties"
        )
        if ref["from_field"] not in from_properties:
            raise DatasetContractError(
                f"'{ref_path}.from_field' référence la propriété absente "
                f"'{from_layer}.{ref['from_field']}'."
            )
        if ref["to_field"] not in to_properties:
            raise DatasetContractError(
                f"'{ref_path}.to_field' référence la propriété absente "
                f"'{to_layer}.{ref['to_field']}'."
            )


@dataclass(frozen=True, slots=True)
class DatasetContract:
    """Vue structurée et sans perte d'un fichier dataset.yaml V2."""

    raw: dict[str, Any]

    @property
    def contract(self) -> dict[str, Any]:
        return deepcopy(self.raw.get("contract", {}))

    @property
    def dataset(self) -> dict[str, Any]:
        return deepcopy(self.raw.get("dataset", {}))

    @property
    def dataset_id(self) -> str:
        return str(self.dataset["id"])

    @property
    def domain(self) -> str:
        return str(self.dataset["domain"])

    @property
    def provider(self) -> dict[str, Any]:
        return deepcopy(self.dataset.get("provider", {}))

    @property
    def product(self) -> dict[str, Any]:
        return deepcopy(self.dataset.get("product", {}))

    @property
    def source_model(self) -> dict[str, Any]:
        return deepcopy(self.dataset.get("source_model", {}))

    @property
    def files(self) -> dict[str, Any]:
        return deepcopy(self.source_model.get("files", {}))

    @property
    def identifiers(self) -> dict[str, Any]:
        return deepcopy(self.dataset.get("identifiers", {}))

    @property
    def layers(self) -> dict[str, Any]:
        return deepcopy(self.dataset.get("layers", {}))

    @property
    def relationships(self) -> dict[str, Any]:
        return deepcopy(self.raw.get("relationships", {}))

    def get_layer(self, layer_name: str) -> dict[str, Any]:
        try:
            return deepcopy(self.layers[layer_name])
        except KeyError as exc:
            raise DatasetContractError(
                f"Couche '{layer_name}' absente du dataset '{self.dataset_id}'."
            ) from exc

    def get_file(self, file_ref: str) -> dict[str, Any]:
        try:
            return deepcopy(self.files[file_ref])
        except KeyError as exc:
            raise DatasetContractError(
                f"Fichier physique '{file_ref}' absent du dataset '{self.dataset_id}'."
            ) from exc

    def get_layer_file(self, layer_name: str) -> dict[str, Any]:
        layer = self.get_layer(layer_name)
        file_ref = layer["file_ref"]
        result = self.get_file(file_ref)
        result["file_ref"] = file_ref
        if layer.get("source_layer") is not None:
            result["source_layer"] = layer["source_layer"]
        return result

    def get_business_identifier(self, layer_name: str) -> str | None:
        layer = self.get_layer(layer_name)
        layer_identifiers = _mapping(layer.get("identifiers"), f"dataset.layers.{layer_name}.identifiers")
        identifier = layer_identifiers.get("business_identifier")
        if identifier is None:
            identifier = self.identifiers.get("business_identifier")
        return str(identifier) if identifier is not None else None

    def get_layer_names(self) -> tuple[str, ...]:
        return tuple(self.layers.keys())

    def to_dict(self) -> dict[str, Any]:
        return deepcopy(self.raw)

    @classmethod
    def from_mapping(cls, config: Mapping[str, Any]) -> "DatasetContract":
        raw = _mapping(config, "<racine>", required=True)
        _validate_contract(raw)
        return cls(raw=raw)


def load_dataset_contract(path: Path | str) -> DatasetContract:
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Configuration dataset introuvable : {path}")
    with path.open("r", encoding="utf-8") as stream:
        config = yaml.safe_load(stream)
    if not isinstance(config, Mapping):
        raise DatasetContractError(
            f"Configuration YAML invalide : {path} (mapping racine attendu)."
        )
    return DatasetContract.from_mapping(config)
