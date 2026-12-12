from __future__ import annotations
import hashlib
import json
import argparse
from contextlib import contextmanager
import logging
import sys
import uuid
from pathlib import Path
from typing import Any
from psycopg import sql
from psycopg.rows import dict_row

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.common.config_loader import load_yaml
from scripts.common.database import get_connection
from scripts.common.paths import CADASTRE_INGESTION_CONFIG
from scripts.common.snapshot_manager import (
    create_snapshot,
    record_snapshot_object,
    finalize_snapshot_ready,
    mark_snapshot_failed,
)
from scripts.common.publication_manager import publish_snapshot

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger("cadastre-gold-loader")


# ---------------------------------------------------------------------------
# Configuration et noms SQL
# ---------------------------------------------------------------------------


def remove_descriptions(value: Any) -> Any:
    """
    Supprime récursivement les champs description.
    Les modifications purement documentaires ne doivent pas
    déclencher une nouvelle construction Gold.
    """
    if isinstance(value, dict):
        return {
            key: remove_descriptions(item)
            for key, item in value.items()
            if key != "description"
        }

    if isinstance(value, list):
        return [remove_descriptions(item) for item in value]

    return value


def canonical_json(value: Any) -> str:
    """
    Sérialisation JSON déterministe pour calcul des empreintes.
    """
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        default=str,
    )


def calculate_definition_identity(
    settings: dict[str, Any],
) -> tuple[str, dict[str, Any]]:
    """
    Calcule l'identité de la définition Gold.

    Inclut :
    - la version fonctionnelle ;
    - le domaine ;
    - la stratégie de chargement ;
    - les schémas Silver et Gold ;
    - les définitions Gold activées ;
    - les définitions Silver réellement utilisées.
    """

    active_objects = {
        key: value
        for key, value in settings["gold_tables"].items()
        if value.get("enabled", True)
    }

    source_layers = sorted({
        object_config["source_layer"]
        for object_config in active_objects.values()
    })

    silver_definitions = {
        layer: settings["silver_tables"][layer]
        for layer in source_layers
    }

    definition_config = {
        "definition_version": settings["definition_version"],
        "domain_name": settings["domain_name"],
        "publication_name": settings["publication_name"],
        "scope_type": settings["scope_type"],
        "loading_strategy": settings["loading_strategy"],
        "silver_schema": settings["silver_schema"],
        "gold_schema": settings["gold_schema"],
        "silver_sources": silver_definitions,
        "gold_objects": active_objects,
    }

    definition_config = remove_descriptions(definition_config)

    serialized = canonical_json(definition_config)

    definition_hash = hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()

    return definition_hash, definition_config


def calculate_source_fingerprint(
    executions: dict[str, dict[str, Any]],
) -> str:
    """
    Calcule une empreinte stable des sources Silver utilisées.

    L'execution_id est exclu lorsque dataset_version_id
    ou content_hash fournit déjà une identité stable.
    """

    source_identity = []

    for layer_name, execution in sorted(executions.items()):
        source = {
            "layer": layer_name,
            "source_name": execution.get("source_name"),
            "dataset_version_id": execution.get("dataset_version_id"),
            "content_hash": execution.get("content_hash"),
            "records_read": execution.get("records_read"),
            "records_loaded": execution.get("records_loaded"),
        }

        if (
            not execution.get("dataset_version_id")
            and not execution.get("content_hash")
        ):
            source["execution_id"] = execution.get("execution_id")

        source_identity.append(source)

    serialized = canonical_json(source_identity)

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


def validate_snapshot_identity(
    settings: dict[str, Any],
    executions: dict[str, dict[str, Any]],
    definition_hash: str,
    source_fingerprint: str,
    definition_config: dict[str, Any],
) -> None:
    """Vérifie les empreintes et la définition avant toute création en base."""
    expected_hash, expected_config = calculate_definition_identity(settings)

    if definition_config.get("definition_version") != settings["definition_version"]:
        raise ValueError("Incohérence entre definition_version et definition_config.")
    if definition_hash != expected_hash:
        raise ValueError("definition_hash ne correspond pas à la configuration Gold.")
    if canonical_json(definition_config) != canonical_json(expected_config):
        raise ValueError("definition_config ne correspond pas à la configuration Gold chargée.")

    expected_source_fingerprint = calculate_source_fingerprint(executions)
    if source_fingerprint != expected_source_fingerprint:
        raise ValueError("source_fingerprint ne correspond pas aux exécutions Silver transmises.")


def load_configuration() -> dict[str, Any]:
    return load_yaml(CADASTRE_INGESTION_CONFIG)


def split_qualified_name(value: str) -> tuple[str, str]:
    parts = value.split(".")
    if len(parts) != 2 or not all(parts):
        raise ValueError(f"Nom SQL qualifié invalide : {value!r}")
    return parts[0], parts[1]


def relation(schema: str, table: str) -> sql.Composed:
    return sql.SQL("{}.{}").format(sql.Identifier(schema), sql.Identifier(table))


