from __future__ import annotations

import re
from typing import Any, Mapping


_DEPARTMENT_PATTERN = re.compile(
    r"^(?:0[1-9]|1[0-9]|2[1-9]|[3-8][0-9]|9[0-5]|2A|2B|97[1-6])$"
)


def normalize_department_code(value: Any) -> str:
    if isinstance(value, bool):
        raise ValueError(f"Code départemental invalide : {value!r}.")
    code = str(value).strip().upper()
    if code.isdigit() and len(code) == 1:
        code = code.zfill(2)
    if not _DEPARTMENT_PATTERN.fullmatch(code):
        raise ValueError(f"Code départemental invalide : {value!r}.")
    return code


def resolve_department_codes(
    configured_codes: Any,
    requested_codes: list[str] | None = None,
) -> list[str]:
    """Valide une liste de départements et permet seulement de la restreindre."""
    if not isinstance(configured_codes, list) or not configured_codes:
        raise ValueError("Une liste explicite non vide de départements est obligatoire.")
    configured = [normalize_department_code(value) for value in configured_codes]
    if len(configured) != len(set(configured)):
        raise ValueError("La liste des départements contient des doublons après normalisation.")
    if requested_codes is None:
        return configured
    if not requested_codes:
        raise ValueError("La liste des départements demandés ne peut pas être vide.")
    requested = [normalize_department_code(value) for value in requested_codes]
    if len(requested) != len(set(requested)):
        raise ValueError("La liste des départements demandés contient des doublons.")
    unknown = sorted(set(requested) - set(configured))
    if unknown:
        raise ValueError(
            f"Départements demandés absents du contrat Acquisition : {unknown}. "
            f"Départements configurés : {configured}."
        )
    return requested


def resolve_acquisition_scope(
    scope_config: Mapping[str, Any],
    requested_codes: list[str] | None = None,
) -> tuple[str, list[str]]:
    """Résout la portée de la demande et ses unités départementales.

    National représente actuellement une liste explicite de départements.
    Les ressources physiques restent acquises département par département.
    Une surcharge CLI de codes transforme la demande en sélection départementale.
    """
    scope_type = str(scope_config.get("type", "")).strip().lower()
    if scope_type not in {"department", "national"}:
        raise ValueError(f"Type de périmètre non supporté : {scope_type!r}.")
    codes = resolve_department_codes(scope_config.get("codes"), requested_codes)
    if requested_codes is not None:
        scope_type = "department"
    return scope_type, codes


def expand_scope_to_department_units(codes: list[str]) -> list[dict[str, str]]:
    """Construit les unités physiques d'acquisition/ingestion départementales."""
    return [
        {"country_code": "FR", "scope_type": "department", "scope_code": code}
        for code in codes
    ]
