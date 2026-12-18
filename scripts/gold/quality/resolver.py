
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from scripts.gold.models import GoldConfig, GoldObjectConfig

from .models import QualityRule, QualitySeverity


SUPPORTED_CHECKS = frozenset(
    {
        "not_null",
        "unique",
        "row_count",
        "foreign_key",
        "geometry_valid",
        "geometry_not_empty",
        "geometry_srid",
    }
)


class QualityConfigError(ValueError):
    """Raised when a quality rule configuration is invalid."""


_COMMON_KEYS = {
    "name",
    "object",
    "type",
    "columns",
    "column",
    "severity",
    "enabled",
    "description",
}

_ALLOWED_KEYS = {
    "not_null": _COMMON_KEYS,
    "unique": _COMMON_KEYS,
    "row_count": _COMMON_KEYS | {"min_rows", "max_rows"},
    "foreign_key": _COMMON_KEYS | {"references"},
    "geometry_valid": _COMMON_KEYS,
    "geometry_not_empty": _COMMON_KEYS,
    "geometry_srid": _COMMON_KEYS | {"srid"},
}


def _mapping(value: Any, path: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise QualityConfigError(
            f"{path} doit être un mapping."
        )

    return value


def _required_string(
    mapping: Mapping[str, Any],
    key: str,
    path: str,
) -> str:
    value = mapping.get(key)

    if not isinstance(value, str) or not value.strip():
        raise QualityConfigError(
            f"{path}.{key} doit être une chaîne non vide."
        )

    return value.strip()


def _optional_string(
    mapping: Mapping[str, Any],
    key: str,
    path: str,
) -> str | None:
    value = mapping.get(key)

    if value is None:
        return None

    if not isinstance(value, str) or not value.strip():
        raise QualityConfigError(
            f"{path}.{key} doit être une chaîne non vide."
        )

    return value.strip()


def _boolean(
    mapping: Mapping[str, Any],
    key: str,
    default: bool,
    path: str,
) -> bool:
    value = mapping.get(key, default)

    if not isinstance(value, bool):
        raise QualityConfigError(
            f"{path}.{key} doit être un booléen."
        )

    return value


def _integer(
    value: Any,
    path: str,
) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise QualityConfigError(
            f"{path} doit être un entier."
        )

    return value


def _columns(
    mapping: Mapping[str, Any],
    key: str,
    path: str,
) -> tuple[str, ...]:
    value = mapping.get(key)

    if not isinstance(value, (list, tuple)) or not value:
        raise QualityConfigError(
            f"{path}.{key} doit être une liste non vide."
        )

    result: list[str] = []

    for index, column in enumerate(value):
        if not isinstance(column, str) or not column.strip():
            raise QualityConfigError(
                f"{path}.{key}[{index}] doit être "
                "une chaîne non vide."
            )

        normalized = column.strip()

        if normalized in result:
            raise QualityConfigError(
                f"{path}.{key} contient la colonne "
                f"{normalized!r} plusieurs fois."
            )

        result.append(normalized)

    return tuple(result)


def _validate_columns(
    object_config: GoldObjectConfig,
    columns: tuple[str, ...],
    path: str,
) -> None:
    configured_columns = object_config.columns

    for column in columns:
        if column not in configured_columns:
            raise QualityConfigError(
                f"{path} référence la colonne Gold "
                f"{column!r}, absente de l'objet "
                f"{object_config.name!r}."
            )


def _validate_rule_keys(
    raw: Mapping[str, Any],
    check_type: str,
    path: str,
) -> None:
    allowed = _ALLOWED_KEYS[check_type]
    unknown = set(raw) - allowed

    if unknown:
        names = ", ".join(sorted(str(key) for key in unknown))
        raise QualityConfigError(
            f"{path} contient des paramètres non supportés "
            f"pour le contrôle {check_type!r} : {names}."
        )


def _validate_references(
    raw_references: Any,
    config: GoldConfig,
    source_object: GoldObjectConfig,
    source_columns: tuple[str, ...],
    path: str,
) -> dict[str, Any]:
    references = _mapping(
        raw_references,
        f"{path}.references",
    )

    target_name = _required_string(
        references,
        "object",
        f"{path}.references",
    )

    target_columns = _columns(
        references,
        "columns",
        f"{path}.references",
    )

    unknown_keys = set(references) - {"object", "columns"}

    if unknown_keys:
        names = ", ".join(sorted(str(key) for key in unknown_keys))
        raise QualityConfigError(
            f"{path}.references contient des paramètres "
            f"non supportés : {names}."
        )

    if len(source_columns) != len(target_columns):
        raise QualityConfigError(
            f"{path}: le nombre de colonnes source "
            "et référencées doit être identique."
        )

    target_object = config.objects.get(target_name)

    if target_object is None:
        raise QualityConfigError(
            f"{path} référence l'objet Gold inconnu "
            f"{target_name!r}."
        )

    if not target_object.enabled:
        raise QualityConfigError(
            f"{path} référence l'objet Gold "
            f"{target_name!r}, qui est désactivé."
        )

    _validate_columns(
        target_object,
        target_columns,
        f"{path}.references",
    )

    return {
        "object": target_name,
        "columns": target_columns,
    }


def _parse_rule(
    raw_rule: Any,
    *,
    config: GoldConfig,
    object_name: str,
    scope: str,
    index: int,
    require_object: bool,
) -> QualityRule:
    path = f"{scope}[{index}]"

    raw = _mapping(raw_rule, path)

    name = _required_string(raw, "name", path)
    declared_object = _optional_string(raw, "object", path)

    if require_object and declared_object is None:
        raise QualityConfigError(
            f"{path}.object est obligatoire pour une règle globale."
        )

    if declared_object is not None and declared_object != object_name:
        raise QualityConfigError(
            f"{path}.object vaut {declared_object!r}, "
            f"mais la règle est résolue pour {object_name!r}."
        )

    check_type = _required_string(raw, "type", path)

    if check_type not in SUPPORTED_CHECKS:
        supported = ", ".join(sorted(SUPPORTED_CHECKS))
        raise QualityConfigError(
            f"{path}.type vaut {check_type!r}. "
            f"Types supportés : {supported}."
        )

    _validate_rule_keys(raw, check_type, path)

    severity_value = _required_string(raw, "severity", path).upper()

    try:
        severity = QualitySeverity(severity_value)
    except ValueError as exc:
        raise QualityConfigError(
            f"{path}.severity doit être ERROR ou WARNING."
        ) from exc

    enabled = _boolean(raw, "enabled", True, path)
    description = _optional_string(raw, "description", path)

    object_config = config.objects[object_name]

    columns: tuple[str, ...] = ()
    column: str | None = None
    parameters: dict[str, Any] = {}

    has_columns = "columns" in raw
    has_column = "column" in raw

    if has_columns and has_column:
        raise QualityConfigError(
            f"{path} ne peut pas déclarer simultanément "
            "'columns' et 'column'."
        )

    if check_type in {"not_null", "unique", "foreign_key"}:
        if not has_columns:
            raise QualityConfigError(
                f"{path}.columns est obligatoire "
                f"pour le contrôle {check_type!r}."
            )

        columns = _columns(raw, "columns", path)

        _validate_columns(
            object_config,
            columns,
            path,
        )

    elif check_type in {
        "geometry_valid",
        "geometry_not_empty",
        "geometry_srid",
    }:
        if not has_column:
            raise QualityConfigError(
                f"{path}.column est obligatoire "
                f"pour le contrôle {check_type!r}."
            )

        column = _required_string(raw, "column", path)

        _validate_columns(
            object_config,
            (column,),
            path,
        )

    elif check_type == "row_count":
        min_rows = raw.get("min_rows")
        max_rows = raw.get("max_rows")

        if min_rows is None and max_rows is None:
            raise QualityConfigError(
                f"{path} doit déclarer min_rows "
                "et/ou max_rows."
            )

        if min_rows is not None:
            min_rows = _integer(min_rows, f"{path}.min_rows")

            if min_rows < 0:
                raise QualityConfigError(
                    f"{path}.min_rows ne peut pas être négatif."
                )

            parameters["min_rows"] = min_rows

        if max_rows is not None:
            max_rows = _integer(max_rows, f"{path}.max_rows")

            if max_rows < 0:
                raise QualityConfigError(
                    f"{path}.max_rows ne peut pas être négatif."
                )

            parameters["max_rows"] = max_rows

        if (
            min_rows is not None
            and max_rows is not None
            and min_rows > max_rows
        ):
            raise QualityConfigError(
                f"{path}.min_rows ne peut pas être supérieur "
                "à max_rows."
            )

    if check_type == "geometry_srid":
        srid = _integer(raw.get("srid"), f"{path}.srid")

        if srid < 0:
            raise QualityConfigError(
                f"{path}.srid ne peut pas être négatif."
            )

        parameters["srid"] = srid

    if check_type == "foreign_key":
        parameters["references"] = _validate_references(
            raw.get("references"),
            config,
            object_config,
            columns,
            path,
        )

    return QualityRule(
        name=name,
        object_name=object_name,
        check_type=check_type,
        severity=severity,
        enabled=enabled,
        columns=columns,
        column=column,
        parameters=parameters,
        description=description,
    )


def _get_global_rules(
    config: GoldConfig,
) -> tuple[Mapping[str, Any], ...]:
    checks = config.quality.checks

    if not isinstance(checks, (list, tuple)):
        raise QualityConfigError(
            "quality.checks doit être une liste."
        )

    return tuple(
        _mapping(item, f"quality.checks[{index}]")
        for index, item in enumerate(checks)
    )


def _get_local_rules(
    object_config: GoldObjectConfig,
) -> tuple[Mapping[str, Any], ...]:
    quality = _mapping(
        object_config.quality,
        f"gold.objects.{object_config.name}.quality",
    )

    checks = quality.get("checks", [])

    if not isinstance(checks, (list, tuple)):
        raise QualityConfigError(
            f"gold.objects.{object_config.name}.quality.checks "
            "doit être une liste."
        )

    return tuple(
        _mapping(
            item,
            f"gold.objects.{object_config.name}.quality.checks[{index}]",
        )
        for index, item in enumerate(checks)
    )


def resolve_rules_for_object(
    config: GoldConfig,
    object_name: str,
) -> tuple[QualityRule, ...]:
    """
    Resolve global and local quality rules for one Gold object.

    Global rules must declare their target object.
    Local rules inherit their target from their containing object.

    Rules are merged additively. Duplicate rule names within the
    same object are rejected.

    Disabled rules are validated but excluded from the result.
    Disabled Gold objects receive no quality rules.
    """

    object_config = config.objects.get(object_name)

    if object_config is None:
        raise QualityConfigError(
            f"Objet Gold inconnu : {object_name!r}."
        )

    global_rules = _get_global_rules(config)
    local_rules = _get_local_rules(object_config)

    resolved: list[QualityRule] = []
    names: set[str] = set()

    # Validate that every global rule declares a known target object.
    for index, raw_rule in enumerate(global_rules):
        target = _required_string(
            raw_rule,
            "object",
            f"quality.checks[{index}]",
        )

        if target not in config.objects:
            raise QualityConfigError(
                f"quality.checks[{index}] référence "
                f"l'objet Gold inconnu {target!r}."
            )

    if not object_config.enabled:
        return ()

    # Global rules targeting the requested object.
    for index, raw_rule in enumerate(global_rules):
        if raw_rule["object"] != object_name:
            continue

        rule = _parse_rule(
            raw_rule,
            config=config,
            object_name=object_name,
            scope="quality.checks",
            index=index,
            require_object=True,
        )

        if rule.name in names:
            raise QualityConfigError(
                f"Nom de règle Quality dupliqué pour "
                f"l'objet {object_name!r} : {rule.name!r}."
            )

        names.add(rule.name)

        if rule.enabled:
            resolved.append(rule)

    # Local rules inherit the current object.
    for index, raw_rule in enumerate(local_rules):
        rule = _parse_rule(
            raw_rule,
            config=config,
            object_name=object_name,
            scope=f"gold.objects.{object_name}.quality.checks",
            index=index,
            require_object=False,
        )

        if rule.name in names:
            raise QualityConfigError(
                f"Nom de règle Quality dupliqué pour "
                f"l'objet {object_name!r} : {rule.name!r}."
            )

        names.add(rule.name)

        if rule.enabled:
            resolved.append(rule)

    return tuple(resolved)