def publication_lock_key(settings: dict[str, Any], context: dict[str, Any]) -> int:
    """Clé advisory stable correspondant à une identité de publication."""
    identity = (
        settings["domain_name"],
        settings["publication_name"],
        settings["scope_type"],
        context["scope_key"],
    )
    payload = ("ban-geolocalisation:gold-publication:" + canonical_json(identity)).encode("utf-8")
    return int.from_bytes(hashlib.sha256(payload).digest()[:8], "big", signed=True)


@contextmanager
def snapshot_build_lock(settings: dict[str, Any], context: dict[str, Any]):
    """
    Sérialise les constructions d'une même publication pendant tout le build.
    Une connexion dédiée conserve le verrou de session entre les transactions.
    """
    lock_key = publication_lock_key(settings, context)

    with get_connection() as lock_connection:
        # Évite de conserver une transaction ouverte pendant tout le chargement.
        # Le verrou advisory est de niveau session et survit aux commits.
        lock_connection.autocommit = True

        with lock_connection.cursor() as lock_cursor:
            lock_cursor.execute("SELECT pg_advisory_lock(%s)", (lock_key,))

        try:
            yield
        finally:
            with lock_connection.cursor() as lock_cursor:
                lock_cursor.execute(
                    "SELECT pg_advisory_unlock(%s)",
                    (lock_key,),
                )
                unlocked = lock_cursor.fetchone()[0]

            if not unlocked:
                raise RuntimeError(
                    f"Le verrou advisory de publication (clé={lock_key}) "
                    "n'était plus détenu par la connexion de construction."
                )


def get_settings(config: dict[str, Any]) -> dict[str, Any]:
    try:
        storage = config["storage"]
        metadata = storage["metadata"]
        silver = storage["silver"]
        gold = storage["gold"]
        loading = config["loading"]
        snapshot = loading["snapshot"]

        settings = {
            "source_name": config["source"]["name"],
            "scope_type": config["scope"]["type"],
            "allowed_scope_codes": [str(x) for x in config["scope"].get("codes", [])],
            "metadata_schema": metadata["schema"],
            "execution_table": metadata["ingestion_execution_table"],
            "silver_schema": silver["schema"],
            "silver_tables": silver["tables"],
            "gold_schema": gold["schema"],
            "gold_tables": gold["tables"],
            "snapshot_table": split_qualified_name(snapshot["metadata_table"]),
            "source_table": split_qualified_name(snapshot["source_table"]),
            "object_table": split_qualified_name(snapshot["object_table"]),
            "control_table": split_qualified_name(snapshot["control_table"]),
            "domain_name": snapshot.get("domain_name", "cadastre"),
            "publication_name": snapshot["publication_name"],
            "initial_status": snapshot["initial_status"],
            "ready_status": snapshot["ready_status"],
            "published_status": snapshot["published_status"],
            "retired_status": snapshot["retired_status"],
            "failed_status": snapshot["failed_status"],
            "definition_version": snapshot.get("definition_version"),
            "require_all_enabled_objects": snapshot.get("require_all_enabled_objects", True),
            "loading_strategy": loading["strategy"]
        }
    except (KeyError, TypeError) as exc:
        raise ValueError("Configuration Gold incomplète.") from exc

    if not settings["publication_name"]:
        raise ValueError(
            "Le nom de publication doit être renseigné dans loading.snapshot.publication_name."
        )

    if not settings["definition_version"]:
        raise ValueError(
        "La version de définition Gold doit être renseignée "
        "dans loading.snapshot.definition_version."
    )

    if not snapshot.get("enabled", False):
        raise ValueError("La gestion des snapshots Gold est désactivée.")
    if loading.get("strategy") != "full_snapshot":
        raise ValueError("La stratégie Gold doit être full_snapshot.")
    if snapshot.get("publication_mode") != "atomic_pointer_switch":
        raise ValueError("Le mode de publication doit être atomic_pointer_switch.")

    if not settings["silver_tables"]:
        raise ValueError("Aucune couche Silver n'est déclarée.")
    if not any(obj.get("enabled", True) for obj in settings["gold_tables"].values()):
        raise ValueError("Aucun objet Gold n'est activé.")

    for object_key, object_config in settings["gold_tables"].items():
        if not object_config.get("enabled", True):
            continue
        loader_name = object_config.get("loader")
        source_layer = object_config.get("source_layer")
        if loader_name not in LOADERS:
            raise ValueError(
                f"Chargeur inconnu pour gold.tables.{object_key}: {loader_name!r}"
            )
        if source_layer not in settings["silver_tables"]:
            raise ValueError(
                f"Couche Silver inconnue pour gold.tables.{object_key}: {source_layer!r}"
            )
        if not object_config.get("table") or not object_config.get("columns"):
            raise ValueError(f"Définition Gold incomplète : {object_key}")

    return settings


# ---------------------------------------------------------------------------
# Provenance Silver : une exécution d'ancrage retrouve toute l'acquisition
# ---------------------------------------------------------------------------

