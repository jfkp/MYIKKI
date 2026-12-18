
"""Génération des instructions SQL DML pour le moteur Gold.

Ce module :
- construit des INSERT ... SELECT à partir du contrat Gold ;
- utilise exclusivement les sources résolues ;
- récupère les transformations depuis ObjectRegistry ;
- injecte snapshot_id dans les colonnes cibles qui le déclarent ;
- filtre sur execution_id uniquement si cette colonne existe dans Silver.

Il ne se connecte pas à PostgreSQL et n'exécute aucune instruction.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from psycopg import sql

from scripts.gold.objects.object_registry import ObjectRegistry, RegistryError


class SQLGenerationError(ValueError):
    """Erreur de validation ou de génération d'une instruction SQL."""


# ------------------------------------------------------------------
# Transformations SQL standard
# ------------------------------------------------------------------


def geometry_normalization_expression() -> sql.Composable:
    """Normalise une géométrie polygonale et répare les géométries invalides."""

    return sql.SQL("""
        CASE
            WHEN ST_IsValid(source.geom)
                THEN ST_Multi(source.geom)
            ELSE ST_Multi(
                ST_CollectionExtract(
                    ST_MakeValid(source.geom),
                    3
                )
            )
        END
    """)


def geometry_was_repaired_expression() -> sql.Composable:
    """Indique si la géométrie source était invalide."""

    return sql.SQL("NOT ST_IsValid(source.geom)")


def source_geometry_validity_reason_expression() -> sql.Composable:
    """Retourne la raison d'invalidité de la géométrie source."""

    return sql.SQL("""
        CASE
            WHEN NOT ST_IsValid(source.geom)
                THEN ST_IsValidReason(source.geom)
            ELSE NULL
        END
    """)


# ------------------------------------------------------------------
# Modèle du plan DML
# ------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class DMLPlan:
    """Instruction DML générée et paramètres associés."""

    object_name: str
    operation: str
    target_schema: str
    target_table: str
    columns: tuple[str, ...]
    statement: sql.Composable
    parameters: tuple[Any, ...]

    @property
    def qualified_target(self) -> str:
        return f"{self.target_schema}.{self.target_table}"


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------


