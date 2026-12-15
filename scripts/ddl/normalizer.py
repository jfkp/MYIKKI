"""Projection des contrats V2 dataset/ingestion vers le modèle intermédiaire DDL."""
from __future__ import annotations

from copy import deepcopy
import re
from typing import Any, Iterable

from .models import (
    DDLModel,
    DomainContext,
    PhysicalObject,
    Column,
    Constraint,
    Index,
    ExternalObject,
    LogicalRelationship,
    Security,
    SecurityProfile,
)

from .contracts.loader import ContractBundle


class NormalizationError(ValueError):
    """Contrat V2 valide syntaxiquement mais impossible à projeter en DDL."""


_GEOMETRY_RE = re.compile(r"^geometry\s*\(\s*([^,]+)\s*,\s*(\d+)\s*\)$", re.I)
_GEOMETRY_SUFFIX_RE = re.compile(r"^(.*?)(ZM|Z|M)?$", re.I)


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def _require_mapping(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise NormalizationError(f"{label}: un mapping est attendu")
    return value


def _geometry_from_type(sql_type: str, layer_geometry: dict[str, Any] | None = None) -> dict[str, Any]:
    """Combine le type PostGIS de l'ingestion et les métadonnées dataset.

    Le type SQL reste la référence pour le DDL. Les dimensions/indicateurs Z/M
    du dataset sont conservés comme métadonnées descriptives et contrôlables.
    """
    match = _GEOMETRY_RE.match(sql_type.strip())
    if not match:
        return {}

    typed_name = match.group(1).strip().upper()
    suffix_match = _GEOMETRY_SUFFIX_RE.match(typed_name)
    base_type = suffix_match.group(1) if suffix_match else typed_name
    suffix = (suffix_match.group(2) or "").upper() if suffix_match else ""
    layer = deepcopy(layer_geometry or {})

    dimensions = layer.get("dimensions")
    has_z = layer.get("has_z")
    has_m = layer.get("has_m")
    if dimensions is None:
        dimensions = {"": "XY", "Z": "XYZ", "M": "XYM", "ZM": "XYZM"}.get(suffix)
    if has_z is None and suffix:
        has_z = "Z" in suffix
    if has_m is None and suffix:
        has_m = "M" in suffix

    crs = layer.get("crs")
    dataset_srid = None
    if isinstance(crs, str):
        crs_match = re.search(r"(\d+)\s*$", crs)
        if crs_match:
            dataset_srid = int(crs_match.group(1))

    return {
        "geometry_type": base_type,
        "srid": int(match.group(2)),
        "sql_type": sql_type,
        "dimensions": dimensions,
        "has_z": has_z,
        "has_m": has_m,
        "dataset_geometry_type": layer.get("type"),
        "dataset_crs": crs,
        "dataset_srid": dataset_srid,
        "dimension_source": "dataset" if layer else "sql_type",
    }


def _source_property_name(source_path: Any) -> str | None:
    if not isinstance(source_path, str):
        return None
    path = source_path.strip()
    if path.startswith("properties."):
        return path.split(".", 1)[1]
    return None


def _column_semantics(layer_def: dict[str, Any], source_path: Any, column_name: str) -> dict[str, Any]:
    properties = layer_def.get("properties") or {}
    prop_name = _source_property_name(source_path)
    candidates = [prop_name, column_name]
    for candidate in candidates:
        if candidate and candidate in properties and isinstance(properties[candidate], dict):
            return deepcopy(properties[candidate])
    return {}


def _columns(raw: dict[str, Any], layer_def: dict[str, Any] | None = None) -> list[Column]:
    result: list[Column] = []
    layer_def = layer_def or {}
    layer_geometry = layer_def.get("geometry") or {}
    for name, spec in (raw.get("columns") or {}).items():
        if not isinstance(spec, dict) or not spec.get("type"):
            raise NormalizationError(f"Colonne {name}: définition ou type manquant")
        source_path = spec.get("source")
        semantic = _column_semantics(layer_def, source_path, str(name))
        semantic_block = semantic.get("semantic") if isinstance(semantic.get("semantic"), dict) else {}
        geom = _geometry_from_type(str(spec["type"]), layer_geometry if str(name).lower() in {"geom", "geometrie", "geometry"} or str(source_path).lower() == "geometry" else None)
        # Les colonnes géométriques peuvent être nommées autrement : le type SQL prévaut.
        if not geom:
            geom = _geometry_from_type(str(spec["type"]), layer_geometry if str(spec["type"]).lower().startswith("geometry") else None)
        result.append(Column(
            name=str(name),
            data_type=str(spec["type"]),
            nullable=spec.get("nullable"),
            default=deepcopy(spec.get("default")),
            generation=deepcopy(spec.get("generation")),
            description=spec.get("description") or semantic_block.get("definition"),
            source_path=source_path,
            source_type=spec.get("source_type") or semantic.get("source_type"),
            geometry=geom,
            source_definition=deepcopy(spec),
            semantic=deepcopy(semantic_block),
            possible_values=deepcopy(semantic_block.get("possible_values", semantic.get("possible_values", []))),
            max_length=semantic_block.get("max_length", semantic.get("source_length")),
        ))
    return result


def _constraints(raw: dict[str, Any]) -> list[Constraint]:
    out: list[Constraint] = []
    cfg = raw.get("constraints") or {}
    if not isinstance(cfg, dict):
        raise NormalizationError("constraints doit être un mapping")

    for group in _as_list(cfg.get("primary_key")):
        cols = [group] if isinstance(group, str) else list(group or [])
        if cols:
            out.append(Constraint("primary_key", cols, source_definition={"primary_key": deepcopy(group)}))

    for group in _as_list(cfg.get("unique")):
        if isinstance(group, dict):
            cols = list(group.get("columns") or [])
            name, src = group.get("name"), group
        else:
            cols = [group] if isinstance(group, str) else list(group or [])
            name, src = None, {"unique": deepcopy(group)}
        if cols:
            out.append(Constraint("unique", cols, name=name, source_definition=deepcopy(src)))

    for check in _as_list(cfg.get("checks")):
        if isinstance(check, str):
            out.append(Constraint("check", expression=check, source_definition={"expression": check}))
        elif isinstance(check, dict) and check.get("expression"):
            out.append(Constraint("check", name=check.get("name"), expression=check["expression"], source_definition=deepcopy(check)))
        else:
            raise NormalizationError(f"CHECK non interprétable: {check!r}")

    for fk in _as_list(cfg.get("foreign_keys")):
        if not isinstance(fk, dict):
            raise NormalizationError(f"FK non interprétable: {fk!r}")
        cols = fk.get("columns") or []
        refs = fk.get("references") or {}
        refcols = refs.get("columns") or ([refs["column"]] if refs.get("column") else [])
        if not cols or not refs.get("table") or not refcols:
            raise NormalizationError(f"FK incomplète: {fk!r}")
        out.append(Constraint(
            "foreign_key", list(cols), fk.get("name"), references_schema=refs.get("schema"),
            references_table=refs["table"], references_columns=list(refcols),
            on_delete=fk.get("on_delete"), on_update=fk.get("on_update"), source_definition=deepcopy(fk),
        ))

    # Contraintes inline explicitement déclarées dans les colonnes d'ingestion.
    for col, spec in (raw.get("columns") or {}).items():
        if not isinstance(spec, dict):
            continue
        if spec.get("primary_key") is True:
            out.append(Constraint("primary_key", [str(col)], source_definition={"column": col}))
        fk = spec.get("foreign_key")
        if fk:
            if not isinstance(fk, dict) or not fk.get("table"):
                raise NormalizationError(f"FK inline invalide pour {col}: {fk!r}")
            refcols = [fk["column"]] if fk.get("column") else []
            if not refcols:
                raise NormalizationError(f"FK inline sans colonne cible pour {col}")
            out.append(Constraint(
                "foreign_key", [str(col)], references_schema=fk.get("schema"),
                references_table=fk["table"], references_columns=refcols,
                on_delete=fk.get("on_delete"), on_update=fk.get("on_update"), source_definition=deepcopy(fk),
            ))

    dedup: list[Constraint] = []
    seen = set()
    for constraint in out:
        key = (constraint.kind, tuple(constraint.columns), constraint.name, constraint.expression,
               constraint.references_schema, constraint.references_table, tuple(constraint.references_columns),
               constraint.on_delete, constraint.on_update)
        if key not in seen:
            seen.add(key)
            dedup.append(constraint)
    return dedup


def _indexes(raw: dict[str, Any]) -> list[Index]:
    out: list[Index] = []
    for item in _as_list(raw.get("indexes")):
        if not isinstance(item, dict):
            raise NormalizationError(f"Index non interprétable: {item!r}")
        cols = item.get("columns") or item.get("column")
        if isinstance(cols, str):
            cols = [cols]
        if not cols:
            raise NormalizationError(f"Index sans colonne: {item!r}")
        out.append(Index(list(cols), item.get("name"), str(item.get("method", item.get("type", "btree"))).lower(),
                         bool(item.get("unique", False)), item.get("where"), deepcopy(item.get("order") or {}), deepcopy(item)))
    return out


def _normalize_relationships(bundle: ContractBundle, model: DDLModel) -> None:
    relationships = bundle.dataset.get("relationships") or {}
    references = relationships.get("references", []) if isinstance(relationships, dict) else []
    for rel in _as_list(references):
        if not isinstance(rel, dict):
            model.errors.append(f"Relation logique non interprétable: {rel!r}")
            continue
        model.logical_relationships.append(LogicalRelationship(
            str(rel.get("from_layer", "")), str(rel.get("from_field", "")),
            str(rel.get("to_layer", "")), str(rel.get("to_field", "")),
            rel.get("status"), deepcopy(rel),
        ))


def _metadata_external_objects(ing: dict[str, Any], ctx: DomainContext, model: DDLModel) -> None:
    metadata = ing.get("metadata") or {}
    metadata_schema = str(metadata.get("schema") or ctx.metadata_schema)
    shared: set[tuple[str, str]] = set()

    execution_table = metadata.get("ingestion_execution_table")
    if execution_table:
        shared.add((metadata_schema, str(execution_table).split(".")[-1]))

    for value in (metadata.get("snapshot_tables") or {}).values():
        if not isinstance(value, str) or not value.strip():
            continue
        parts = value.split(".", 1)
        shared.add((parts[0], parts[1]) if len(parts) == 2 else (metadata_schema, parts[0]))

    refs: dict[tuple[str, str], set[str]] = {}
    known = {(obj.schema, obj.name) for obj in model.objects}
    for obj in model.objects:
        for constraint in obj.constraints:
            if constraint.kind != "foreign_key" or not constraint.references_table:
                continue
            schema = constraint.references_schema or obj.schema
            key = (schema, constraint.references_table)
            if key in shared:
                refs.setdefault(key, set()).add(f"{obj.schema}.{obj.name}")
            elif key not in known:
                refs.setdefault(key, set()).add(f"{obj.schema}.{obj.name}")

    for key in shared:
        refs.setdefault(key, set())

    model.external_objects = [
        ExternalObject(
            schema, name,
            reason=("Objet technique mutualisé géré par le générateur metadata-core" if (schema, name) in shared
                    else "Cible de clé étrangère non déclarée dans ce bundle"),
            referenced_by=sorted(sources),
            provenance={"ownership": metadata.get("ownership"), "dataset_id": ctx.dataset_id,
                        "classification": "shared_metadata" if (schema, name) in shared else "unresolved_external_fk"},
        )
        for (schema, name), sources in sorted(refs.items())
    ]


def _validate_required(
    bundle: ContractBundle,
    dataset: dict[str, Any],
    ingestion: dict[str, Any],
    target: dict[str, Any],
) -> None:
    missing = []

    if not dataset.get("id"):
        missing.append("dataset.id")

    database_cfg = target.get("database")
    if not isinstance(database_cfg, dict):
        raise NormalizationError(
            "target.database doit être un mapping contenant au minimum 'type'"
        )

    if not database_cfg.get("type"):
        missing.append("target.database.type")

    for key in ("silver_schema", "gold_schema", "metadata_schema"):
        if not target.get(key):
            missing.append(f"target.{key}")

    if not ((target.get("domain") or {}).get("name") or dataset.get("domain")):
        missing.append("target.domain.name / dataset.domain")

    if missing:
        raise NormalizationError(
            "Paramètres obligatoires absents : " + ", ".join(missing)
        )

    if not isinstance(ingestion.get("silver", {}).get("tables", {}), dict):
        raise NormalizationError("ingestion.silver.tables doit être un mapping")

    if not isinstance(ingestion.get("gold", {}).get("objects", {}), dict):
        raise NormalizationError("ingestion.gold.objects doit être un mapping")

    
def _application_security(domains: list[DomainContext]) -> Security:
    """Politique applicative PostgreSQL commune aux domaines."""

    dml_privileges = ["SELECT", "INSERT", "UPDATE", "DELETE"]
    sequence_privileges = ["USAGE", "SELECT"]

    schemas = set()

    for domain in domains:
        schemas.update({
            domain.silver_schema,
            domain.gold_schema,
            domain.metadata_schema,
        })

    schema_privileges = {
        schema: {
            "schema": ["USAGE"],
            "tables": list(dml_privileges),
            "sequences": list(sequence_privileges),
            "default_tables": list(dml_privileges),
            "default_sequences": list(sequence_privileges),
        }
        for schema in sorted(s for s in schemas if s)
    }

    return Security(
        execution_user="ban_owner",
        object_owner="ban_owner",
        profiles=[
            SecurityProfile(
                name="application",
                role="ban_app",
                enabled=True,
                privileges={
                    "schemas": schema_privileges,
                },
            )
        ],
        default_privileges={
            "owner": "ban_owner",
            "role": "ban_app",
            "tables": list(dml_privileges),
            "sequences": list(sequence_privileges),
            "activation": "commented_until_owner_role_exists",
        },
    )

def normalize_bundle(bundle: ContractBundle) -> DDLModel:
    """Normalise un couple dataset.yaml / ingestion.yaml V2 en DDLModel."""
    dataset_doc = _require_mapping(bundle.dataset, "dataset.yaml")
    ingestion = _require_mapping(bundle.ingestion, "ingestion.yaml")
    dataset = _require_mapping(dataset_doc.get("dataset"), "dataset.dataset")
    target = _require_mapping(ingestion.get("target"), "ingestion.target")
    _validate_required(bundle, dataset, ingestion, target)

    database_cfg = _require_mapping(
    target.get("database"),
    "target.database",
    )

    domain_cfg = target.get("domain") or {}
    dataset_id = str(dataset["id"])
    domain_name = str(domain_cfg.get("name") or dataset.get("domain"))
    storage_type = str(database_cfg.get("type") or "").strip()
    database_name = str(database_cfg.get("name") or "").strip() or None

    model = DDLModel(database_name, storage_type, source_paths=[bundle.dataset_path, bundle.ingestion_path])
    if storage_type.lower() != "postgresql":
        model.errors.append(f"Type de stockage non pris en charge: {storage_type}")

    publication = ingestion.get("publication") or {}
    snapshot_cfg = publication.get("snapshot") or {}
    ctx = DomainContext(
        domain_name, dataset_id, str(dataset.get("name") or dataset_id), database_name, storage_type,
        str(target["silver_schema"]), str(target["gold_schema"]), str(target["metadata_schema"]),
        domain_cfg.get("publication_name"), domain_cfg.get("scope_type"),
        bool(publication.get("enabled", True)), publication.get("mode"),
        snapshot_cfg.get("definition_version"),
    )
    # Conserver la définition complète de publication et du ciblage, sans la projeter en SQL ici.
    ctx.publication_definition = deepcopy(publication)
    ctx.target_definition = deepcopy(target)
    model.domains.append(ctx)
    model.security = _application_security(model.domains)

    layers = dataset.get("layers") or {}
    for section, entries in (("silver", (ingestion.get("silver") or {}).get("tables", {})),
                             ("gold", (ingestion.get("gold") or {}).get("objects", {}))):
        for logical_name, raw in entries.items():
            if not isinstance(raw, dict):
                model.errors.append(f"{section}.{logical_name}: définition objet invalide")
                continue
            source_layer = raw.get("source_layer") or logical_name
            layer_def = layers.get(source_layer) or {}
            if source_layer not in layers:
                model.warnings.append(f"{section}.{logical_name}: couche source '{source_layer}' absente du dataset")
            enabled = True if section == "silver" else bool(raw.get("enabled", False))
            _append_object(model, ctx, section, logical_name, raw, enabled, layer_def)

    _normalize_relationships(bundle, model)
    _metadata_external_objects(ingestion, ctx, model)
    return model


def _append_object(model: DDLModel, ctx: DomainContext, section: str, logical_name: str,
                   raw: dict[str, Any], enabled: bool, layer_def: dict[str, Any] | None = None) -> None:
    schema = ctx.silver_schema if section == "silver" else ctx.gold_schema
    name = str(raw.get("table") or logical_name)
    try:
        obj = PhysicalObject(
            schema, name, str(logical_name), "table", ctx.domain_name, ctx.dataset_id,
            ownership="domain", lifecycle="managed",
            columns=_columns(raw, layer_def), constraints=_constraints(raw), indexes=_indexes(raw),
            description=raw.get("description"), enabled=enabled,
            generate_ddl=(section == "silver" or enabled),
            source_section=section, source_layer=raw.get("source_layer"), loader=raw.get("loader"),
            load_order=raw.get("load_order"), depends_on=list(raw.get("depends_on") or []),
            source_definition=deepcopy(raw), source_layer_definition=deepcopy(layer_def or {}),
        )
        model.objects.append(obj)
    except (NormalizationError, TypeError, ValueError) as exc:
        model.errors.append(f"{schema}.{name}: {exc}")


def normalize_metadata_core(
    contract: dict[str, Any],
    source_path: str | None = None,
) -> DDLModel:
    """Projette un contrat technique metadata-core autonome vers DDLModel."""
    from .models import DDLModel, PhysicalObject
    from .normalizer import _columns, _constraints, _indexes

    document = contract.get("document", contract)
    target = document.get("target") or {}

    database_cfg = _require_mapping(
        target.get("database"),
        "metadata-core.target.database",
    )

    database_name = str(database_cfg.get("name") or "").strip() or None
    storage_type = str(database_cfg.get("type") or "").strip()
    schema = str(document.get("schema") or "meta")

    model = DDLModel(
        contract_kind="metadata_core",
        database=database_name,
        storage_type=storage_type,
        source_paths=[source_path or contract.get("path")],
    )

    if storage_type.lower() != "postgresql":
        model.errors.append(
            f"Type de stockage non pris en charge: {storage_type}"
        )

    if schema != "meta":
        model.errors.append(
            f"metadata-core: le schéma attendu est 'meta', reçu {schema!r}"
        )

    for logical_name, raw in (document.get("objects") or {}).items():
        if not isinstance(raw, dict):
            model.errors.append(
                f"meta.{logical_name}: définition objet invalide"
            )
            continue

        name = str(raw.get("table") or logical_name)

        try:
            cols = _columns(raw)
            constraints = _constraints(raw)
            indexes = _indexes(raw)

            if not cols:
                raise NormalizationError("aucune colonne déclarée")

            obj = PhysicalObject(
                schema=schema,
                name=name,
                logical_name=str(logical_name),
                object_type="table",
                domain_name="metadata_core",
                dataset_id=str(
                    (document.get("contract") or {}).get("name")
                    or "metadata-core"
                ),
                ownership="shared",
                lifecycle="managed",
                columns=cols,
                constraints=constraints,
                indexes=indexes,
                description=raw.get("description"),
                enabled=bool(raw.get("enabled", True)),
                generate_ddl=bool(raw.get("generate_ddl", True)),
                source_section="metadata",
                source_definition=deepcopy(raw),
            )

            model.objects.append(obj)

        except (NormalizationError, TypeError, ValueError) as exc:
            model.errors.append(f"meta.{name}: {exc}")

    # Politique de sécurité alignée sur les contrats domaine V2.
    dml = ["SELECT", "INSERT", "UPDATE", "DELETE"]
    seq = ["USAGE", "SELECT"]

    schema_privileges = {
        item: {
            "schema": ["USAGE"],
            "tables": list(dml),
            "sequences": list(seq),
            "default_tables": list(dml),
            "default_sequences": list(seq),
        }
        for item in ("gold", "meta", "silver")
    }

    model.security = Security(
        execution_user="ban_owner",
        object_owner="ban_owner",
        profiles=[
            SecurityProfile(
                name="application",
                role="ban_app",
                enabled=True,
                privileges={"schemas": schema_privileges},
            )
        ],
        default_privileges={
            "owner": "ban_owner",
            "role": "ban_app",
            "tables": list(dml),
            "sequences": list(seq),
            "activation": "commented_until_owner_role_exists",
        },
    )

    if not model.objects:
        model.errors.append(
            "metadata-core: aucun objet physique normalisé"
        )

    return model