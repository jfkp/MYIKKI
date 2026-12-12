"""Façade de compatibilité Cadastre pour le module commun de métadonnées.

À conserver pendant la migration des appels historiques. Le nouveau code doit
importer directement depuis scripts.common.metadata et utiliser les dimensions
génériques resource_name/country_code/scope_type/scope_code.
"""
from __future__ import annotations

from datetime import date
from typing import Any
from uuid import UUID

from scripts.common import metadata as _common

# Fonctions dont les signatures sont déjà génériques.
create_acquisition = _common.create_acquisition
complete_acquisition = _common.complete_acquisition
register_content_object = _common.register_content_object
register_dataset_version = _common.register_dataset_version
register_acquisition_dataset = _common.register_acquisition_dataset
get_dataset_load_status = _common.get_dataset_load_status
claim_dataset_execution = _common.claim_dataset_execution
create_execution = _common.create_execution
complete_execution = _common.complete_execution
fail_execution = _common.fail_execution


def _resolve_cadastre_scope(
    department_code: str | None,
    layer_name: str | None,
    resource_name: str | None,
    country_code: str,
    scope_type: str,
    scope_code: str | None,
) -> tuple[str, str, str, str]:
    resource = resource_name or layer_name
    code = scope_code or department_code
    if not resource or not code:
        raise ValueError("layer_name/resource_name et department_code/scope_code sont obligatoires")
    return resource, country_code, scope_type, code


def find_reusable_dataset(
    source_name: str,
    department_code: str | None = None,
    layer_name: str | None = None,
    vintage: str | date | None = None,
    file_format: str | None = None,
    *,
    resource_name: str | None = None,
    country_code: str = "FR",
    scope_type: str = "department",
    scope_code: str | None = None,
) -> dict[str, Any] | None:
    resource, country, scope, code = _resolve_cadastre_scope(
        department_code, layer_name, resource_name, country_code, scope_type, scope_code
    )
    if vintage is None or file_format is None:
        raise ValueError("vintage et file_format sont obligatoires")
    result = _common.find_reusable_dataset(
        source_name=source_name,
        vintage=vintage,
        file_format=file_format,
        resource_name=resource,
        country_code=country,
        scope_type=scope,
        scope_code=code,
    )
    if result is not None:
        result["department_code"] = result["scope_code"]
        result["layer_name"] = result["resource_name"]
    return result


def get_acquired_dataset(
    acquisition_id: UUID,
    department_code: str | None = None,
    layer_name: str | None = None,
    *,
    resource_name: str | None = None,
    country_code: str = "FR",
    scope_type: str = "department",
    scope_code: str | None = None,
) -> dict[str, Any]:
    resource, country, scope, code = _resolve_cadastre_scope(
        department_code, layer_name, resource_name, country_code, scope_type, scope_code
    )
    result = _common.get_acquired_dataset(
        acquisition_id,
        resource_name=resource,
        country_code=country,
        scope_type=scope,
        scope_code=code,
    )
    result["department_code"] = result["scope_code"]
    result["layer_name"] = result["resource_name"]
    return result


def detect_datasets_to_load(
    source_name: str = "cadastre_etalab",
    *,
    country_code: str | None = None,
    scope_type: str | None = None,
    scope_code: str | None = None,
    resource_name: str | None = None,
) -> list[dict[str, Any]]:
    results = _common.detect_datasets_to_load(
        source_name,
        country_code=country_code,
        scope_type=scope_type,
        scope_code=scope_code,
        resource_name=resource_name,
    )
    for result in results:
        result["department_code"] = result["scope_code"]
        result["layer_name"] = result["resource_name"]
    return results
