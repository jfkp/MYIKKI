"""Fusion stricte de modèles DDL V2.

Les objets domain-owned restent propres à leur domaine. Les objets shared ne
peuvent être mutualisés que si leur définition physique est identique.
Les dépendances externes sont conservées et dédupliquées.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, is_dataclass
from typing import Any, Iterable

from .models import DDLModel, PhysicalObject, ExternalObject


class MergeError(ValueError):
    """Erreur de fusion bloquante (optionnelle, selon l'appelant)."""


def _freeze(value: Any) -> Any:
    """Convertit récursivement une valeur en structure comparable."""
    if is_dataclass(value):
        value = asdict(value)
    if isinstance(value, dict):
        return tuple(sorted((str(k), _freeze(v)) for k, v in value.items()))
    if isinstance(value, (list, tuple)):
        return tuple(_freeze(v) for v in value)
    if isinstance(value, set):
        return tuple(sorted((_freeze(v) for v in value), key=repr))
    return value


def _column_signature(column: Any) -> tuple[Any, ...]:
    return (
        column.name, column.data_type, column.nullable, _freeze(column.default),
        _freeze(column.generation), column.description, column.source_path,
        column.source_type, _freeze(column.geometry), _freeze(column.source_definition),
        _freeze(getattr(column, "semantic", {})), _freeze(getattr(column, "possible_values", [])),
        _freeze(getattr(column, "max_length", None)),
    )


def _constraint_signature(constraint: Any) -> tuple[Any, ...]:
    return (
        constraint.kind, tuple(constraint.columns), constraint.name,
        constraint.expression, constraint.references_schema,
        constraint.references_table, tuple(constraint.references_columns),
        constraint.on_delete, constraint.on_update,
        _freeze(constraint.source_definition),
    )


def _index_signature(index: Any) -> tuple[Any, ...]:
    return (
        tuple(index.columns), index.name, str(index.method).lower(), index.unique,
        index.where, _freeze(index.order), _freeze(index.source_definition),
    )


def _object_signature(obj: PhysicalObject) -> tuple[Any, ...]:
    """Signature physique et DDL, hors provenance propre à chaque domaine."""
    return (
        obj.schema, obj.name, obj.logical_name, obj.object_type,
        obj.ownership, obj.lifecycle,
        tuple(_column_signature(c) for c in obj.columns),
        tuple(sorted((_constraint_signature(c) for c in obj.constraints), key=repr)),
        tuple(sorted((_index_signature(i) for i in obj.indexes), key=repr)),
        obj.description, obj.enabled, obj.generate_ddl, obj.source_section,
        obj.source_layer, obj.loader, obj.load_order, tuple(obj.depends_on),
        _freeze(obj.source_definition), _freeze(obj.source_layer_definition),
    )


def _security_signature(security: Any) -> tuple[Any, ...]:
    return (
        security.execution_user, security.object_owner,
        tuple(sorted((p.name, p.role, p.enabled, _freeze(p.privileges))
                     for p in security.profiles)),
        _freeze(security.default_privileges),
    )


def _domain_key(domain: Any) -> tuple[Any, ...]:
    return (domain.domain_name, domain.dataset_id, domain.publication_name, domain.scope_type)


def _domain_signature(domain: Any) -> tuple[Any, ...]:
    values = asdict(domain) if is_dataclass(domain) else vars(domain)
    return _freeze({
        key: value
        for key, value in values.items()
        if key != "database"
    })


def _external_key(item: ExternalObject) -> tuple[str, str, str]:
    return (item.schema, item.name, item.object_type)


def _add_error(model: DDLModel, message: str) -> None:
    if message not in model.errors:
        model.errors.append(message)


def merge_models(models: Iterable[DDLModel]) -> DDLModel:
    """Fusionne plusieurs modèles V2 en appliquant la politique strict.

    - même objet shared + définition identique : mutualisation autorisée ;
       divergence : erreur bloquante ;
    - objet domain + même clé physique dans plusieurs domaines : collision ;
    - même objet domain redéclaré à l'identique dans le même dataset : dédoublonné ;
    - objets ayant des clés physiques différentes : conservés séparément.

    Les erreurs sont accumulées dans ``result.errors`` ; la fonction ne lève
    pas d'exception afin de permettre la production d'un rapport complet.
    """
    models = list(models)
    if not models:
        result = DDLModel(database=None, storage_type="")
        result.errors.append("Aucun modèle fourni pour la fusion.")
        return result

    result = DDLModel(
        database=None,
        storage_type=models[0].storage_type,
        contract_kind="metadata_core" if all(getattr(m, "contract_kind", "domain") == "metadata_core" for m in models) else "domain")

    storage_types = {str(m.storage_type).lower() for m in models}
    if len(storage_types) != 1:
        _add_error(
            result,
            f"Types de stockage différents : {sorted(storage_types)}."
        )
    if len({_security_signature(m.security) for m in models}) > 1:
        _add_error(result, "Définitions de sécurité divergentes entre les configurations.")
    else:
        result.security = deepcopy(models[0].security)

    result.policies = deepcopy(models[0].policies)
    for model in models[1:]:
        if _freeze(model.policies) != _freeze(result.policies):
            _add_error(result, "Politiques DDL divergentes entre les modèles.")

    # Domaines : déduplication exacte, divergence de contexte bloquante.
    domains: dict[tuple[Any, ...], Any] = {}
    for model in models:
        result.source_paths.extend(p for p in model.source_paths if p not in result.source_paths)
        result.warnings.extend(model.warnings)
        result.errors.extend(model.errors)
        for domain in model.domains:
            key = _domain_key(domain)
            if key in domains and _domain_signature(domains[key]) != _domain_signature(domain):
                _add_error(result, f"Contexte de domaine divergent pour {key}.")
            else:
                domains[key] = deepcopy(domain)
    result.domains = [domains[k] for k in sorted(domains, key=repr)]

    # Objets physiques : indexés par identité PostgreSQL réelle.
    objects: dict[tuple[str, str], PhysicalObject] = {}
    for model in models:
        for obj in model.objects:
            key = (obj.schema, obj.name)
            current = objects.get(key)
            if current is None:
                objects[key] = deepcopy(obj)
                continue

            same_definition = _object_signature(current) == _object_signature(obj)
            same_owner = (current.ownership == obj.ownership and current.lifecycle == obj.lifecycle)
            same_domain = (current.domain_name == obj.domain_name and current.dataset_id == obj.dataset_id)

            if not same_owner:
                _add_error(result, f"Ownership/lifecycle incompatibles pour {key[0]}.{key[1]} : "
                                  f"{current.ownership}/{current.lifecycle} vs {obj.ownership}/{obj.lifecycle}.")
            elif current.ownership == "shared":
                if not same_definition:
                    _add_error(result, f"Définitions divergentes pour l'objet shared {key[0]}.{key[1]}.")
                # Une seule instance physique pour une déclaration shared identique.
            elif same_domain:
                if not same_definition:
                    _add_error(result, f"Redéfinitions divergentes dans le même domaine pour {key[0]}.{key[1]}.")
                # Même domaine/dataset et définition identique : doublon exact.
            else:
                _add_error(result, f"Collision d'objets domain-owned pour {key[0]}.{key[1]} : "
                                  f"{current.domain_name}/{current.dataset_id} vs {obj.domain_name}/{obj.dataset_id}.")

    result.objects = [objects[k] for k in sorted(objects)]

    # Séquences V2 : identité (schema, name), définition stricte.
    sequences: dict[tuple[str, str], Any] = {}
    for model in models:
        for sequence in model.sequences:
            key = (sequence.schema, sequence.name)
            if key not in sequences:
                sequences[key] = deepcopy(sequence)
            elif _freeze(sequences[key].definition) != _freeze(sequence.definition):
                _add_error(result, f"Définitions divergentes pour la séquence {key[0]}.{key[1]}.")
    result.sequences = [sequences[k] for k in sorted(sequences)]

    # Relations logiques : elles ne sont jamais transformées en FK ici.
    relationships: dict[Any, Any] = {}
    for model in models:
        for relationship in model.logical_relationships:
            key = _freeze(relationship)
            relationships.setdefault(key, deepcopy(relationship))
    result.logical_relationships = list(relationships.values())

    # Dépendances externes explicites : déduplication et agrégation des références.
    external: dict[tuple[str, str, str], ExternalObject] = {}
    for model in models:
        for item in model.external_objects:
            key = _external_key(item)
            if key not in external:
                external[key] = deepcopy(item)
                continue
            current = external[key]
            if (current.ownership, current.lifecycle) != (item.ownership, item.lifecycle):
                _add_error(result, f"Déclarations externes incompatibles pour {key}.")
            current.referenced_by = sorted(set(current.referenced_by) | set(item.referenced_by))
            current.provenance = {
                "declarations": [current.provenance, item.provenance]
            } if current.provenance != item.provenance else current.provenance
            if current.reason != item.reason and item.reason:
                current.reason = "; ".join(sorted(set(filter(None, [current.reason, item.reason]))))
    # Une dépendance déclarée externe par un domaine devient interne si le\n    # contrat metadata-core fournit désormais la table physique.\n    physical_keys = {(obj.schema, obj.name) for obj in result.objects}\n    result.external_objects = [external[k] for k in sorted(external)\n                               if (k[0], k[1]) not in physical_keys]

    # Toute FK dont la cible n'est ni un objet fusionné ni une dépendance déjà
    # déclarée devient une dépendance externe à vérifier par le validateur.
    known = {(obj.schema, obj.name) for obj in result.objects}
    known_external = {(obj.schema, obj.name) for obj in result.external_objects}
    inferred: dict[tuple[str, str], set[str]] = {}
    for obj in result.objects:
        for constraint in obj.constraints:
            if constraint.kind != "foreign_key" or not constraint.references_table:
                continue
            target = (constraint.references_schema or obj.schema, constraint.references_table)
            if target not in known and target not in known_external:
                inferred.setdefault(target, set()).add(f"{obj.schema}.{obj.name}")
    for (schema, name), sources in sorted(inferred.items()):
        result.external_objects.append(ExternalObject(
            schema=schema, name=name, object_type="table", ownership="external",
            lifecycle="external", reason="Cible de clé étrangère absente du périmètre fusionné ; à vérifier.",
            referenced_by=sorted(sources), provenance={"inferred_by": "merger"},
        ))

    result.warnings = list(dict.fromkeys(result.warnings))
    result.errors = list(dict.fromkeys(result.errors))
    return result


def merge_files(contract_pairs: Iterable[tuple[str, str]]) -> DDLModel:
    """Charge et fusionne des paires ``(dataset.yaml, ingestion.yaml)`` V2."""
    from .contracts.loader import load_bundle
    from .normalizer import normalize_bundle
    return merge_models(normalize_bundle(load_bundle(dataset, ingestion))
                        for dataset, ingestion in contract_pairs)


def merge_files_with_metadata(
    contract_pairs: Iterable[tuple[str, str]],
    metadata_core_path: str | None = None,
) -> DDLModel:
    """Fusionne les domaines et, si fourni, le contrat metadata-core."""
    from .contracts.loader import load_bundle, load_metadata_core
    from .normalizer import normalize_bundle, normalize_metadata_core

    models = [
        normalize_bundle(load_bundle(dataset_path, ingestion_path))
        for dataset_path, ingestion_path in contract_pairs
    ]
    if metadata_core_path:
        loaded = load_metadata_core(metadata_core_path)
        models.insert(0, normalize_metadata_core(loaded, metadata_core_path))
    return merge_models(models)
