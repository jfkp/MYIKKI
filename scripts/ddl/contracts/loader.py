"""Chargement d'une paire dataset.yaml / ingestion.yaml V2."""
from pathlib import Path
from typing import Any
import yaml
from ..models import ContractBundle

class ContractLoadError(ValueError):
    pass

def _read(path: str | Path) -> dict[str, Any]:
    p = Path(path)
    try:
        value = yaml.safe_load(p.read_text(encoding='utf-8'))
    except Exception as exc:
        raise ContractLoadError(f"Lecture YAML impossible ({p}): {exc}") from exc
    if not isinstance(value, dict):
        raise ContractLoadError(f"{p}: la racine doit être un mapping YAML")
    return value

def load_bundle(dataset_path: str | Path, ingestion_path: str | Path) -> ContractBundle:
    ds_path, ing_path = Path(dataset_path), Path(ingestion_path)
    dataset_doc, ingestion_doc = _read(ds_path), _read(ing_path)
    dataset = dataset_doc.get('dataset')
    if not isinstance(dataset, dict):
        raise ContractLoadError(f"{ds_path}: section dataset absente")
    dataset_id = dataset.get('id')
    dataset_ref = ingestion_doc.get('dataset_ref')
    if not dataset_id or dataset_ref != dataset_id:
        raise ContractLoadError(f"Incohérence dataset_ref: ingestion={dataset_ref!r}, dataset.id={dataset_id!r}")
    if not isinstance(ingestion_doc.get('target'), dict):
        raise ContractLoadError(f"{ing_path}: section target absente")
    return ContractBundle(dataset_doc, ingestion_doc, str(ds_path), str(ing_path))
