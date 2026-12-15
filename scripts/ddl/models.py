"""Modèle intermédiaire DDL V2, indépendant des contrats métier."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class ContractBundle:
    """Couple de contrats dataset/ingestion chargé depuis les fichiers YAML."""
    dataset: dict[str, Any]
    ingestion: dict[str, Any]
    dataset_path: str | None = None
    ingestion_path: str | None = None


@dataclass
class DomainContext:
    domain_name: str
    dataset_id: str
    dataset_name: str
    database: str | None
    storage_type: str
    silver_schema: str
    gold_schema: str
    metadata_schema: str
    publication_name: str | None = None
    scope_type: str | None = None
    publication_enabled: bool = True
    publication_mode: str | None = None
    definition_version: str | None = None
    publication_definition: dict[str, Any] = field(default_factory=dict)
    target_definition: dict[str, Any] = field(default_factory=dict)

@dataclass
class Column:
    name: str
    data_type: str
    nullable: bool | None = None
    default: Any = None
    generation: Any = None
    description: str | None = None
    source_path: str | None = None
    source_type: str | None = None
    geometry: dict[str, Any] = field(default_factory=dict)
    source_definition: dict[str, Any] = field(default_factory=dict)
    semantic: dict[str, Any] = field(default_factory=dict)
    possible_values: list[Any] = field(default_factory=list)
    max_length: Any = None


@dataclass
class Constraint:
    kind: str
    columns: list[str] = field(default_factory=list)
    name: str | None = None
    expression: str | None = None
    references_schema: str | None = None
    references_table: str | None = None
    references_columns: list[str] = field(default_factory=list)
    on_delete: str | None = None
    on_update: str | None = None
    source_definition: dict[str, Any] = field(default_factory=dict)


@dataclass
class Index:
    columns: list[str]
    name: str | None = None
    method: str = "btree"
    unique: bool = False
    where: str | None = None
    order: dict[str, str] = field(default_factory=dict)
    source_definition: dict[str, Any] = field(default_factory=dict)


@dataclass
class PhysicalObject:
    schema: str
    name: str
    logical_name: str
    object_type: str
    domain_name: str
    dataset_id: str
    ownership: str = "domain"
    lifecycle: str = "managed"
    columns: list[Column] = field(default_factory=list)
    constraints: list[Constraint] = field(default_factory=list)
    indexes: list[Index] = field(default_factory=list)
    description: str | None = None
    enabled: bool = True
    generate_ddl: bool = True
    source_section: str | None = None
    source_layer: str | None = None
    loader: Any = None
    load_order: int | None = None
    depends_on: list[str] = field(default_factory=list)
    source_definition: dict[str, Any] = field(default_factory=dict)
    source_layer_definition: dict[str, Any] = field(default_factory=dict)


@dataclass
class ExternalObject:
    schema: str
    name: str
    object_type: str = "table"
    reason: str | None = None
    referenced_by: list[str] = field(default_factory=list)
    provenance: dict[str, Any] = field(default_factory=dict)
    # Un objet externe est par défaut une dépendance mutualisée non générée.
    # Ces champs alignent le contrat avec validator.py et merger.py V2.
    ownership: str = "shared"
    lifecycle: str = "external"


@dataclass
class LogicalRelationship:
    from_layer: str
    from_field: str
    to_layer: str
    to_field: str
    status: str | None = None
    source_definition: dict[str, Any] = field(default_factory=dict)


@dataclass
class Sequence:
    schema: str
    name: str
    definition: dict[str, Any] = field(default_factory=dict)


@dataclass
class SecurityProfile:
    name: str
    role: str
    enabled: bool = True
    privileges: dict[str, Any] = field(default_factory=dict)


@dataclass
class Security:
    execution_user: str = "ban_owner"
    object_owner: str = "ban_owner"
    profiles: list[SecurityProfile] = field(default_factory=list)
    default_privileges: dict[str, Any] = field(default_factory=dict)


@dataclass
class DDLModel:
    database: str | None = None
    storage_type: str | None = None
    domains: list[DomainContext] = field(default_factory=list)
    objects: list[PhysicalObject] = field(default_factory=list)
    external_objects: list[ExternalObject] = field(default_factory=list)
    logical_relationships: list[LogicalRelationship] = field(default_factory=list)
    sequences: list[Sequence] = field(default_factory=list)
    security: Security = field(default_factory=Security)
    source_paths: list[str | None] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    policies: dict[str, Any] = field(default_factory=dict)
    contract_kind: str = "domain"

    def object_index(self) -> dict[tuple[str, str], PhysicalObject]:
        return {(obj.schema, obj.name): obj for obj in self.objects}

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
