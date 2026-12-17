
"""Modèles internes normalisés du moteur Gold.

Ces modèles sont indépendants des formats YAML des domaines.
Leur construction et leur validation seront assurées par config.py.

Les mappings raw/extensions permettent de conserver les propriétés
spécifiques à un domaine sans introduire de dépendance dans le moteur.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping


# ---------------------------------------------------------------------------
# Types communs
# ---------------------------------------------------------------------------

ConfigMapping = Mapping[str, Any]


# ---------------------------------------------------------------------------
# Contrat et domaine
# ---------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class ContractConfig:
    name: str
    version: str
    source_contract_version: str | None = None
    loader_generation: str | None = None
    definition_version: str | None = None
    raw: ConfigMapping = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class DomainConfig:
    name: str
    publication_name: str
    scope: ConfigMapping = field(default_factory=dict)
    raw: ConfigMapping = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Stockage et métadonnées
# ---------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class StorageConfig:
    database: ConfigMapping = field(default_factory=dict)
    schemas: ConfigMapping = field(default_factory=dict)
    metadata_tables: ConfigMapping = field(default_factory=dict)
    raw: ConfigMapping = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Résolution des sources
# ---------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class SourcesConfig:
    provider: str
    resolution: ConfigMapping = field(default_factory=dict)
    raw: ConfigMapping = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Déclarations des objets Gold
# ---------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class GoldObjectConfig:
    name: str

    enabled: bool = True
    required: bool = True

    load_order: int | None = None
    depends_on: tuple[str, ...] = ()

    loader_type: str | None = None

    source: ConfigMapping = field(default_factory=dict)
    target: ConfigMapping = field(default_factory=dict)
    columns: ConfigMapping = field(default_factory=dict)

    business_key: tuple[str, ...] = ()

    transformations: tuple[str, ...] = ()

    geometry: ConfigMapping = field(default_factory=dict)
    quality: ConfigMapping = field(default_factory=dict)

    extensions: ConfigMapping = field(default_factory=dict)

    raw: ConfigMapping = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Transformations
# ---------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class TransformationConfig:
    definitions: ConfigMapping = field(default_factory=dict)
    geometry_policy: ConfigMapping = field(default_factory=dict)
    raw: ConfigMapping = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Qualité
# ---------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class QualityConfig:
    global_rules: ConfigMapping = field(default_factory=dict)
    object_rules: ConfigMapping = field(default_factory=dict)
    rejection_policy: ConfigMapping = field(default_factory=dict)
    checks: tuple[ConfigMapping, ...] = ()
    raw: ConfigMapping = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Publication et snapshots
# ---------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class PublicationConfig:
    enabled: bool = True
    snapshot: ConfigMapping = field(default_factory=dict)
    readiness_policy: ConfigMapping = field(default_factory=dict)
    raw: ConfigMapping = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Configuration Gold normalisée
# ---------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class GoldConfig:
    contract: ContractConfig
    domain: DomainConfig
    storage: StorageConfig
    sources: SourcesConfig

    objects: Mapping[str, GoldObjectConfig]

    transformations: TransformationConfig
    quality: QualityConfig
    publication: PublicationConfig

    raw: ConfigMapping = field(default_factory=dict)

    def get_object(self, name: str) -> GoldObjectConfig:
        """Retourne un objet Gold par son identifiant."""
        try:
            return self.objects[name]
        except KeyError as exc:
            raise KeyError(
                f"Objet Gold inconnu dans la configuration : {name!r}."
            ) from exc

    @property
    def enabled_objects(self) -> dict[str, GoldObjectConfig]:
        """Retourne les objets Gold activés."""
        return {
            name: config
            for name, config in self.objects.items()
            if config.enabled
        }

    @property
    def required_objects(self) -> dict[str, GoldObjectConfig]:
        """Retourne les objets Gold obligatoires et activés."""
        return {
            name: config
            for name, config in self.objects.items()
            if config.enabled and config.required
        }