def _required_string(value: Any, path: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise SQLGenerationError(
            f"Valeur obligatoire absente ou invalide : {path}."
        )
    return value.strip()


def _mapping(value: Any, path: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise SQLGenerationError(
            f"{path} doit être un mapping, reçu : "
            f"{type(value).__name__}."
        )
    return value


def _source_columns(source: Any) -> set[str]:
    columns = getattr(source, "columns", None)

    if columns is None:
        raise SQLGenerationError(
            "La source résolue ne fournit pas la liste de ses colonnes."
        )

    if isinstance(columns, Mapping):
        return set(columns.keys())

    try:
        return set(columns)
    except TypeError as exc:
        raise SQLGenerationError(
            "La liste des colonnes de la source est invalide."
        ) from exc


def _target_information(
    object_config: Any,
) -> tuple[str, str, str]:
    name = _required_string(
        getattr(object_config, "name", None),
        "object_config.name",
    )

    target = _mapping(
        getattr(object_config, "target", None),
        f"gold.objects.{name}.target",
    )

    schema = _required_string(
        target.get("schema"),
        f"gold.objects.{name}.target.schema",
    )
    table = _required_string(
        target.get("table"),
        f"gold.objects.{name}.target.table",
    )

    return name, schema, table


# ------------------------------------------------------------------
# Résolution des transformations
# ------------------------------------------------------------------


def _resolve_transformation(
    transformation_name: str,
    registry: ObjectRegistry | None,
) -> sql.Composable:
    """Récupère une expression SQL dans le registre Gold."""

    if registry is None:
        raise SQLGenerationError(
            f"La transformation '{transformation_name}' nécessite "
            "un ObjectRegistry."
        )

    try:
        transformation = registry.get_transformation(
            transformation_name
        )
    except RegistryError as exc:
        raise SQLGenerationError(
            f"Transformation Gold inconnue : '{transformation_name}'."
        ) from exc

    if not isinstance(transformation, sql.Composable):
        raise SQLGenerationError(
            f"La transformation '{transformation_name}' doit être "
            "enregistrée comme une expression psycopg.sql.Composable. "
            f"Type reçu : {type(transformation).__name__}."
        )

    return transformation


def _column_expression(
    column_name: str,
    column_config: Mapping[str, Any],
    source_columns: set[str],
    registry: ObjectRegistry | None,
) -> tuple[sql.Composable | None, Any, bool]:

    transformation = column_config.get("transformation")

    if transformation is not None:
        transformation_name = _required_string(
            transformation,
            f"columns.{column_name}.transformation",
        )

        expression = _resolve_transformation(
            transformation_name,
            registry,
        )

        return expression, None, False

    source_ref = column_config.get("source")

    if source_ref is not None:
        source_ref = _required_string(
            source_ref,
            f"columns.{column_name}.source",
        )

        if source_ref == "snapshot_id":
            return sql.Placeholder(), None, True

        parts = source_ref.split(".")

        if len(parts) != 2 or parts[0] != "silver":
            raise SQLGenerationError(
                f"Référence source invalide pour '{column_name}' : "
                f"'{source_ref}'. Format attendu : silver.nom_colonne "
                "ou snapshot_id."
            )

        source_column = parts[1]

        if source_column not in source_columns:
            raise SQLGenerationError(
                f"La colonne source '{source_column}' déclarée pour "
                f"'{column_name}' n'existe pas dans la source résolue."
            )

        return (
            sql.SQL("source.{}").format(
                sql.Identifier(source_column)
            ),
            None,
            False,
        )

    if column_config.get("default") is not None:
        return None, None, False

    if column_config.get("nullable", True) is True:
        return None, None, False

    raise SQLGenerationError(
        f"La colonne obligatoire '{column_name}' ne possède "
        "ni source, ni transformation, ni valeur par défaut."
    )


# ------------------------------------------------------------------
# Génération INSERT ... SELECT
# ------------------------------------------------------------------


def build_insert_select(
    object_config: Any,
    source: Any,
    snapshot_id: Any,
    execution_id: Any = None,
    registry: ObjectRegistry | None = None,
) -> DMLPlan:
    """Construit un INSERT ... SELECT pour un objet Gold."""

    if snapshot_id is None:
        raise SQLGenerationError("snapshot_id est obligatoire.")

    object_name, target_schema, target_table = _target_information(
        object_config
    )

    source_schema = _required_string(
        getattr(source, "silver_schema", None),
        "source.silver_schema",
    )
    source_table = _required_string(
        getattr(source, "silver_table", None),
        "source.silver_table",
    )

    source_columns = _source_columns(source)

    columns_config = _mapping(
        getattr(object_config, "columns", None),
        f"gold.objects.{object_name}.columns",
    )

    target_columns: list[str] = []
    select_expressions: list[sql.Composable] = []
    parameters: list[Any] = []

    for column_name, raw_column_config in columns_config.items():
        target_column = _required_string(
            column_name,
            f"gold.objects.{object_name}.columns",
        )

        column_config = _mapping(
            raw_column_config,
            f"gold.objects.{object_name}.columns.{target_column}",
        )

        expression, _, uses_parameter = _column_expression(
            column_name=target_column,
            column_config=column_config,
            source_columns=source_columns,
            registry=registry,
        )

        if expression is None:
            continue

        target_columns.append(target_column)
        select_expressions.append(expression)

        if uses_parameter:
            parameters.append(snapshot_id)

    if not target_columns:
        raise SQLGenerationError(
            f"Aucune colonne insérable n'a été définie pour "
            f"l'objet Gold '{object_name}'."
        )

    if len(target_columns) != len(set(target_columns)):
        raise SQLGenerationError(
            f"Colonnes cibles dupliquées pour '{object_name}'."
        )

    where_clause = sql.SQL("")

    if execution_id is not None and "execution_id" in source_columns:
        where_clause = sql.SQL(
            " WHERE source.{} = %s"
        ).format(sql.Identifier("execution_id"))

        parameters.append(execution_id)

    statement = sql.SQL(
        """
        INSERT INTO {}.{} ({})
        SELECT {}
        FROM {}.{} AS source
        {}
        """
    ).format(
        sql.Identifier(target_schema),
        sql.Identifier(target_table),
        sql.SQL(", ").join(
            sql.Identifier(column)
            for column in target_columns
        ),
        sql.SQL(", ").join(select_expressions),
        sql.Identifier(source_schema),
        sql.Identifier(source_table),
        where_clause,
    )

    return DMLPlan(
        object_name=object_name,
        operation="INSERT",
        target_schema=target_schema,
        target_table=target_table,
        columns=tuple(target_columns),
        statement=statement,
        parameters=tuple(parameters),
    )
