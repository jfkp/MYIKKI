"""Chemins centralisés du projet et résolution des configurations par domaine.

Ce module ne charge pas les YAML et ne dépend d'aucun contrat métier.
Il fournit uniquement les chemins absolus vers les ressources du projet.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


# scripts/common/paths.py -> racine du dépôt
PROJECT_ROOT = Path(__file__).resolve().parents[2]

CONFIG_DIR = PROJECT_ROOT / "config"
DATA_DIR = PROJECT_ROOT / "data"
ENV_FILE = PROJECT_ROOT / ".env"


@dataclass(frozen=True, slots=True)
class DomainConfigPaths:
    """Chemins des trois fichiers de configuration d'un domaine."""

    domain: str
    dataset_path: Path
    acquisition_path: Path
    ingestion_path: Path

    def as_kwargs(self) -> dict[str, Path]:
        """Retourne les chemins au format attendu par ConfigBundle.load()."""
        return {
            "dataset_path": self.dataset_path,
            "acquisition_path": self.acquisition_path,
            "ingestion_path": self.ingestion_path,
        }


def get_domain_config_paths(domain: str) -> DomainConfigPaths:
    """Résout les trois YAML d'un domaine connu.

    Les noms de domaine sont les noms de répertoires sous config/.
    La résolution est indépendante du répertoire courant d'exécution.
    """
    if not isinstance(domain, str) or not domain.strip():
        raise ValueError("Le domaine doit être une chaîne non vide.")

    normalized_domain = domain.strip().lower()
    supported_domains = {"ban", "cadastre", "bdtopo"}

    if normalized_domain not in supported_domains:
        supported = ", ".join(sorted(supported_domains))
        raise ValueError(
            f"Domaine de configuration inconnu : {domain!r}. "
            f"Domaines supportés : {supported}."
        )

    domain_dir = CONFIG_DIR / normalized_domain
    return DomainConfigPaths(
        domain=normalized_domain,
        dataset_path=domain_dir / "dataset.yaml",
        acquisition_path=domain_dir / "acquisition.yaml",
        ingestion_path=domain_dir / "ingestion.yaml",
    )


# Constantes explicites conservées pour les scripts existants.
BAN_CONFIG_DIR = CONFIG_DIR / "ban"
BAN_DATASET_CONFIG = BAN_CONFIG_DIR / "dataset.yaml"
BAN_ACQUISITION_CONFIG = BAN_CONFIG_DIR / "acquisition.yaml"
BAN_INGESTION_CONFIG = BAN_CONFIG_DIR / "ingestion.yaml"

CADASTRE_CONFIG_DIR = CONFIG_DIR / "cadastre"
CADASTRE_DATASET_CONFIG = CADASTRE_CONFIG_DIR / "dataset.yaml"
CADASTRE_ACQUISITION_CONFIG = CADASTRE_CONFIG_DIR / "acquisition.yaml"
CADASTRE_INGESTION_CONFIG = CADASTRE_CONFIG_DIR / "ingestion.yaml"

BDTOPO_CONFIG_DIR = CONFIG_DIR / "bdtopo"
BDTOPO_DATASET_CONFIG = BDTOPO_CONFIG_DIR / "dataset.yaml"
BDTOPO_ACQUISITION_CONFIG = BDTOPO_CONFIG_DIR / "acquisition.yaml"
BDTOPO_INGESTION_CONFIG = BDTOPO_CONFIG_DIR / "ingestion.yaml"


# Alias historique : les anciens scripts BAN qui attendent le modèle
# d'ingestion continuent de fonctionner. Les nouveaux scripts doivent
# utiliser BAN_INGESTION_CONFIG ou le résolveur générique.
BAN_CONFIG_FILE = BAN_INGESTION_CONFIG
