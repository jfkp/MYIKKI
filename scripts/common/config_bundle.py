"""Assemblage et validation croisée des contrats Dataset, Acquisition et Ingestion.

ConfigBundle charge les trois contrats V2 sans conversion de schéma,
sans reconstruction d'un YAML historique et sans accès aux systèmes métier.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

import yaml

from scripts.common.acquisition_contract import AcquisitionContract
from scripts.common.dataset_contract import DatasetContract
from scripts.common.ingestion_contract import IngestionContract
from scripts.common.paths import get_domain_config_paths


class ConfigBundleError(ValueError):
    """Erreur de chargement ou de cohérence du bundle de contrats."""


def _read_yaml(path: Path, label: str) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"Configuration {label} introuvable : {path}")
    try:
        with path.open("r", encoding="utf-8") as stream:
            value = yaml.safe_load(stream)
    except yaml.YAMLError as exc:
        raise ConfigBundleError(f"YAML {label} invalide ({path}) : {exc}") from exc

    if not isinstance(value, Mapping):
        raise ConfigBundleError(
            f"Configuration {label} invalide : mapping YAML attendu ({path})."
        )
    return deepcopy(dict(value))


def _validate_references(
    dataset: DatasetContract,
    acquisition: AcquisitionContract,
    ingestion: IngestionContract,
) -> None:
    """Valide les identifiants et les relations entre les trois contrats."""
    dataset_id = dataset.dataset_id

    if acquisition.dataset_ref != dataset_id:
        raise ConfigBundleError(
            f"acquisition.dataset_ref='{acquisition.dataset_ref}' ne correspond pas "
            f"à dataset.id='{dataset_id}'."
        )
    if ingestion.dataset_ref != dataset_id:
        raise ConfigBundleError(
            f"ingestion.dataset_ref='{ingestion.dataset_ref}' ne correspond pas "
            f"à dataset.id='{dataset_id}'."
        )

    try:
        acquisition.validate_against(dataset)
    except (ValueError, KeyError, TypeError) as exc:
        raise ConfigBundleError(f"Incohérence Dataset/Acquisition : {exc}") from exc

    available_layers = set(dataset.get_layer_names())
    selected_layers = set(acquisition.selected_layers)

    # Une table Silver peut préciser sa couche source. Lorsqu'elle le fait,
    # la référence doit être disponible et sélectionnée pour cette acquisition.
    for table_name, table_def in ingestion.silver_tables.items():
        source_layer = table_def.get("source_layer")
        if source_layer is None:
            continue
        if not isinstance(source_layer, str) or not source_layer.strip():
            raise ConfigBundleError(
                f"ingestion.silver.tables.{table_name}.source_layer "
                "doit être une chaîne non vide."
            )
        if source_layer not in available_layers:
            raise ConfigBundleError(
                f"Table Silver '{table_name}' référence une couche absente du Dataset : "
                f"{source_layer!r}."
            )
        if source_layer not in selected_layers:
            raise ConfigBundleError(
                f"Table Silver '{table_name}' référence la couche '{source_layer}', "
                "qui n'est pas sélectionnée dans Acquisition."
            )

    # Une référence explicite de schéma de métadonnées doit être cohérente.
    target = ingestion.target
    metadata_schema = target.get("metadata_schema")
    if metadata_schema is not None and metadata_schema != ingestion.metadata["schema"]:
        raise ConfigBundleError(
            "Incohérence du schéma de métadonnées : "
            f"target.metadata_schema='{metadata_schema}' et "
            f"metadata.schema='{ingestion.metadata['schema']}'."
        )


@dataclass(frozen=True, slots=True)
class ConfigBundle:
    """Trois contrats V2 validés et associés au même dataset."""

    dataset_path: Path
    acquisition_path: Path
    ingestion_path: Path
    dataset: DatasetContract
    acquisition: AcquisitionContract
    ingestion: IngestionContract

    @property
    def domain(self) -> str:
        return self.dataset.domain

    @property
    def dataset_id(self) -> str:
        return self.dataset.dataset_id

    @property
    def selected_layers(self) -> tuple[str, ...]:
        return self.acquisition.selected_layers

    def to_dict(self) -> dict[str, dict[str, Any]]:
        """Retourne une représentation indépendante des objets internes."""
        return {
            "dataset": self.dataset.to_dict(),
            "acquisition": self.acquisition.to_dict(),
            "ingestion": self.ingestion.to_dict(),
        }

    @classmethod
    def from_mappings(
        cls,
        *,
        dataset_config: Mapping[str, Any],
        acquisition_config: Mapping[str, Any],
        ingestion_config: Mapping[str, Any],
        dataset_path: Path | str = "<memory>/dataset.yaml",
        acquisition_path: Path | str = "<memory>/acquisition.yaml",
        ingestion_path: Path | str = "<memory>/ingestion.yaml",
    ) -> "ConfigBundle":
        """Construit un bundle depuis trois mappings déjà chargés."""
        try:
            dataset = DatasetContract.from_mapping(dataset_config)
            acquisition = AcquisitionContract.from_mapping(acquisition_config)
            ingestion = IngestionContract.from_mapping(ingestion_config)
        except (ValueError, KeyError, TypeError) as exc:
            raise ConfigBundleError(f"Contrat invalide dans le bundle : {exc}") from exc

        _validate_references(dataset, acquisition, ingestion)
        return cls(
            dataset_path=Path(dataset_path),
            acquisition_path=Path(acquisition_path),
            ingestion_path=Path(ingestion_path),
            dataset=dataset,
            acquisition=acquisition,
            ingestion=ingestion,
        )

    @classmethod
    def load(
        cls,
        *,
        dataset_path: Path | str,
        acquisition_path: Path | str,
        ingestion_path: Path | str,
    ) -> "ConfigBundle":
        """Charge les trois fichiers YAML et valide les contrats V2."""
        dataset_file = Path(dataset_path).resolve()
        acquisition_file = Path(acquisition_path).resolve()
        ingestion_file = Path(ingestion_path).resolve()

        dataset_raw = _read_yaml(dataset_file, "dataset")
        acquisition_raw = _read_yaml(acquisition_file, "acquisition")
        ingestion_raw = _read_yaml(ingestion_file, "ingestion")

        return cls.from_mappings(
            dataset_config=dataset_raw,
            acquisition_config=acquisition_raw,
            ingestion_config=ingestion_raw,
            dataset_path=dataset_file,
            acquisition_path=acquisition_file,
            ingestion_path=ingestion_file,
        )


def load_config_bundle(
    domain: str | None = None,
    *,
    dataset_path: Path | str | None = None,
    acquisition_path: Path | str | None = None,
    ingestion_path: Path | str | None = None,
) -> ConfigBundle:
    """Charge un bundle par domaine ou depuis trois chemins explicites.

    Usage recommandé :
        load_config_bundle("cadastre")

    Usage explicite conservé :
        load_config_bundle(
            dataset_path=...,
            acquisition_path=...,
            ingestion_path=...,
        )

    Les deux modes sont mutuellement exclusifs.
    """
    explicit_paths = (dataset_path, acquisition_path, ingestion_path)

    if domain is not None:
        if any(path is not None for path in explicit_paths):
            raise ConfigBundleError(
                "Fournir soit un domaine, soit les trois chemins explicites, pas les deux."
            )
        try:
            paths = get_domain_config_paths(domain)
        except ValueError as exc:
            raise ConfigBundleError(str(exc)) from exc
        return ConfigBundle.load(**paths.as_kwargs())

    if not all(path is not None for path in explicit_paths):
        missing = [
            name
            for name, value in zip(
                ("dataset_path", "acquisition_path", "ingestion_path"),
                explicit_paths,
            )
            if value is None
        ]
        raise ConfigBundleError(
            "Chemins de configuration incomplets. Paramètres manquants : "
            + ", ".join(missing)
            + "."
        )

    return ConfigBundle.load(
        dataset_path=dataset_path,
        acquisition_path=acquisition_path,
        ingestion_path=ingestion_path,
    )
