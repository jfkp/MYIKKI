
"""Validation structurelle et inter-objets du modèle intermédiaire DDL."""
from __future__ import annotations

from collections import Counter
import re

try:
    from .models import DDLModel, PhysicalObject
except ImportError:
    from models import DDLModel, PhysicalObject


SUPPORTED_TYPES = {"postgresql"}
SUPPORTED_OBJECT_TYPES = {"table", "view", "materialized_view", "sequence"}
SUPPORTED_OWNERSHIPS = {"domain", "shared"}
SUPPORTED_LIFECYCLES = {"managed", "external"}
SUPPORTED_CONSTRAINTS = {"primary_key", "foreign_key", "unique", "check"}
SUPPORTED_INDEX_METHODS = {"btree", "gist", "gin", "hash", "brin"}
SUPPORTED_DIMENSIONS = {"XY", "XYZ", "XYM", "XYZM"}


def _label(obj: PhysicalObject) -> str:
    return f"{obj.schema}.{obj.name}"


def _candidate_keys(obj: PhysicalObject) -> set[tuple[str, ...]]:
    """Retourne les clés candidates déclarées explicitement."""
    return {
        tuple(con.columns)
        for con in obj.constraints
        if con.kind in {"primary_key", "unique"} and con.columns
    }


def _geometry_errors(obj: PhysicalObject, column, prefix: str) -> list[str]:
    errors = []
    geometry = column.geometry or {}

    if not geometry:
        return errors

    geometry_type = geometry.get("geometry_type")
    srid = geometry.get("srid")
    dimensions = geometry.get("dimensions")

    if geometry_type is not None and not str(geometry_type).strip():
        errors.append(f"{prefix}: geometry_type vide.")

    if srid is not None:
        try:
            if int(srid) < 0:
                errors.append(f"{prefix}: SRID négatif ({srid}).")
        except (TypeError, ValueError):
            errors.append(f"{prefix}: SRID invalide ({srid!r}).")

    if dimensions is not None and str(dimensions).upper() not in SUPPORTED_DIMENSIONS:
        errors.append(
            f"{prefix}: dimension géométrique non prise en charge "
            f"({dimensions!r})."
        )

    if geometry.get("has_z") is True and dimensions in {"XY", "XYM"}:
        errors.append(
            f"{prefix}: has_z=True incompatible avec dimensions={dimensions}."
        )

    if geometry.get("has_m") is True and dimensions in {"XY", "XYZ"}:
        errors.append(
            f"{prefix}: has_m=True incompatible avec dimensions={dimensions}."
        )

    sql_type = column.data_type or ""
    match = re.match(
        r"^\s*geometry\s*\(\s*([^,]+)\s*,\s*(\d+)\s*\)\s*$",
        sql_type,
        re.IGNORECASE,
    )

    if match:
        sql_geometry_type = match.group(1).strip().upper()
        sql_srid = int(match.group(2))

        if geometry_type:
            normalized_type = str(geometry_type).upper()
            if normalized_type != sql_geometry_type:
                errors.append(
                    f"{prefix}: type géométrique SQL "
                    f"{sql_geometry_type} différent des métadonnées "
                    f"{normalized_type}."
                )

        if srid is not None:
            try:
                if int(srid) != sql_srid:
                    errors.append(
                        f"{prefix}: SRID SQL {sql_srid} différent "
                        f"des métadonnées {srid}."
                    )
            except (TypeError, ValueError):
                pass

        sql_has_z = sql_geometry_type.endswith("Z") or sql_geometry_type.endswith("ZM")
        sql_has_m = sql_geometry_type.endswith("M") or sql_geometry_type.endswith("ZM")

        if geometry.get("has_z") is not None and bool(geometry["has_z"]) != sql_has_z:
            errors.append(f"{prefix}: dimension Z incohérente avec le type SQL.")

        if geometry.get("has_m") is not None and bool(geometry["has_m"]) != sql_has_m:
            errors.append(f"{prefix}: dimension M incohérente avec le type SQL.")

    return errors


