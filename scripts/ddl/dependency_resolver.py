
"""Résolution et validation des dépendances physiques du modèle DDL."""
from __future__ import annotations

from collections import defaultdict
from typing import Any

from .models import DDLModel, PhysicalObject, Constraint, ExternalObject


def _object_key(obj: PhysicalObject) -> tuple[str, str]:
    return obj.schema, obj.name


def _qualified_name(schema: str, name: str) -> str:
    return f"{schema}.{name}"


def _generated(obj: PhysicalObject) -> bool:
    return (
        obj.enabled
        and obj.generate_ddl
        and obj.lifecycle == "managed"
    )


def _constraint_kind(constraint: Constraint) -> str:
    return (constraint.kind or "").lower()


def _candidate_keys(obj: PhysicalObject) -> set[tuple[str, ...]]:
    """Retourne les clés pouvant être référencées par une FK."""
    keys = set()

    for constraint in obj.constraints:
        if _constraint_kind(constraint) in {"primary_key", "unique"}:
            columns = tuple(constraint.columns or [])
            if columns:
                keys.add(columns)

    return keys


def _strongly_connected_components(
    nodes: list[tuple[str, str]],
    graph: dict[tuple[str, str], set[tuple[str, str]]],
) -> list[list[tuple[str, str]]]:
    """Détecte les composantes fortement connexes avec Tarjan."""
    index = 0
    stack = []
    on_stack = set()
    indices = {}
    lowlinks = {}
    components = []

    def visit(node):
        nonlocal index

        indices[node] = index
        lowlinks[node] = index
        index += 1

        stack.append(node)
        on_stack.add(node)

        for neighbor in sorted(graph.get(node, set())):
            if neighbor not in indices:
                visit(neighbor)
                lowlinks[node] = min(
                    lowlinks[node],
                    lowlinks[neighbor],
                )
            elif neighbor in on_stack:
                lowlinks[node] = min(
                    lowlinks[node],
                    indices[neighbor],
                )

        if lowlinks[node] == indices[node]:
            component = []

            while True:
                member = stack.pop()
                on_stack.remove(member)
                component.append(member)

                if member == node:
                    break

            if len(component) > 1:
                components.append(sorted(component))
            elif node in graph.get(node, set()):
                components.append([node])

    for node in sorted(nodes):
        if node not in indices:
            visit(node)

    return components


def _topological_order(
    nodes: list[tuple[str, str]],
    graph: dict[tuple[str, str], set[tuple[str, str]]],
) -> list[tuple[str, str]]:
    """
    Produit un ordre de création.

    Les arêtes vont de la table cible vers la table source :
    la cible est donc créée avant la table qui la référence.
    Les objets cycliques sont ajoutés de manière déterministe ;
    leurs clés étrangères seront créées après les tables.
    """
    indegree = {node: 0 for node in nodes}

    for source, targets in graph.items():
        for target in targets:
            if source in indegree and target in indegree:
                indegree[target] += 1

    ready = sorted(
        node for node, degree in indegree.items()
        if degree == 0
    )

    result = []

    while ready:
        node = ready.pop(0)
        result.append(node)

        for neighbor in sorted(graph.get(node, set())):
            if neighbor not in indegree:
                continue

            indegree[neighbor] -= 1

            if indegree[neighbor] == 0:
                ready.append(neighbor)
                ready.sort()

    remaining = sorted(set(nodes) - set(result))
    result.extend(remaining)

    return result