EXECUTION_SELECT = """
    SELECT
        ie.execution_id,
        ie.status,
        ad.resource_name AS layer_name,
        ad.scope_code AS department_code,
        ad.country_code,
        ad.scope_type,
        ie.records_read,
        ie.records_loaded,
        ie.started_at,
        ie.completed_at,
        ad.acquisition_dataset_id,
        ad.acquisition_id,
        a.source_name AS acquisition_source_name,
        a.vintage AS acquisition_vintage,
        a.scope_type AS acquisition_scope_type,
        a.scope_codes AS acquisition_scope_codes,
        a.acquisition_status AS global_acquisition_status,
        ad.acquisition_status AS resource_acquisition_status,
        ad.sha256 AS acquisition_sha256,
        ad.dataset_version_id,
        dv.source_name,
        dv.vintage,
        dv.content_hash,
        dv.file_format,
        dv.compression
    FROM {execution_table} ie
    JOIN {acquisition_table} ad
      ON ad.acquisition_dataset_id = ie.acquisition_dataset_id
    JOIN {acquisition_header_table} a
      ON a.acquisition_id = ad.acquisition_id
    LEFT JOIN {dataset_table} dv
      ON dv.dataset_version_id = ad.dataset_version_id
"""


def provenance_query(settings: dict[str, Any], suffix: str) -> sql.Composed:
    """Construit la requête de provenance à partir du modèle de métadonnées courant."""
    return sql.SQL(EXECUTION_SELECT + suffix).format(
        execution_table=relation(settings["metadata_schema"], settings["execution_table"]),
        acquisition_table=relation(settings["metadata_schema"], "acquisition_dataset"),
        acquisition_header_table=relation(settings["metadata_schema"], "acquisition"),
        dataset_table=relation(settings["metadata_schema"], "dataset_version"),
    )


def get_source_execution(execution_id: uuid.UUID, settings: dict[str, Any]) -> dict[str, Any]:
    query = provenance_query(settings, " WHERE ie.execution_id = %s")
    with get_connection() as connection, connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute(query, (execution_id,))
        rows = cursor.fetchall()
    if len(rows) != 1:
        raise ValueError(
            f"Exécution Silver introuvable ou provenance non univoque : {execution_id}"
        )
    return rows[0]


def get_scope_successful_executions(
    anchor: dict[str, Any],
    settings: dict[str, Any],
) -> list[dict[str, Any]]:
    """
    Recherche les exécutions Silver SUCCESS éligibles pour le périmètre
    et le millésime de l'exécution d'ancrage.

    Les ressources peuvent provenir d'acquisitions différentes.
    """
    query = provenance_query(
        settings,
        """
        WHERE ie.status = 'SUCCESS'
          AND ad.country_code = %s
          AND ad.scope_type = %s
          AND ad.scope_code = %s
          AND a.source_name = %s
          AND a.vintage = %s
        ORDER BY
            ad.resource_name,
            ie.completed_at DESC NULLS LAST,
            ie.started_at DESC,
            ie.execution_id DESC
        """,
    )

    params = (
        anchor["country_code"],
        anchor["scope_type"],
        anchor["department_code"],
        settings["source_name"],
        anchor["vintage"],
    )

    with get_connection() as connection:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(query, params)
            return cursor.fetchall()