def validate_model(model: DDLModel) -> DDLModel:
    """Valide le modèle DDL et accumule les erreurs et avertissements."""

    errors = list(model.errors)
    warnings = list(model.warnings)

    # ---------------------------------------------------------
    # 1. Modèle général
    # ---------------------------------------------------------

    if not model.database or not model.database.strip():
        errors.append("Base de données absente.")

    if (model.storage_type or "").lower() not in SUPPORTED_TYPES:
        errors.append(
            f"Type de stockage absent ou non pris en charge : "
            f"{model.storage_type!r}."
        )

    metadata_core = getattr(model, "contract_kind", "domain") == "metadata_core"
    if not model.domains and not metadata_core:
        errors.append("Aucun contexte de domaine déclaré.")
    if metadata_core and model.domains:
        errors.append("Un modèle metadata-core ne doit pas déclarer de contexte de domaine métier.")

    domain_names = [d.domain_name for d in model.domains]

    for name, count in Counter(domain_names).items():
        if count > 1:
            errors.append(f"Contexte de domaine déclaré {count} fois : {name}.")

    for domain in model.domains:
        if not domain.domain_name:
            errors.append("Contexte de domaine sans nom.")

        if not domain.dataset_id:
            errors.append(
                f"{domain.domain_name}: identifiant dataset absent."
            )

        if not domain.database:
            errors.append(
                f"{domain.domain_name}: base de données absente."
            )

        if domain.database != model.database:
            errors.append(
                f"{domain.domain_name}: base {domain.database!r} "
                f"différente de {model.database!r}."
            )

        for schema_name, schema in (
            ("Silver", domain.silver_schema),
            ("Gold", domain.gold_schema),
            ("Metadata", domain.metadata_schema),
        ):
            if not schema or not schema.strip():
                errors.append(
                    f"{domain.domain_name}: schéma {schema_name} absent."
                )

    # ---------------------------------------------------------
    # 2. Objets physiques
    # ---------------------------------------------------------

    object_keys = [(o.schema, o.name) for o in model.objects]

    for key, count in Counter(object_keys).items():
        if count > 1:
            errors.append(
                f"Objet physique déclaré {count} fois : {key[0]}.{key[1]}."
            )

    objects_by_key = {
        (o.schema, o.name): o
        for o in model.objects
    }

    objects_by_domain = {}

    for obj in model.objects:
        objects_by_domain.setdefault(obj.domain_name, []).append(obj)

    for obj in model.objects:
        label = _label(obj)

        if not obj.schema:
            errors.append(f"{label}: schéma absent.")

        if not obj.name:
            errors.append(f"{label}: nom physique absent.")

        if obj.object_type not in SUPPORTED_OBJECT_TYPES:
            errors.append(
                f"{label}: type d'objet non pris en charge "
                f"({obj.object_type!r})."
            )

        if obj.ownership not in SUPPORTED_OWNERSHIPS:
            errors.append(
                f"{label}: ownership invalide ({obj.ownership!r})."
            )

        if obj.lifecycle not in SUPPORTED_LIFECYCLES:
            errors.append(
                f"{label}: lifecycle invalide ({obj.lifecycle!r})."
            )

        if obj.ownership == "shared" and obj.lifecycle == "external":
            if obj.generate_ddl:
                errors.append(
                    f"{label}: un objet shared/external ne doit pas "
                    "être généré par le DDL de domaine."
                )

        if obj.lifecycle == "external" and obj.generate_ddl:
            errors.append(
                f"{label}: un objet external ne doit pas produire "
                "de DDL de création."
            )

        if obj.generate_ddl and not obj.enabled:
            errors.append(
                f"{label}: generate_ddl=True alors que enabled=False."
            )

        if obj.domain_name not in domain_names and not metadata_core:
            errors.append(
                f"{label}: domaine inconnu {obj.domain_name!r}."
            )

        # -----------------------------------------------------
        # 3. Colonnes
        # -----------------------------------------------------

        column_names = [c.name for c in obj.columns]

        for name, count in Counter(column_names).items():
            if count > 1:
                errors.append(
                    f"{label}: colonne déclarée {count} fois : {name}."
                )

        column_set = set(column_names)

        for column in obj.columns:
            prefix = f"{label}.{column.name}"

            if not column.name:
                errors.append(f"{label}: nom de colonne vide.")

            if not isinstance(column.data_type, str) or not column.data_type.strip():
                errors.append(f"{prefix}: type SQL absent ou invalide.")

            if column.nullable not in (True, False, None):
                errors.append(
                    f"{prefix}: nullable non booléen "
                    f"({column.nullable!r})."
                )

            if column.max_length is not None:
                try:
                    if int(column.max_length) <= 0:
                        errors.append(
                            f"{prefix}: longueur maximale invalide "
                            f"({column.max_length!r})."
                        )
                except (TypeError, ValueError):
                    errors.append(
                        f"{prefix}: longueur maximale non numérique "
                        f"({column.max_length!r})."
                    )

            errors.extend(_geometry_errors(obj, column, prefix))

        # -----------------------------------------------------
        # 4. Contraintes
        # -----------------------------------------------------

        for name, count in Counter(
            c.name for c in obj.constraints if c.name
        ).items():
            if count > 1:
                errors.append(
                    f"{label}: nom de contrainte dupliqué : {name}."
                )

        for constraint in obj.constraints:
            prefix = (
                f"{label} contrainte "
                f"{constraint.name or constraint.kind}"
            )

            if constraint.kind not in SUPPORTED_CONSTRAINTS:
                errors.append(
                    f"{prefix}: type non pris en charge "
                    f"({constraint.kind!r})."
                )
                continue

            if constraint.kind in {
                "primary_key", "unique", "foreign_key"
            }:
                if not constraint.columns:
                    errors.append(
                        f"{prefix}: aucune colonne locale déclarée."
                    )

                for name in constraint.columns:
                    if name not in column_set:
                        errors.append(
                            f"{prefix}: colonne locale inconnue {name!r}."
                        )

            if constraint.kind == "check":
                if not (constraint.expression or "").strip():
                    errors.append(
                        f"{prefix}: expression CHECK absente."
                    )

            if constraint.kind == "foreign_key":
                if not constraint.references_table:
                    errors.append(
                        f"{prefix}: table cible absente."
                    )

                if not constraint.references_columns:
                    errors.append(
                        f"{prefix}: colonnes référencées absentes."
                    )

                if len(constraint.columns) != len(
                    constraint.references_columns
                ):
                    errors.append(
                        f"{prefix}: cardinalité locale/référencée différente."
                    )

                target_schema = (
                    constraint.references_schema or obj.schema
                )
                target_key = (
                    target_schema,
                    constraint.references_table,
                )

                target = objects_by_key.get(target_key)

                if target is not None:
                    target_columns = {
                        c.name for c in target.columns
                    }

                    for name in constraint.references_columns:
                        if name not in target_columns:
                            errors.append(
                                f"{prefix}: colonne cible inconnue "
                                f"{target_schema}."
                                f"{constraint.references_table}.{name}."
                            )

                    if tuple(constraint.references_columns) not in _candidate_keys(target):
                        errors.append(
                            f"{prefix}: les colonnes référencées "
                            "ne correspondent pas à une PK ou UNIQUE déclarée."
                        )

                else:
                    external_key = [
                        e for e in model.external_objects
                        if (e.schema, e.name) == target_key
                    ]

                    if external_key:
                        warnings.append(
                            f"{prefix}: cible externe "
                            f"{target_schema}.{constraint.references_table} "
                            "déclarée mais non vérifiable localement."
                        )
                    else:
                        errors.append(
                            f"{prefix}: cible FK inconnue "
                            f"{target_schema}.{constraint.references_table}."
                        )

        # -----------------------------------------------------
        # 5. Index
        # -----------------------------------------------------

        for name, count in Counter(
            i.name for i in obj.indexes if i.name
        ).items():
            if count > 1:
                errors.append(
                    f"{label}: nom d'index dupliqué : {name}."
                )

        for index in obj.indexes:
            prefix = f"{label} index {index.name or '<sans nom>'}"

            if not index.columns:
                errors.append(f"{prefix}: aucune colonne.")

            for name in index.columns:
                if name not in column_set:
                    errors.append(
                        f"{prefix}: colonne inconnue {name!r}."
                    )

            if index.method.lower() not in SUPPORTED_INDEX_METHODS:
                errors.append(
                    f"{prefix}: méthode non prise en charge "
                    f"({index.method!r})."
                )

            invalid_order = {
                k: v
                for k, v in index.order.items()
                if str(v).upper() not in {"ASC", "DESC"}
            }

            if invalid_order:
                errors.append(
                    f"{prefix}: ordre non pris en charge "
                    f"{invalid_order!r}."
                )

    # ---------------------------------------------------------
    # 6. Dépendances Gold
    # ---------------------------------------------------------

    for obj in model.objects:
        if obj.source_section != "gold":
            continue

        domain_objects = objects_by_domain.get(obj.domain_name, [])

        known_names = {
            candidate.logical_name
            for candidate in domain_objects
        } | {
            candidate.name
            for candidate in domain_objects
        }

        for dependency in obj.depends_on:
            if dependency not in known_names:
                errors.append(
                    f"{_label(obj)}: dépendance Gold inconnue "
                    f"{dependency!r} dans le domaine {obj.domain_name}."
                )

    # ---------------------------------------------------------
    # 7. Objets externes
    # ---------------------------------------------------------

    external_keys = [
        (e.schema, e.name)
        for e in model.external_objects
    ]

    for key, count in Counter(external_keys).items():
        if count > 1:
            errors.append(
                f"Objet externe déclaré {count} fois : "
                f"{key[0]}.{key[1]}."
            )

    for external in model.external_objects:
        if not external.schema or not external.name:
            errors.append(
                "Objet externe avec schéma ou nom absent."
            )

        if external.ownership not in SUPPORTED_OWNERSHIPS:
            errors.append(
                f"{external.schema}.{external.name}: "
                f"ownership externe invalide ({external.ownership!r})."
            )

        if external.lifecycle != "external":
            warnings.append(
                f"{external.schema}.{external.name}: "
                "objet référencé comme externe avec lifecycle différent "
                "de 'external'."
            )

        if external.generate_ddl if hasattr(external, "generate_ddl") else False:
            errors.append(
                f"{external.schema}.{external.name}: "
                "un objet externe ne doit pas être généré."
            )

    # ---------------------------------------------------------
    # 8. Relations logiques du dataset
    # ---------------------------------------------------------

    layer_index = {}

    for obj in model.objects:
        if obj.source_layer:
            layer_index.setdefault(
                (obj.domain_name, obj.source_layer), []
            ).append(obj)

    for relationship in model.logical_relationships:
        if not relationship.from_layer or not relationship.to_layer:
            errors.append(
                "Relation logique : couche source ou cible absente."
            )
            continue

        source_domains = [
            d for d in model.domains
            if (d.domain_name, relationship.from_layer) in layer_index
        ]

        target_domains = [
            d for d in model.domains
            if (d.domain_name, relationship.to_layer) in layer_index
        ]

        if not source_domains:
            errors.append(
                f"Relation logique : couche source inconnue "
                f"{relationship.from_layer!r}."
            )

        if not target_domains:
            errors.append(
                f"Relation logique : couche cible inconnue "
                f"{relationship.to_layer!r}."
            )

        if source_domains and target_domains:
            common_domains = {
                d.domain_name for d in source_domains
            } & {
                d.domain_name for d in target_domains
            }

            if not common_domains:
                errors.append(
                    f"Relation logique entre "
                    f"{relationship.from_layer} et "
                    f"{relationship.to_layer} : domaines incompatibles."
                )
            else:
                for domain_name in common_domains:
                    source_objects = layer_index[
                        (domain_name, relationship.from_layer)
                    ]
                    target_objects = layer_index[
                        (domain_name, relationship.to_layer)
                    ]

                    if relationship.from_field and not any(
                        relationship.from_field in {
                            c.name for c in o.columns
                        }
                        for o in source_objects
                    ):
                        errors.append(
                            f"Relation logique : champ source inconnu "
                            f"{relationship.from_layer}."
                            f"{relationship.from_field}."
                        )

                    if relationship.to_field and not any(
                        relationship.to_field in {
                            c.name for c in o.columns
                        }
                        for o in target_objects
                    ):
                        errors.append(
                            f"Relation logique : champ cible inconnu "
                            f"{relationship.to_layer}."
                            f"{relationship.to_field}."
                        )

    # ---------------------------------------------------------
    # 9. Séquences
    # ---------------------------------------------------------

    sequence_keys = [
        (s.schema, s.name)
        for s in model.sequences
    ]

    for key, count in Counter(sequence_keys).items():
        if count > 1:
            errors.append(
                f"Séquence explicite déclarée {count} fois : "
                f"{key[0]}.{key[1]}."
            )

    # ---------------------------------------------------------
    # 10. Consolidation
    # ---------------------------------------------------------

    model.errors = list(dict.fromkeys(errors))
    model.warnings = list(dict.fromkeys(warnings))

    return model


def validation_report(model: DDLModel) -> dict:
    """Construit un rapport synthétique de validation."""

    return {
        "valid": not model.errors,
        "errors_count": len(model.errors),
        "warnings_count": len(model.warnings),
        "objects_count": len(model.objects),
        "objects_by_section": {
            section: sum(
                obj.source_section == section
                for obj in model.objects
            )
            for section in ("silver", "gold")
        },
        "enabled_objects": sum(
            obj.enabled for obj in model.objects
        ),
        "generated_objects": sum(
            obj.generate_ddl for obj in model.objects
        ),
        "external_objects_count": len(model.external_objects),
        "logical_relationships_count": len(
            model.logical_relationships
        ),
        "errors": model.errors,
        "warnings": model.warnings,
    }
