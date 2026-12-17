
"""Chargement et normalisation des contrats de configuration Gold V2."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

import yaml

from scripts.gold.models import (
    ContractConfig,
    DomainConfig,
    GoldConfig,
    GoldObjectConfig,
    PublicationConfig,
    QualityConfig,
    SourcesConfig,
    StorageConfig,
    TransformationConfig,
)


class GoldConfigError(ValueError):
    """Erreur de lecture, de structure ou de validation d'un contrat Gold."""


def _mapping(value: Any, path: str) -> dict[str, Any]:
    if value is None:
        return {}
    if not isinstance(value, Mapping):
        raise GoldConfigError(
            f"{path} doit être un objet YAML (mapping), "
            f"reçu : {type(value).__name__}."
        )
    return dict(value)


def _required_mapping(
    parent: Mapping[str, Any],
    key: str,
    parent_path: str,
) -> dict[str, Any]:
    path = f"{parent_path}.{key}"
    if key not in parent:
        raise GoldConfigError(f"Champ obligatoire absent : {path}.")
    value = _mapping(parent[key], path)
    if not value:
        raise GoldConfigError(f"Le champ {path} ne peut pas être vide.")
    return value


def _required_string(
    parent: Mapping[str, Any],
    key: str,
    parent_path: str,
) -> str:
    path = f"{parent_path}.{key}"
    value = parent.get(key)
    if not isinstance(value, str) or not value.strip():
        raise GoldConfigError(
            f"Champ obligatoire {path} absent ou invalide."
        )
    return value.strip()