def resolve_dependencies(model: DDLModel) -> dict[str, Any]:
    """
    Analyse les clés étrangères et les dépendances physiques.

    Cette fonction ne génère pas de SQL et ne modifie pas la base.
    Elle retourne un rapport exploitable par le générateur DDL.
    """
    errors = []
    warnings = []

    all_objects = {
        _object_key(obj): obj
        for obj in model.objects
    }

    generated_objects = {
        key: obj
        for key, obj in all_objects.items()
        if _generated(obj)
    }

    external_objects = {
        (obj.schema, obj.name): obj
        for obj in model.external_objects
    }

    generated_keys = set(generated_objects)

    graph = {
        key: set()
        for key in generated_keys
    }

    foreign_keys_total = 0
    internal_foreign_keys = 0
    external_foreign_keys = 0
    external_foreign_keys_unverified = 0
    malformed_foreign_keys = 0
    unknown_or_invalid_targets = 0
    excluded_targets = 0
    internal_targets_validated = 0

    for source_key, source in generated_objects.items():
        source_columns = {
            column.name
            for column in source.columns
        }

        for constraint in source.constraints:
            if _constraint_kind(constraint) != "foreign_key":
                continue

            foreign_keys_total += 1

            local_columns = tuple(constraint.columns or [])
            target_columns = tuple(
                constraint.references_columns or []
            )

            target_schema = constraint.references_schema
            target_table = constraint.references_table

            constraint_name = (
                constraint.name or "<sans nom>"
            )

            source_name = _qualified_name(*source_key)

            # Vérification de la définition de la FK.
            if (
                not local_columns
                or not target_columns
                or len(local_columns) != len(target_columns)
                or not target_schema
                or not target_table
            ):
                malformed_foreign_keys += 1
                errors.append(
                    f"Clé étrangère mal formée "
                    f"{source_name}.{constraint_name}."
                )
                continue

            # Vérification des colonnes locales.
            missing_local = [
                column
                for column in local_columns
                if column not in source_columns
            ]

            if missing_local:
                malformed_foreign_keys += 1
                errors.append(
                    f"Clé étrangère {source_name}.{constraint_name} : "
                    f"colonne(s) locale(s) inconnue(s) "
                    f"{missing_local}."
                )
                continue

            target_key = (target_schema, target_table)
            target_name = _qualified_name(*target_key)

            # La cible est déclarée comme dépendance externe.
            if target_key in external_objects:
                external_foreign_keys += 1
                external_foreign_keys_unverified += 1

                warnings.append(
                    f"Clé étrangère {source_name}.{constraint_name} : "
                    f"cible externe {target_name}, "
                    f"intégrité non vérifiée."
                )
                continue

            # La cible est inconnue.
            if target_key not in all_objects:
                unknown_or_invalid_targets += 1
                errors.append(
                    f"Clé étrangère {source_name}.{constraint_name} : "
                    f"cible inconnue {target_name}."
                )
                continue

            target = all_objects[target_key]

            # La cible existe dans le modèle mais n'est pas générée.
            if target_key not in generated_objects:
                excluded_targets += 1
                errors.append(
                    f"Clé étrangère {source_name}.{constraint_name} : "
                    f"cible {target_name} déclarée dans le modèle "
                    f"mais exclue de la génération DDL."
                )
                continue

            internal_foreign_keys += 1

            target_column_names = {
                column.name
                for column in target.columns
            }

            missing_target = [
                column
                for column in target_columns
                if column not in target_column_names
            ]

            if missing_target:
                unknown_or_invalid_targets += 1
                errors.append(
                    f"Clé étrangère {source_name}.{constraint_name} : "
                    f"colonnes cible(s) absente(s) "
                    f"{missing_target} dans {target_name}."
                )
                continue

            # PostgreSQL exige une clé primaire ou une contrainte
            # unique correspondant aux colonnes référencées.
            if target_columns not in _candidate_keys(target):
                unknown_or_invalid_targets += 1
                errors.append(
                    f"Clé étrangère {source_name}.{constraint_name} : "
                    f"les colonnes {list(target_columns)} de "
                    f"{target_name} ne correspondent pas à une "
                    f"clé primaire ou unique."
                )
                continue

            internal_targets_validated += 1

            # La cible doit être créée avant la table source.
            graph[target_key].add(source_key)

    nodes = sorted(generated_keys)

    cycle_components = _strongly_connected_components(
        nodes,
        graph,
    )

    creation_order = _topological_order(
        nodes,
        graph,
    )

    creation_order_names = [
        _qualified_name(*key)
        for key in creation_order
    ]

    cycle_names = [
        [
            _qualified_name(*key)
            for key in component
        ]
        for component in cycle_components
    ]

    dependencies = []

    for target_key in sorted(graph):
        for source_key in sorted(graph[target_key]):
            dependencies.append({
                "target": _qualified_name(*target_key),
                "source": _qualified_name(*source_key),
                "type": "foreign_key",
            })

    execution_phases = [
        "create_schemas",
        "create_sequences",
        "create_tables",
        "add_foreign_keys_after_all_tables_exist",
        "create_indexes",
        "apply_security",
    ]

    return {
        "valid": not errors,
        "errors_count": len(errors),
        "warnings_count": len(warnings),
        "errors": errors,
        "warnings": warnings,

        "objects_total": len(model.objects),
        "generated_objects_total": len(generated_objects),

        "foreign_keys_total": foreign_keys_total,
        "internal_foreign_keys": internal_foreign_keys,
        "external_foreign_keys": external_foreign_keys,
        "external_foreign_keys_unverified":
            external_foreign_keys_unverified,

        "internal_targets_validated_against_pk_or_unique":
            internal_targets_validated,

        "malformed_foreign_keys": malformed_foreign_keys,
        "unknown_or_invalid_targets": unknown_or_invalid_targets,
        "excluded_targets": excluded_targets,

        "dependencies": dependencies,
        "cycle_components": cycle_names,

        "creation_order": creation_order_names,
        "creation_order_count": len(creation_order_names),

        "execution_phases": execution_phases,
    }