def discover_and_validate_sources(
    anchor_execution_id: uuid.UUID,
    settings: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """
    Construit le jeu de sources Silver d'un snapshot Gold.

    L'exécution d'ancrage fixe :
      - la source ;
      - le pays ;
      - le type de périmètre ;
      - le code de périmètre ;
      - le millésime.

    Pour chaque ressource configurée, la dernière exécution SUCCESS
    éligible est sélectionnée, indépendamment de son acquisition.
    """

    # 1. Vérifier l'exécution d'ancrage.
    anchor = get_source_execution(anchor_execution_id, settings)
    validate_execution(anchor, settings)

    expected_layers = set(settings["silver_tables"].keys())

    # 2. Vérifier le périmètre de l'ancrage.
    scope_type = anchor["scope_type"]
    scope_code = str(anchor["department_code"])
    country_code = anchor["country_code"]
    vintage = anchor["vintage"]

    if settings["allowed_scope_codes"]:
        if scope_code not in settings["allowed_scope_codes"]:
            raise ValueError(
                f"Département {scope_code} hors périmètre YAML : "
                f"{settings['allowed_scope_codes']}"
            )

    # 3. Rechercher les exécutions de toutes les acquisitions
    # correspondant au périmètre et au millésime.
    candidates = get_scope_successful_executions(
        anchor=anchor,
        settings=settings,
    )

    # 4. Sélectionner la dernière exécution valide de chaque ressource.
    by_layer: dict[str, dict[str, Any]] = {}

    for execution in candidates:
        layer = execution["layer_name"]

        if layer not in expected_layers:
            continue

        # La requête est triée du plus récent au plus ancien.
        # La première exécution valide rencontrée est conservée.
        if layer in by_layer:
            continue

        try:
            validate_execution(execution, settings)
        except ValueError as exc:
            logger.warning(
                "Exécution Silver ignorée : ressource=%s, execution_id=%s, raison=%s",
                layer,
                execution["execution_id"],
                exc,
            )
            continue

        by_layer[layer] = execution

        logger.info(
            "Source Silver retenue : %-24s execution_id=%s | "
            "acquisition=%s | version=%s | terminée=%s",
            layer,
            execution["execution_id"],
            execution["acquisition_id"],
            execution["dataset_version_id"],
            execution["completed_at"],
        )

    # 5. Toutes les ressources configurées sont obligatoires.
    missing = expected_layers - set(by_layer)

    if missing:
        raise ValueError(
            "Snapshot impossible : aucune exécution Silver SUCCESS "
            "éligible pour les ressources suivantes : "
            f"{sorted(missing)}"
        )

    # 6. Contrôles de cohérence transverses.
    scope_types = {row["scope_type"] for row in by_layer.values()}
    scope_codes = {str(row["department_code"]) for row in by_layer.values()}
    countries = {row["country_code"] for row in by_layer.values()}
    vintages = {row["vintage"] for row in by_layer.values()}

    if scope_types != {scope_type}:
        raise ValueError(
            f"Types de périmètre hétérogènes : {scope_types}"
        )

    if scope_codes != {scope_code}:
        raise ValueError(
            f"Codes de périmètre hétérogènes : {scope_codes}"
        )

    if countries != {country_code}:
        raise ValueError(
            f"Pays hétérogènes : {countries}"
        )

    if vintages != {vintage}:
        raise ValueError(
            f"Millésimes hétérogènes : {vintages}"
        )

    # 7. Construire le contexte du snapshot.
    if scope_type == "national":
        scope_key = "national"
    else:
        scope_key = f"{scope_type}:{scope_code}"

    context = {
        "acquisition_id": anchor["acquisition_id"],
        "scope_key": scope_key,
        "vintage": vintage,
        "department_codes": [scope_code],
        "country_code": country_code,
    }

    logger.info(
        "Jeu de sources Silver validé : "
        "%d ressources | scope=%s | vintage=%s",
        len(by_layer),
        scope_key,
        vintage,
    )

    return context, by_layer


def validate_execution(execution: dict[str, Any], settings: dict[str, Any]) -> None:
    resource = execution["layer_name"]

    if execution["status"] != "SUCCESS":
        raise ValueError(
            f"Exécution Silver non SUCCESS : {execution['execution_id']} ({execution['status']})"
        )
    if execution["global_acquisition_status"] != "SUCCESS":
        raise ValueError(
            f"Acquisition globale non SUCCESS : {execution['acquisition_id']} "
            f"({execution['global_acquisition_status']})"
        )
    if execution["resource_acquisition_status"] != "SUCCESS":
        raise ValueError(
            f"Ressource Bronze non SUCCESS : {resource} "
            f"({execution['resource_acquisition_status']})"
        )
    if execution["source_name"] != settings["source_name"]:
        raise ValueError(f"Source dataset inattendue pour {resource} : {execution['source_name']!r}")
    if execution["acquisition_source_name"] != settings["source_name"]:
        raise ValueError(
            f"Source acquisition inattendue : {execution['acquisition_source_name']!r}"
        )
    if execution["acquisition_vintage"] != execution["vintage"]:
        raise ValueError(f"Millésime acquisition/dataset incohérent pour {resource}.")
    if execution["acquisition_scope_type"] != execution["scope_type"]:
        raise ValueError(f"Type de périmètre acquisition/ressource incohérent pour {resource}.")
    if execution["completed_at"] is None:
        raise ValueError(f"Exécution sans completed_at : {execution['execution_id']}")
    if execution["records_read"] != execution["records_loaded"]:
        raise ValueError(
            f"Compteurs Silver incohérents pour {resource} : "
            f"{execution['records_read']} lus, {execution['records_loaded']} chargés."
        )
    if execution["records_loaded"] is None or execution["records_loaded"] < 0:
        raise ValueError(f"Compteur records_loaded invalide : {resource}")
    if execution["dataset_version_id"] is None:
        raise ValueError(f"dataset_version_id NULL : {resource}")
    if not execution["content_hash"] or not execution["acquisition_sha256"]:
        raise ValueError(f"Hash Bronze/Silver absent : {resource}")
    if execution["content_hash"] != execution["acquisition_sha256"]:
        raise ValueError(f"Hash dataset/acquisition incohérent : {resource}")
    if execution["scope_type"] != settings["scope_type"]:
        raise ValueError(
            f"Type de périmètre inattendu pour {resource} : {execution['scope_type']!r}"
        )
    if not execution["department_code"]:
        raise ValueError(f"Code de périmètre absent : {resource}")
    acquisition_scope_codes = execution["acquisition_scope_codes"] or []
    if str(execution["department_code"]) not in {str(code) for code in acquisition_scope_codes}:
        raise ValueError(
            f"Code de périmètre {execution['department_code']!r} absent du périmètre global "
            f"de l'acquisition {execution['acquisition_id']}."
        )
    if not execution["country_code"]:
        raise ValueError(f"Code pays absent : {resource}")



def validate_silver_layer_counts(
    executions: dict[str, dict[str, Any]], settings: dict[str, Any]
) -> None:
    """Contrôle le nombre de lignes et la traçabilité de chaque couche Silver."""
    for layer_name, execution in executions.items():
        table_config = settings["silver_tables"][layer_name]
        table = relation(settings["silver_schema"], table_config["table"])
        query = sql.SQL("""
            SELECT
                COUNT(*) AS total_records,
                COUNT(*) FILTER (WHERE execution_id IS NULL) AS null_execution_ids,
                COUNT(*) FILTER (WHERE source_row_number IS NULL OR source_row_number <= 0) AS invalid_source_rows,
                COUNT(DISTINCT source_row_number) AS distinct_source_rows
            FROM {}
            WHERE execution_id = %s
        """).format(table)
        with get_connection() as connection, connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(query, (execution["execution_id"],))
            stats = cursor.fetchone()
        expected = execution["records_loaded"]
        if stats["total_records"] != expected:
            raise ValueError(
                f"{layer_name}: {stats['total_records']} lignes Silver, {expected} attendues."
            )
        if stats["null_execution_ids"] or stats["invalid_source_rows"]:
            raise ValueError(f"{layer_name}: valeurs de traçabilité Silver invalides.")
        if stats["distinct_source_rows"] != expected:
            raise ValueError(f"{layer_name}: source_row_number non unique ou incomplet.")
        logger.info("Silver validé : %-24s %s lignes", layer_name, expected)


# ---------------------------------------------------------------------------
# Chargeurs Gold : transformations déclarées dans le YAML
# ---------------------------------------------------------------------------


def geometry_normalization_expression() -> sql.Composable:
    return sql.SQL("""
        CASE
            WHEN ST_IsValid(source.geom) THEN ST_Multi(source.geom)
            ELSE ST_Multi(ST_CollectionExtract(ST_MakeValid(source.geom), 3))
        END
    """)


def transformation_expression(name: str) -> sql.Composable:
    transformations: dict[str, sql.Composable] = {
        "normalize_polygonal_geometry": geometry_normalization_expression(),
        "geometry_was_repaired": sql.SQL("NOT ST_IsValid(source.geom)"),
        "source_geometry_validity_reason": sql.SQL("""
            CASE WHEN NOT ST_IsValid(source.geom)
                 THEN ST_IsValidReason(source.geom)
                 ELSE NULL
            END
        """),
    }
    try:
        return transformations[name]
    except KeyError as exc:
        raise ValueError(f"Transformation Gold non prise en charge : {name!r}") from exc


def build_select_expression(
    column_name: str, column_config: dict[str, Any]
) -> tuple[sql.Composable | None, bool]:
    """Retourne l'expression SELECT et indique si elle attend snapshot_id."""
    transformation = column_config.get("transformation")
    if transformation:
        return transformation_expression(transformation), False

    source = column_config.get("source")
    if source == "snapshot_id":
        return sql.Placeholder(), True
    if source:
        if not source.startswith("silver."):
            raise ValueError(f"Source Gold non prise en charge pour {column_name}: {source!r}")
        source_column = source.split(".", 1)[1]
        return sql.Identifier("source", source_column), False

    # Les colonnes identity, DEFAULT et nullable non alimentées sont laissées à PostgreSQL.
    if column_config.get("generation") == "identity" or "default" in column_config:
        return None, False
    if column_config.get("nullable", True):
        return None, False
    raise ValueError(
        f"Colonne obligatoire {column_name!r} sans source, transformation ou valeur par défaut."
    )


def get_business_key(object_config: dict[str, Any]) -> list[str]:
    constraints = object_config.get("constraints", {})
    candidates = list(constraints.get("primary_key", [])) + list(constraints.get("unique", []))
    for candidate in candidates:
        if "snapshot_id" in candidate:
            key = [column for column in candidate if column != "snapshot_id"]
            if key:
                return key
    raise ValueError(f"Aucune clé métier par snapshot définie pour {object_config['table']}")


def validate_gold_object(
    cursor: Any,
    snapshot_id: uuid.UUID,
    object_config: dict[str, Any],
    loader_name: str,
    inserted_rows: int,
    source_execution: dict[str, Any],
    settings: dict[str, Any],
) -> dict[str, int]:
    target = relation(settings["gold_schema"], object_config["table"])
    columns = object_config["columns"]

    key_columns = get_business_key(object_config)
    key_expr = sql.SQL(", ").join(sql.Identifier(name) for name in key_columns)
    required_columns = [
        name for name, cfg in columns.items()
        if cfg.get("nullable", True) is False
        and cfg.get("generation") != "identity"
        and "default" not in cfg
    ]
    null_checks = sql.SQL(", ").join(
        sql.SQL("COUNT(*) FILTER (WHERE {} IS NULL) AS {}").format(
            sql.Identifier(name), sql.Identifier(f"null_{name}")
        )
        for name in required_columns
    )
    if null_checks:
        null_select = sql.SQL(", ") + null_checks
    else:
        null_select = sql.SQL("")

    query = sql.SQL("""
        SELECT COUNT(*) AS total_records,
               COUNT(DISTINCT ROW({})) AS distinct_business_keys
               {}
        FROM {}
        WHERE snapshot_id = %s
    """).format(key_expr, null_select, target)
    cursor.execute(query, (snapshot_id,))
    stats = cursor.fetchone()

    if stats["total_records"] != inserted_rows:
        raise RuntimeError(
            f"{object_config['table']}: {stats['total_records']} lignes retrouvées, "
            f"{inserted_rows} insérées."
        )
    if stats["distinct_business_keys"] != inserted_rows:
        raise RuntimeError(f"{object_config['table']}: clé métier non unique dans le snapshot.")
    for column in required_columns:
        if stats[f"null_{column}"]:
            raise RuntimeError(f"{object_config['table']}: {stats[f'null_{column}']} NULL dans {column}.")

    repaired = 0
    if loader_name == "geometry":
        geom_columns = [
            (name, cfg) for name, cfg in columns.items()
            if str(cfg.get("type", "")).lower().startswith("geometry(")
        ]
        if len(geom_columns) != 1:
            raise ValueError(f"{object_config['table']}: une seule colonne geometry est attendue.")
        geom_column, geom_config = geom_columns[0]
        type_text = str(geom_config["type"])
        expected_geometry_type = type_text[type_text.find("(") + 1:type_text.find(",")]
        geom_query = sql.SQL("""
            SELECT
                COUNT(*) FILTER (WHERE {geom} IS NULL) AS null_geometries,
                COUNT(*) FILTER (WHERE {geom} IS NOT NULL AND ST_IsEmpty({geom})) AS empty_geometries,
                COUNT(*) FILTER (WHERE {geom} IS NOT NULL AND NOT ST_IsValid({geom})) AS invalid_geometries,
                COUNT(*) FILTER (WHERE {geom} IS NOT NULL AND ST_SRID({geom}) <> 4326) AS wrong_srid,
                COUNT(*) FILTER (WHERE {geom} IS NOT NULL AND GeometryType({geom}) <> %s) AS wrong_types,
                COUNT(*) FILTER (WHERE geometry_was_repaired) AS repaired_geometries,
                COUNT(*) FILTER (WHERE geometry_validity_reason IS NOT NULL) AS geometries_with_reason
            FROM {target}
            WHERE snapshot_id = %s
        """).format(geom=sql.Identifier(geom_column), target=target)
        cursor.execute(geom_query, (expected_geometry_type.upper(), snapshot_id))
        geom_stats = cursor.fetchone()
        failures = {
            key: value for key, value in geom_stats.items()
            if key in {"null_geometries", "empty_geometries", "invalid_geometries", "wrong_srid", "wrong_types"}
            and value != 0
        }
        if failures:
            raise RuntimeError(f"{object_config['table']}: géométries invalides : {failures}")
        if geom_stats["repaired_geometries"] != geom_stats["geometries_with_reason"]:
            raise RuntimeError(f"{object_config['table']}: traçabilité des réparations incohérente.")
        repaired = geom_stats["repaired_geometries"]

        source_table = relation(settings["silver_schema"], settings["silver_tables"][object_config["source_layer"]]["table"])
        cursor.execute(
            sql.SQL("SELECT COUNT(*) FILTER (WHERE NOT ST_IsValid(geom)) AS invalid_source FROM {} WHERE execution_id = %s").format(source_table),
            (source_execution["execution_id"],),
        )
        invalid_source = cursor.fetchone()["invalid_source"]
        if repaired != invalid_source:
            raise RuntimeError(
                f"{object_config['table']}: {repaired} géométries réparées contre "
                f"{invalid_source} géométries invalides en Silver."
            )

    return {"records_written": inserted_rows, "records_rejected": 0, "records_repaired": repaired}


def load_gold_object(
    cursor: Any,
    snapshot_id: uuid.UUID,
    object_key: str,
    object_config: dict[str, Any],
    source_execution: dict[str, Any],
    settings: dict[str, Any],
) -> dict[str, int]:
    loader_name = object_config["loader"]
    source_layer = object_config["source_layer"]
    source_table = relation(settings["silver_schema"], settings["silver_tables"][source_layer]["table"])
    target_table = relation(settings["gold_schema"], object_config["table"])

    target_columns: list[sql.Identifier] = []
    select_expressions: list[sql.Composable] = []
    has_snapshot_parameter = False
    for column_name, column_config in object_config["columns"].items():
        expression, uses_snapshot = build_select_expression(column_name, column_config)
        if expression is None:
            continue
        target_columns.append(sql.Identifier(column_name))
        select_expressions.append(expression)
        has_snapshot_parameter = has_snapshot_parameter or uses_snapshot

    if not target_columns:
        raise ValueError(f"Aucune colonne insérable configurée pour {object_key}.")

    query = sql.SQL("""
        INSERT INTO {} ({})
        SELECT {}
        FROM {} AS source
        WHERE source.execution_id = %s
    """).format(
        target_table,
        sql.SQL(", ").join(target_columns),
        sql.SQL(", ").join(select_expressions),
        source_table,
    )
    params: list[Any] = []
    if has_snapshot_parameter:
        params.append(snapshot_id)
    params.append(source_execution["execution_id"])

    logger.info(
        "Chargement Gold : objet=%s, loader=%s, source=%s, cible=%s",
        object_key, loader_name, source_layer, object_config["table"],
    )
    cursor.execute(query, params)
    inserted_rows = cursor.rowcount
    if inserted_rows < 0:
        raise RuntimeError(f"Nombre de lignes insérées indisponible pour {object_key}.")

    return validate_gold_object(
        cursor=cursor,
        snapshot_id=snapshot_id,
        object_config=object_config,
        loader_name=loader_name,
        inserted_rows=inserted_rows,
        source_execution=source_execution,
        settings=settings,
    )


def load_geometry_object(**kwargs: Any) -> dict[str, int]:
    object_config = kwargs["object_config"]

    if object_config.get("loader") != "geometry":
        raise ValueError(
            "Le chargeur geometry a reçu une configuration incompatible."
        )

    return load_gold_object(**kwargs)


def load_relational_object(**kwargs: Any) -> dict[str, int]:
    object_config = kwargs["object_config"]

    if object_config.get("loader") != "relational":
        raise ValueError(
            "Le chargeur relational a reçu une configuration incompatible."
        )

    return load_gold_object(**kwargs)

# Registre extensible : ajouter une stratégie ici sans modifier l'orchestrateur.
LOADERS = {
    "geometry": load_geometry_object,
    "relational": load_relational_object,
}


# ---------------------------------------------------------------------------
# Le cycle de vie du snapshot est mutualisé dans scripts.common
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------


def order_gold_objects(
    active_objects: dict[str, dict[str, Any]],
    all_objects: dict[str, dict[str, Any]] | None = None,
) -> dict[str, dict[str, Any]]:
    """
    Ordonne les objets Gold en respectant :
    - load_order : priorité d'exécution parmi les objets disponibles ;
    - depends_on : dépendances obligatoires, toujours exécutées avant l'objet.

    Détecte les ordres absents ou invalides, les dépendances inconnues,
    les dépendances désactivées et les cycles.
    """
    if not active_objects:
        raise ValueError("Aucun objet Gold actif à ordonnancer.")

    configured_objects = all_objects if all_objects is not None else active_objects

    # 1. Vérifier les load_order
    for key, config in active_objects.items():
        order = config.get("load_order")

        if isinstance(order, bool) or not isinstance(order, int):
            raise ValueError(
                f"load_order absent ou invalide pour l'objet Gold {key!r}."
            )

    orders = [config["load_order"] for config in active_objects.values()]

    if len(orders) != len(set(orders)):
        raise ValueError(
            "Deux objets Gold ou plus possèdent le même load_order."
        )

    # 2. Construire le graphe des dépendances
    dependencies: dict[str, list[str]] = {}
    dependents: dict[str, list[str]] = {
        key: [] for key in active_objects
    }
    in_degree: dict[str, int] = {
        key: 0 for key in active_objects
    }

    for key, config in active_objects.items():
        declared_dependencies = config.get("depends_on", [])

        if (
            not isinstance(declared_dependencies, list)
            or any(
                not isinstance(dep, str) or not dep.strip()
                for dep in declared_dependencies
            )
        ):
            raise ValueError(
                f"depends_on invalide pour l'objet Gold {key!r}."
            )

        if len(declared_dependencies) != len(set(declared_dependencies)):
            raise ValueError(
                f"Dépendance déclarée plusieurs fois pour l'objet Gold {key!r}."
            )

        dependencies[key] = declared_dependencies

        for dependency in declared_dependencies:
            if dependency not in configured_objects:
                raise ValueError(
                    f"Dépendance inconnue pour l'objet Gold {key!r} : "
                    f"{dependency!r}."
                )

            if dependency not in active_objects:
                raise ValueError(
                    f"Dépendance désactivée pour l'objet Gold {key!r} : "
                    f"{dependency!r} doit être activée."
                )

            dependents[dependency].append(key)
            in_degree[key] += 1

    # 3. Tri topologique avec load_order comme priorité
    def sort_key(object_key: str) -> tuple[int, str]:
        return active_objects[object_key]["load_order"], object_key

    ready = sorted(
        [
            key for key, degree in in_degree.items()
            if degree == 0
        ],
        key=sort_key,
    )

    ordered_keys: list[str] = []

    while ready:
        current = ready.pop(0)
        ordered_keys.append(current)

        for dependent in dependents[current]:
            in_degree[dependent] -= 1

            if in_degree[dependent] == 0:
                ready.append(dependent)

        ready.sort(key=sort_key)

    # 4. Détecter les cycles
    if len(ordered_keys) != len(active_objects):
        cyclic_objects = sorted(
            key for key, degree in in_degree.items()
            if degree > 0
        )
        raise ValueError(
            "Cycle détecté dans les dépendances Gold : "
            f"{cyclic_objects}."
        )

    return {
        key: active_objects[key]
        for key in ordered_keys
    }


def build_snapshot(anchor_execution_id: uuid.UUID, dry_run: bool = False) -> int:
    config = load_configuration()
    settings = get_settings(config)
    logger.info("Construction Gold Cadastre | exécution d'ancrage=%s | dry_run=%s", anchor_execution_id, dry_run)

    context, executions = discover_and_validate_sources(anchor_execution_id, settings)
    
    validate_silver_layer_counts(executions, settings)
    
    definition_hash, definition_config = calculate_definition_identity(
        settings
    )
    source_fingerprint = calculate_source_fingerprint(
        executions
    )
    
    active_objects = {
        key: value for key, value in settings["gold_tables"].items()
        if value.get("enabled", True)
    }

    # Ordonnancement explicite des objets Gold.
    active_objects = order_gold_objects(
        active_objects=active_objects,
        all_objects=settings["gold_tables"],
    )

    for object_key, object_config in active_objects.items():
        source_layer = object_config["source_layer"]
        if source_layer not in executions:
            raise ValueError(f"Aucune exécution Silver trouvée pour l'objet Gold {object_key} ({source_layer}).")

    if dry_run:
        logger.info("DRY-RUN terminé : %d exécutions Silver validées, %d objets Gold activés.", len(executions), len(active_objects))
        for key, cfg in active_objects.items():
            logger.info("Objet prévu : %s -> %s via %s", key, cfg["table"], cfg["loader"])
        return 0

    validate_snapshot_identity(
        settings=settings,
        executions=executions,
        definition_hash=definition_hash,
        source_fingerprint=source_fingerprint,
        definition_config=definition_config,
    )

    snapshot_id = uuid.uuid4()
    # Le verrou est acquis AVANT la création du snapshot et conservé
    # jusqu'au passage READY ou FAILED.
    with snapshot_build_lock(settings, context):
        snapshot_created = False
        try:
            create_snapshot(
                context=context,
                executions=executions,
                settings=settings,
                definition_hash=definition_hash,
                source_fingerprint=source_fingerprint,
                definition_config=definition_config,
                snapshot_id=snapshot_id,
            )
            snapshot_created = True

            # Une seule transaction pour tous les objets Gold,
            # leurs métriques et le passage à READY.
            with get_connection() as connection, connection.cursor(row_factory=dict_row) as cursor:
                for object_key, object_config in active_objects.items():
                    loader_name = object_config["loader"]
                    source_execution = executions[object_config["source_layer"]]
                    metrics = LOADERS[loader_name](
                        cursor=cursor,
                        snapshot_id=snapshot_id,
                        object_key=object_key,
                        object_config=object_config,
                        source_execution=source_execution,
                        settings=settings,
                    )
                    record_snapshot_object(
                        cursor,
                        snapshot_id=snapshot_id,
                        object_name=object_config["table"],
                        metrics=metrics,
                        settings=settings,
                    )
                    logger.info(
                        "Objet Gold terminé : %s | %s lignes | réparées=%s",
                        object_config["table"],
                        metrics["records_written"],
                        metrics["records_repaired"],
                    )

                finalize_snapshot_ready(cursor, snapshot_id, settings)

        except Exception as exc:
            logger.exception(
                "Échec de construction du snapshot Gold %s",
                snapshot_id,
            )
            if snapshot_created:
                try:
                    mark_snapshot_failed(snapshot_id, str(exc), settings)
                except Exception:
                    logger.exception(
                        "Impossible de marquer le snapshot %s FAILED",
                        snapshot_id,
                    )
            raise

    logger.info("Snapshot Gold READY : %s | scope=%s | objets=%d", snapshot_id, context["scope_key"], len(active_objects))
    logger.info("Publication non effectuée : utiliser --publish-snapshot-id %s", snapshot_id)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Construction et publication des snapshots Gold Cadastre.")
    operation = parser.add_mutually_exclusive_group(required=True)
    operation.add_argument("--execution-id", help="UUID d'une exécution Silver SUCCESS servant d'ancrage au périmètre et au millésime.")
    operation.add_argument("--publish-snapshot-id", help="UUID d'un snapshot READY à publier.")
    parser.add_argument("--dry-run", action="store_true", help="Valide les sources et la configuration sans écrire en base.")
    args = parser.parse_args()

    try:
        settings = get_settings(load_configuration())
        if args.publish_snapshot_id:
            if args.dry_run:
                parser.error("--dry-run ne s'applique pas à une publication.")
            publish_snapshot(uuid.UUID(args.publish_snapshot_id), settings)
            return 0
        return build_snapshot(uuid.UUID(args.execution_id), dry_run=args.dry_run)
    except Exception:
        logger.exception("Opération Gold Cadastre en échec.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