def _optional_string(value: Any, path: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise GoldConfigError(f"{path} doit être une chaîne.")
    return value.strip() or None


def _string_tuple(value: Any, path: str) -> tuple[str, ...]:
    if value is None:
        return ()
    if not isinstance(value, list):
        raise GoldConfigError(f"{path} doit être une liste.")
    result: list[str] = []
    for index, item in enumerate(value):
        if not isinstance(item, str) or not item.strip():
            raise GoldConfigError(
                f"{path}[{index}] doit être une chaîne non vide."
            )
        result.append(item.strip())
    return tuple(result)


def _boolean(
    parent: Mapping[str, Any],
    key: str,
    default: bool,
    path: str,
) -> bool:
    value = parent.get(key, default)
    if not isinstance(value, bool):
        raise GoldConfigError(f"{path}.{key} doit être un booléen.")
    return value


def _integer_or_none(value: Any, path: str) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise GoldConfigError(f"{path} doit être un entier.")
    return value


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise GoldConfigError(f"Fichier de configuration introuvable : {path}")

    if not path.is_file():
        raise GoldConfigError(f"Le chemin n'est pas un fichier : {path}")

    try:
        with path.open("r", encoding="utf-8") as stream:
            content = yaml.safe_load(stream)
    except yaml.YAMLError as exc:
        raise GoldConfigError(
            f"YAML invalide dans {path} : {exc}"
        ) from exc
    except OSError as exc:
        raise GoldConfigError(
            f"Impossible de lire {path} : {exc}"
        ) from exc

    if not isinstance(content, Mapping):
        raise GoldConfigError(
            f"La racine du fichier {path} doit être un mapping YAML."
        )

    return dict(content)


def _normalize_contract(
    raw: Mapping[str, Any],
    metadata: Mapping[str, Any],
    publication: Mapping[str, Any],
    compatibility: Mapping[str, Any],
) -> ContractConfig:
    contract = _required_mapping(raw, "contract", "root")
    snapshot = _mapping(
        publication.get("snapshot"),
        "publication.snapshot",
    )

    return ContractConfig(
        name=_required_string(contract, "name", "contract"),
        version=_required_string(contract, "version", "contract"),
        source_contract_version=_optional_string(
            metadata.get("source_contract_version"),
            "metadata.source_contract_version",
        ),
        loader_generation=_optional_string(
            compatibility.get("loader_generation"),
            "compatibility.loader_generation",
        ),
        definition_version=_optional_string(
            snapshot.get("definition_version"),
            "publication.snapshot.definition_version",
        ),
        raw=dict(contract),
    )


def _normalize_domain(target: Mapping[str, Any]) -> DomainConfig:
    domain = _required_mapping(target, "domain", "target")

    name = _required_string(domain, "name", "target.domain")
    publication_name = _required_string(
        domain,
        "publication_name",
        "target.domain",
    )

    scope = {
        key: value
        for key, value in domain.items()
        if key not in {"name", "publication_name"}
    }

    return DomainConfig(
        name=name,
        publication_name=publication_name,
        scope=scope,
        raw=dict(domain),
    )


def _normalize_storage(
    target: Mapping[str, Any],
    metadata: Mapping[str, Any],
) -> StorageConfig:
    database = _mapping(target.get("database"), "target.database")

    schemas = {
        "silver": target.get("silver_schema"),
        "gold": target.get("gold_schema"),
        "metadata": target.get("metadata_schema"),
    }

    for name, value in schemas.items():
        if not isinstance(value, str) or not value.strip():
            raise GoldConfigError(
                f"target.{name}_schema absent ou invalide."
            )

    metadata_tables = {
        "ingestion_execution": metadata.get("ingestion_execution_table"),
        **_mapping(
            metadata.get("snapshot_tables"),
            "metadata.snapshot_tables",
        ),
    }

    return StorageConfig(
        database=database,
        schemas=schemas,
        metadata_tables=metadata_tables,
        raw={
            "target": dict(target),
            "metadata": dict(metadata),
        },
    )


def _normalize_sources(
    raw: Mapping[str, Any],
    silver: Mapping[str, Any],
    metadata: Mapping[str, Any],
) -> SourcesConfig:
    reader = _mapping(silver.get("reader"), "silver.reader")

    provider = _required_string(reader, "adapter", "silver.reader")

    resolution = {
        "dataset_ref": raw.get("dataset_ref"),
        "source_contract": metadata.get("source_contract"),
        "reader": reader,
        "silver_tables": _mapping(
            silver.get("tables"),
            "silver.tables",
        ),
    }

    return SourcesConfig(
        provider=provider,
        resolution=resolution,
        raw={
            "dataset_ref": raw.get("dataset_ref"),
            "metadata": dict(metadata),
            "silver": dict(silver),
        },
    )


def _normalize_gold_object(
    name: str,
    raw_object: Any,
    gold_schema: str,
) -> GoldObjectConfig:
    path = f"gold.objects.{name}"
    obj = _mapping(raw_object, path)

    source_layer = _required_string(obj, "source_layer", path)
    table = _required_string(obj, "table", path)
    columns = _required_mapping(obj, "columns", path)

    enabled = _boolean(obj, "enabled", True, path)
    required = _boolean(obj, "required", enabled, path)

    load_order = _integer_or_none(
        obj.get("load_order"),
        f"{path}.load_order",
    )

    depends_on = _string_tuple(
        obj.get("depends_on"),
        f"{path}.depends_on",
    )

    transformations: list[str] = []
    geometry_columns: dict[str, Any] = {}

    for column_name, raw_column in columns.items():
        column_path = f"{path}.columns.{column_name}"
        column = _mapping(raw_column, column_path)

        transformation = _optional_string(
            column.get("transformation"),
            f"{column_path}.transformation",
        )
        if transformation and transformation not in transformations:
            transformations.append(transformation)

        column_type = str(column.get("type", "")).lower()
        if column_type.startswith("geometry"):
            geometry_columns[column_name] = column

    known_keys = {
        "enabled",
        "required",
        "source_layer",
        "loader",
        "load_order",
        "depends_on",
        "table",
        "description",
        "columns",
        "business_key",
        "transformations",
        "geometry",
        "quality",
    }

    extensions = {
        key: value
        for key, value in obj.items()
        if key not in known_keys
    }

    return GoldObjectConfig(
        name=name,
        enabled=enabled,
        required=required,
        load_order=load_order,
        depends_on=depends_on,
        loader_type=_optional_string(
            obj.get("loader"),
            f"{path}.loader",
        ),
        source={"layer": source_layer},
        target={
            "schema": gold_schema,
            "table": table,
        },
        columns=columns,
        business_key=_string_tuple(
            obj.get("business_key"),
            f"{path}.business_key",
        ),
        transformations=tuple(transformations),
        geometry={
            "columns": geometry_columns,
            **_mapping(obj.get("geometry"), f"{path}.geometry"),
        },
        quality=_mapping(obj.get("quality"), f"{path}.quality"),
        extensions=extensions,
        raw=dict(obj),
    )


def _normalize_objects(
    gold: Mapping[str, Any],
    gold_schema: str,
) -> dict[str, GoldObjectConfig]:
    raw_objects = _required_mapping(gold, "objects", "gold")

    objects: dict[str, GoldObjectConfig] = {}

    for name, raw_object in raw_objects.items():
        if not isinstance(name, str) or not name.strip():
            raise GoldConfigError(
                "Chaque objet Gold doit avoir un nom non vide."
            )

        objects[name] = _normalize_gold_object(
            name=name,
            raw_object=raw_object,
            gold_schema=gold_schema,
        )

    return objects


def _normalize_transformations(
    raw: Mapping[str, Any],
    gold: Mapping[str, Any],
) -> TransformationConfig:
    definitions = _mapping(
        raw.get("definitions"),
        "transformations.definitions",
    )

    # La politique géométrique de gold est conservée séparément
    # de celle de transformations pour ne pas perdre l'information.
    geometry_policy = _mapping(
        raw.get("geometry_policy"),
        "transformations.geometry_policy",
    )
    gold_geometry_policy = _mapping(
        gold.get("geometry_policy"),
        "gold.geometry_policy",
    )

    return TransformationConfig(
        definitions=definitions,
        geometry_policy={
            "transformations": geometry_policy,
            "gold": gold_geometry_policy,
        },
        raw=dict(raw),
    )


def _normalize_quality(raw: Mapping[str, Any]) -> QualityConfig:
    validation = _mapping(raw.get("validation"), "quality.validation")

    checks = raw.get("checks", [])
    if not isinstance(checks, list):
        raise GoldConfigError("quality.checks doit être une liste.")

    return QualityConfig(
        global_rules=validation,
        object_rules={},
        rejection_policy=_mapping(
            raw.get("rejection_policy"),
            "quality.rejection_policy",
        ),
        checks=tuple(
            _mapping(item, f"quality.checks[{index}]")
            for index, item in enumerate(checks)
        ),
        raw=dict(raw),
    )


def _normalize_publication(
    raw: Mapping[str, Any],
) -> PublicationConfig:
    enabled = _boolean(raw, "enabled", True, "publication")

    snapshot = _mapping(
        raw.get("snapshot"),
        "publication.snapshot",
    )

    readiness_policy = _mapping(
        raw.get("readiness_policy"),
        "publication.readiness_policy",
    )

    return PublicationConfig(
        enabled=enabled,
        snapshot=snapshot,
        readiness_policy=readiness_policy,
        raw=dict(raw),
    )


def normalize_gold_config(raw: Mapping[str, Any]) -> GoldConfig:
    """Normalise un dictionnaire YAML V2 en GoldConfig."""

    root = _mapping(raw, "root")

    contract_raw = _required_mapping(root, "contract", "root")
    if contract_raw.get("version") != "2.0":
        raise GoldConfigError(
            "Version de contrat non supportée : "
            f"{contract_raw.get('version')!r}. Version attendue : '2.0'."
        )

    metadata = _required_mapping(root, "metadata", "root")
    silver = _required_mapping(root, "silver", "root")
    gold = _required_mapping(root, "gold", "root")
    target = _required_mapping(root, "target", "root")
    transformations = _mapping(
        root.get("transformations"),
        "transformations",
    )
    quality = _mapping(root.get("quality"), "quality")
    publication = _mapping(root.get("publication"), "publication")
    compatibility = _mapping(
        root.get("compatibility"),
        "compatibility",
    )

    gold_schema = _required_string(
        target,
        "gold_schema",
        "target",
    )

    objects = _normalize_objects(gold, gold_schema)

    if not objects:
        raise GoldConfigError("Aucun objet Gold n'est déclaré.")

    return GoldConfig(
        contract=_normalize_contract(
            root,
            metadata,
            publication,
            compatibility,
        ),
        domain=_normalize_domain(target),
        storage=_normalize_storage(target, metadata),
        sources=_normalize_sources(root, silver, metadata),
        objects=objects,
        transformations=_normalize_transformations(
            transformations,
            gold,
        ),
        quality=_normalize_quality(quality),
        publication=_normalize_publication(publication),
        raw=root,
    )


def load_gold_config(
    path: str | Path,
    *,
    require_executable: bool = False,
) -> GoldConfig:
    """Charge un contrat YAML V2.

    Par défaut, un contrat préparatoire peut être chargé pour analyse
    et dry-run. Avec require_executable=True, les contrats en brouillon
    sont refusés.
    """

    config_path = Path(path)
    raw = _load_yaml(config_path)
    config = normalize_gold_config(raw)

    if require_executable:
        generation = config.contract.loader_generation

        if generation == "configuration_only_draft":
            raise GoldConfigError(
                "Exécution réelle interdite : "
                "compatibility.loader_generation vaut "
                "'configuration_only_draft'."
            )

        if generation != "bundle_v2":
            raise GoldConfigError(
                "Génération de loader non autorisée pour l'exécution : "
                f"{generation!r}. Valeur attendue : 'bundle_v2'."
            )

    return config
