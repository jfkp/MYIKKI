
from __future__ import annotations

from typing import Any


def order_gold_objects(
    active_objects: dict[str, dict[str, Any]],
    all_objects: dict[str, dict[str, Any]] | None = None,
) -> dict[str, dict[str, Any]]:
    """
    Ordonne les objets Gold en respectant :
    - load_order : priorité d'exécution parmi les objets disponibles ;
    - depends_on : dépendances obligatoires, exécutées avant l'objet.

    Détecte les ordres absents ou invalides, les dépendances inconnues,
    les dépendances désactivées et les cycles.
    """
    if not active_objects:
        raise ValueError("Aucun objet Gold actif à ordonnancer.")

    configured_objects = (
        all_objects if all_objects is not None else active_objects
    )

    # 1. Vérifier les load_order.
    for key, config in active_objects.items():
        order = config.get("load_order")

        if isinstance(order, bool) or not isinstance(order, int):
            raise ValueError(
                f"load_order absent ou invalide pour l'objet Gold {key!r}."
            )

    orders = [config["load_order"] for config in active_objects.values()]

    if len(orders) != len(set(orders)):
        raise ValueError(
            "Deux objets Gold ou plus possèdent le même load_order."
        )

    # 2. Construire le graphe des dépendances.
    dependencies: dict[str, list[str]] = {}
    dependents: dict[str, list[str]] = {
        key: [] for key in active_objects
    }
    in_degree: dict[str, int] = {
        key: 0 for key in active_objects
    }

    for key, config in active_objects.items():
        declared_dependencies = config.get("depends_on", [])

        if (
            not isinstance(declared_dependencies, list)
            or any(
                not isinstance(dep, str) or not dep.strip()
                for dep in declared_dependencies
            )
        ):
            raise ValueError(
                f"depends_on invalide pour l'objet Gold {key!r}."
            )

        if len(declared_dependencies) != len(set(declared_dependencies)):
            raise ValueError(
                f"Dépendance déclarée plusieurs fois pour l'objet Gold {key!r}."
            )

        dependencies[key] = declared_dependencies

        for dependency in declared_dependencies:
            if dependency not in configured_objects:
                raise ValueError(
                    f"Dépendance inconnue pour l'objet Gold {key!r} : "
                    f"{dependency!r}."
                )

            if dependency not in active_objects:
                raise ValueError(
                    f"Dépendance désactivée pour l'objet Gold {key!r} : "
                    f"{dependency!r} doit être activée."
                )

            dependents[dependency].append(key)
            in_degree[key] += 1

    # 3. Tri topologique avec load_order comme priorité.
    def sort_key(object_key: str) -> tuple[int, str]:
        return active_objects[object_key]["load_order"], object_key

    ready = sorted(
        [
            key for key, degree in in_degree.items()
            if degree == 0
        ],
        key=sort_key,
    )

    ordered_keys: list[str] = []

    while ready:
        current = ready.pop(0)
        ordered_keys.append(current)

        for dependent in dependents[current]:
            in_degree[dependent] -= 1

            if in_degree[dependent] == 0:
                ready.append(dependent)

        ready.sort(key=sort_key)

    # 4. Détecter les cycles.
    if len(ordered_keys) != len(active_objects):
        cyclic_objects = sorted(
            key for key, degree in in_degree.items()
            if degree > 0
        )
        raise ValueError(
            "Cycle détecté dans les dépendances Gold : "
            f"{cyclic_objects}."
        )

    return {
        key: active_objects[key]
        for key in ordered_keys
    }
