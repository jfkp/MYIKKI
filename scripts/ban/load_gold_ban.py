from __future__ import annotations

import argparse
import hashlib
import json
import logging
import re
import sys
import uuid
from datetime import date
from pathlib import Path
from typing import Any

import psycopg
from psycopg import sql
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from scripts.ban.config import load_ban_configuration
from scripts.common.database import get_connection_params


logger = logging.getLogger("ban-gold")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)

DOMAIN_NAME = "ban"
PUBLICATION_NAME = "referentiel_adresses"
DEFINITION_VERSION = "ban-gold-v1"
RESOURCE_NAME = "adresses"
EXPECTED_GOLD_TABLES = {
    "commune",
    "toponyme",
    "adresse",
    "parcelle",
    "adresse_parcelle",
}


def canonical_json(value: Any) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )


def sha256_json(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def get_database_config(config: dict[str, Any]) -> dict[str, Any]:
    params = get_connection_params()
    configured_database = config["storage"]["database"]
    if params.get("dbname") != configured_database:
        raise RuntimeError(
            "Incohérence DB_NAME / storage.database : "
            f"{params.get('dbname')} != {configured_database}"
        )
    params["application_name"] = "ban-load-gold"
    return params


def validate_config(config: dict[str, Any]) -> None:
    storage = config.get("storage", {})
    gold = storage.get("gold", {})
    if gold.get("schema") != "gold":
        raise ValueError("Cette version attend storage.gold.schema = 'gold'.")
    actual_tables = set(gold.get("tables", {}).keys())
    if actual_tables != EXPECTED_GOLD_TABLES:
        raise ValueError(
            f"Tables Gold attendues : {sorted(EXPECTED_GOLD_TABLES)} ; "
            f"reçues : {sorted(actual_tables)}"
        )
    if storage.get("silver", {}).get("schema") != "silver":
        raise ValueError("Cette version attend storage.silver.schema = 'silver'.")
    if storage.get("silver", {}).get("table") != "ban_adresse":
        raise ValueError("Cette version attend silver.ban_adresse.")
    snapshot_config = config.get("loading", {}).get("snapshot", {})
    if not snapshot_config.get("enabled", False):
        raise ValueError("La publication snapshot BAN doit être activée.")


def validate_snapshot_metadata_schema(conn: psycopg.Connection) -> None:
    """Vérifie le modèle de métadonnées Gold v2 avant construction/publication."""

    required_columns = {
        "gold_snapshot": {
            "snapshot_id", "domain_name", "publication_name", "scope_type",
            "scope_key", "vintage", "status", "definition_version",
            "definition_hash", "source_fingerprint", "definition_config",
            "started_at", "completed_at", "published_at", "error_message",
        },
        "gold_snapshot_control": {
            "domain_name", "publication_name", "scope_type", "scope_key",
            "active_snapshot_id", "updated_at",
        },
        "gold_snapshot_source": {
            "snapshot_id", "resource_name", "source_name", "execution_id",
            "dataset_version_id", "content_hash", "records_read",
            "records_loaded",
        },
        "gold_snapshot_object": {
            "snapshot_id", "object_name", "records_written",
            "records_rejected", "records_repaired",
        },
    }

    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT table_name, column_name
            FROM information_schema.columns
            WHERE table_schema = 'meta'
              AND table_name = ANY(%s)
            """,
            (list(required_columns),),
        )
        actual: dict[str, set[str]] = {
            table_name: set() for table_name in required_columns
        }
        for table_name, column_name in cur.fetchall():
            actual[table_name].add(column_name)

        missing = {
            table_name: sorted(columns - actual[table_name])
            for table_name, columns in required_columns.items()
            if columns - actual[table_name]
        }
        if missing:
            details = "; ".join(
                f"meta.{table}: colonnes absentes={columns}"
                for table, columns in sorted(missing.items())
            )
            raise RuntimeError(
                "Schéma de métadonnées Gold incompatible avec ce chargeur : "
                + details
            )

        expected_keys = {
            "gold_snapshot": {
                frozenset({
                    "snapshot_id", "domain_name", "publication_name",
                    "scope_type", "scope_key",
                })
            },
            "gold_snapshot_control": {
                frozenset({
                    "domain_name", "publication_name", "scope_type", "scope_key",
                })
            },
            "gold_snapshot_source": {
                frozenset({"snapshot_id", "resource_name"})
            },
            "gold_snapshot_object": {
                frozenset({"snapshot_id", "object_name"})
            },
        }

        for table_name, expected in expected_keys.items():
            cur.execute(
                """
                SELECT ARRAY_AGG(a.attname ORDER BY a.attname)
                FROM pg_constraint c
                CROSS JOIN LATERAL UNNEST(c.conkey) AS key(attnum)
                JOIN pg_attribute a
                  ON a.attrelid = c.conrelid
                 AND a.attnum = key.attnum
                WHERE c.conrelid = %s::regclass
                  AND c.contype IN ('p', 'u')
                GROUP BY c.oid
                """,
                (f"meta.{table_name}",),
            )
            actual_sets = {
                frozenset(row[0]) for row in cur.fetchall()
            }
            if not expected.issubset(actual_sets):
                raise RuntimeError(
                    f"Clé primaire/unique attendue absente sur meta.{table_name}. "
                    f"Clé(s) attendue(s)={sorted(map(sorted, expected))}; "
                    f"clés détectées={sorted(map(sorted, actual_sets))}."
                )

    logger.info("Schéma de métadonnées Gold v2 validé.")


def get_acquisition(
    conn: psycopg.Connection,
    acquisition_id: uuid.UUID,
) -> dict[str, Any]:
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            """
            SELECT
                acquisition_id,
                source_name,
                vintage,
                scope_type,
                scope_codes,
                acquisition_status,
                started_at,
                completed_at
            FROM meta.acquisition
            WHERE acquisition_id = %s
            """,
            (acquisition_id,),
        )
        acquisition = cur.fetchone()
    if acquisition is None:
        raise ValueError(f"Acquisition introuvable : {acquisition_id}")
    if acquisition["source_name"] != DOMAIN_NAME:
        raise ValueError(
            f"L'acquisition {acquisition_id} appartient à la source "
            f"{acquisition['source_name']!r}, pas à {DOMAIN_NAME!r}."
        )
    if acquisition["acquisition_status"] != "SUCCESS":
        raise ValueError(
            "Gold refuse une acquisition qui n'est pas entièrement SUCCESS : "
            f"statut={acquisition['acquisition_status']}. "
            "Une acquisition PARTIAL doit être complétée avant publication."
        )
    return dict(acquisition)


def normalize_scope_codes(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except json.JSONDecodeError:
            value = [value]
    if not isinstance(value, (list, tuple)):
        raise ValueError(f"scope_codes doit être une liste JSON : {value!r}")
    return sorted({str(item).strip().upper() for item in value if str(item).strip()})


def resolve_snapshot_scope(acquisition: dict[str, Any], sources: list[dict[str, Any]]) -> tuple[str, str]:
    parent_scope_type = str(acquisition["scope_type"]).strip().lower()
    expected_codes = normalize_scope_codes(acquisition["scope_codes"])
    actual_codes = sorted({str(row["scope_code"]).strip().upper() for row in sources})

    if parent_scope_type == "department":
        if any(
            row["scope_type"] != "department" or row["country_code"] != "FR"
            for row in sources
        ):
            raise RuntimeError(
                "Les sources d'une acquisition départementale BAN doivent être "
                "FR/department."
            )
        if not expected_codes:
            raise ValueError("L'acquisition départementale ne contient aucun scope_code.")
        if expected_codes != actual_codes:
            raise RuntimeError(
                "Périmètre incomplet : codes attendus="
                f"{expected_codes}, codes Silver SUCCESS={actual_codes}."
            )
        if len(expected_codes) == 1:
            return "department", f"department:{expected_codes[0]}"
        return "department_set", "departments:" + ",".join(expected_codes)

    if parent_scope_type == "country":
        if any(
            row["scope_type"] != "country" or row["country_code"] != "FR"
            for row in sources
        ):
            raise RuntimeError(
                "La source d'une acquisition nationale BAN doit être FR/country."
            )
        if expected_codes != ["FR"] or actual_codes != ["FR"]:
            raise RuntimeError(
                "Une acquisition nationale BAN doit porter exactement le scope FR. "
                f"Attendu=['FR'], trouvé acquisition={expected_codes}, sources={actual_codes}."
            )
        return "country", "country:FR"

    raise ValueError(
        f"Type de périmètre BAN non pris en charge pour Gold : {parent_scope_type!r}"
    )


def resolve_sources(
    conn: psycopg.Connection,
    acquisition: dict[str, Any],
    resource_name: str = RESOURCE_NAME,
) -> list[dict[str, Any]]:
    """Résout une exécution Silver SUCCESS récente par association de l'acquisition."""
    query = """
        SELECT
            ad.acquisition_dataset_id,
            ad.acquisition_id,
            ad.resource_name,
            ad.country_code,
            ad.scope_type,
            ad.scope_code,
            ad.acquisition_status AS dataset_status,
            ad.dataset_version_id AS association_dataset_version_id,
            ad.sha256 AS association_sha256,
            ad.file_size_bytes AS association_file_size,
            ad.bronze_path AS association_bronze_path,
            dv.dataset_version_id,
            dv.source_name AS version_source_name,
            dv.resource_name AS version_resource_name,
            dv.country_code AS version_country_code,
            dv.scope_type AS version_scope_type,
            dv.scope_code AS version_scope_code,
            dv.vintage AS version_vintage,
            dv.file_format,
            dv.compression AS version_compression,
            dv.content_hash,
            dv.file_size_bytes AS version_file_size,
            dv.bronze_path AS version_bronze_path,
            co.sha256 AS object_sha256,
            co.storage_path,
            co.file_size_bytes AS object_file_size,
            co.compression AS object_compression,
            ie.execution_id,
            ie.status AS execution_status,
            ie.records_read,
            ie.records_loaded,
            ie.started_at AS execution_started_at,
            ie.completed_at AS execution_completed_at
        FROM meta.acquisition_dataset ad
        LEFT JOIN meta.dataset_version dv
          ON dv.dataset_version_id = ad.dataset_version_id
        LEFT JOIN meta.content_object co
          ON co.sha256 = dv.content_hash
        LEFT JOIN LATERAL (
            SELECT
                e.execution_id,
                e.status,
                e.records_read,
                e.records_loaded,
                e.started_at,
                e.completed_at
            FROM meta.ingestion_execution e
            WHERE e.acquisition_dataset_id = ad.acquisition_dataset_id
              AND e.status = 'SUCCESS'
            ORDER BY e.completed_at DESC NULLS LAST, e.started_at DESC
            LIMIT 1
        ) ie ON TRUE
        WHERE ad.acquisition_id = %s
          AND ad.resource_name = %s
        ORDER BY ad.country_code, ad.scope_type, ad.scope_code
    """
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(query, (acquisition["acquisition_id"], resource_name))
        rows = [dict(row) for row in cur.fetchall()]

    if not rows:
        raise RuntimeError(
            f"Aucune association {resource_name!r} trouvée pour "
            f"l'acquisition {acquisition['acquisition_id']}."
        )

    errors: list[str] = []
    seen_source_labels: set[str] = set()
    for row in rows:
        label = f"{row['resource_name']}:{row['scope_type']}:{row['scope_code']}"
        if label in seen_source_labels:
            errors.append(f"Identité source dupliquée dans gold_snapshot_source : {label}")
        seen_source_labels.add(label)

        if row["dataset_status"] != "SUCCESS":
            errors.append(f"{label}: acquisition_dataset={row['dataset_status']}")
        if row["dataset_version_id"] is None or row["execution_id"] is None:
            errors.append(f"{label}: dataset_version ou exécution Silver SUCCESS absente")
        if row["execution_status"] != "SUCCESS":
            errors.append(f"{label}: exécution Silver={row['execution_status']}")
        if row["content_hash"] is None or row["object_sha256"] != row["content_hash"]:
            errors.append(f"{label}: objet Content Store absent ou hash incohérent")
        if row["association_sha256"] != row["content_hash"]:
            errors.append(f"{label}: SHA-256 association différent de dataset_version")
        if row["association_file_size"] != row["version_file_size"]:
            errors.append(f"{label}: taille association différente de dataset_version")
        if row["object_file_size"] != row["version_file_size"]:
            errors.append(f"{label}: taille Content Store différente de dataset_version")
        if row["association_bronze_path"] != row["version_bronze_path"]:
            errors.append(f"{label}: chemin association différent de dataset_version")
        if row["storage_path"] != row["version_bronze_path"]:
            errors.append(f"{label}: storage_path différent de dataset_version.bronze_path")
        if row["object_compression"] != row["version_compression"]:
            errors.append(f"{label}: compression Content Store différente de dataset_version")
        if row["version_source_name"] != acquisition["source_name"]:
            errors.append(f"{label}: source_name incohérent")
        if row["version_resource_name"] != row["resource_name"]:
            errors.append(f"{label}: resource_name incohérent")
        if row["version_country_code"] != row["country_code"]:
            errors.append(f"{label}: country_code incohérent")
        if row["version_scope_type"] != row["scope_type"]:
            errors.append(f"{label}: scope_type incohérent")
        if row["version_scope_code"] != row["scope_code"]:
            errors.append(f"{label}: scope_code incohérent")
        if row["records_read"] is None or row["records_loaded"] is None:
            errors.append(f"{label}: compteurs Silver absents")
        elif row["records_read"] != row["records_loaded"]:
            errors.append(
                f"{label}: records_read={row['records_read']} != "
                f"records_loaded={row['records_loaded']}"
            )
        elif row["records_loaded"] <= 0:
            errors.append(f"{label}: aucune ligne Silver chargée")

        storage_path = row.get("storage_path")
        if storage_path:
            path = Path(storage_path)
            if not path.is_file():
                errors.append(f"{label}: fichier Content Store introuvable : {storage_path}")
            elif path.stat().st_size != row["object_file_size"]:
                errors.append(f"{label}: taille physique Content Store incohérente")

        row["source_label"] = label

    if errors:
        raise RuntimeError("Sources Silver/Gold incohérentes :\n- " + "\n- ".join(errors))

    resolve_snapshot_scope(acquisition, rows)
    return rows


def build_snapshot_definition(
    config: dict[str, Any],
    acquisition: dict[str, Any],
    sources: list[dict[str, Any]],
    scope_type: str,
    scope_key: str,
) -> tuple[str, str, dict[str, Any]]:
    gold_definition = config["storage"]["gold"]
    definition_config = {
        "definition_version": DEFINITION_VERSION,
        "domain_name": DOMAIN_NAME,
        "publication_name": PUBLICATION_NAME,
        "scope_type": scope_type,
        "scope_key": scope_key,
        "acquisition_id": str(acquisition["acquisition_id"]),
        "requested_vintage": str(acquisition["vintage"] or ""),
        "gold": gold_definition,
    }
    definition_hash = sha256_json(
        {
            "definition_version": DEFINITION_VERSION,
            "gold": gold_definition,
        }
    )
    fingerprint_sources = [
        {
            "resource_name": row["resource_name"],
            "scope_type": row["scope_type"],
            "scope_code": row["scope_code"],
            "execution_id": str(row["execution_id"]),
            "dataset_version_id": row["dataset_version_id"],
            "content_hash": row["content_hash"],
            "records_read": row["records_read"],
            "records_loaded": row["records_loaded"],
        }
        for row in sorted(sources, key=lambda item: (item["scope_type"], item["scope_code"]))
    ]
    source_fingerprint = sha256_json(fingerprint_sources)
    return definition_hash, source_fingerprint, definition_config


def parse_snapshot_vintage(value: Any) -> date | None:
    if value is None:
        return None
    if isinstance(value, date):
        return value
    text_value = str(value).strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text_value):
        return date.fromisoformat(text_value)
    # BAN 'latest' est un alias mobile, pas une date de millésime.
    return None


def ensure_control_row(
    conn: psycopg.Connection,
    scope_type: str,
    scope_key: str,
) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO meta.gold_snapshot_control (
                domain_name, publication_name, scope_type, scope_key,
                active_snapshot_id, updated_at
            )
            VALUES (%s, %s, %s, %s, NULL, clock_timestamp())
            ON CONFLICT (domain_name, publication_name, scope_type, scope_key)
            DO NOTHING
            """,
            (DOMAIN_NAME, PUBLICATION_NAME, scope_type, scope_key),
        )


def create_snapshot(
    conn: psycopg.Connection,
    snapshot_id: uuid.UUID,
    acquisition: dict[str, Any],
    sources: list[dict[str, Any]],
    scope_type: str,
    scope_key: str,
    definition_hash: str,
    source_fingerprint: str,
    definition_config: dict[str, Any],
) -> None:
    ensure_control_row(conn, scope_type, scope_key)
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO meta.gold_snapshot (
                snapshot_id,
                domain_name,
                publication_name,
                scope_type,
                scope_key,
                vintage,
                status,
                started_at,
                completed_at,
                published_at,
                definition_version,
                definition_hash,
                source_fingerprint,
                definition_config
            )
            VALUES (
                %s, %s, %s, %s, %s, %s, 'BUILDING',
                clock_timestamp(), NULL, NULL, %s, %s, %s, %s
            )
            """,
            (
                snapshot_id,
                DOMAIN_NAME,
                PUBLICATION_NAME,
                scope_type,
                scope_key,
                parse_snapshot_vintage(acquisition["vintage"]),
                DEFINITION_VERSION,
                definition_hash,
                source_fingerprint,
                Jsonb(definition_config),
            ),
        )
        for row in sources:
            cur.execute(
                """
                INSERT INTO meta.gold_snapshot_source (
                    snapshot_id,
                    resource_name,
                    source_name,
                    execution_id,
                    dataset_version_id,
                    content_hash,
                    records_read,
                    records_loaded
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    snapshot_id,
                    row["source_label"],
                    DOMAIN_NAME,
                    row["execution_id"],
                    row["dataset_version_id"],
                    row["content_hash"],
                    row["records_read"],
                    row["records_loaded"],
                ),
            )
    conn.commit()
    logger.info(
        "Snapshot BUILDING créé : %s | identité=%s/%s/%s/%s | sources=%s",
        snapshot_id,
        DOMAIN_NAME,
        PUBLICATION_NAME,
        scope_type,
        scope_key,
        len(sources),
    )


def lock_snapshot_control(
    conn: psycopg.Connection,
    scope_type: str,
    scope_key: str,
) -> uuid.UUID | None:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT active_snapshot_id
            FROM meta.gold_snapshot_control
            WHERE domain_name = %s
              AND publication_name = %s
              AND scope_type = %s
              AND scope_key = %s
            FOR UPDATE
            """,
            (DOMAIN_NAME, PUBLICATION_NAME, scope_type, scope_key),
        )
        row = cur.fetchone()
    if row is None:
        raise RuntimeError("Ligne de contrôle Gold BAN introuvable.")
    return row[0]


def execution_ids(sources: list[dict[str, Any]]) -> list[uuid.UUID]:
    return [row["execution_id"] for row in sources]


def load_communes(
    conn: psycopg.Connection,
    snapshot_id: uuid.UUID,
    source_execution_ids: list[uuid.UUID],
) -> int:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO gold.commune
                (snapshot_id, code_insee, id_ban_commune, nom_commune)
            SELECT
                %s,
                NULLIF(BTRIM(s.code_insee), ''),
                MAX(NULLIF(BTRIM(s.id_ban_commune), '')),
                MAX(NULLIF(BTRIM(s.nom_commune), ''))
            FROM silver.ban_adresse s
            WHERE s.execution_id = ANY(%s)
              AND NULLIF(BTRIM(s.code_insee), '') IS NOT NULL
            GROUP BY NULLIF(BTRIM(s.code_insee), '')
            """,
            (snapshot_id, source_execution_ids),
        )
        count = cur.rowcount
    logger.info("Communes chargées : %s", count)
    return count


def load_toponymes(
    conn: psycopg.Connection,
    snapshot_id: uuid.UUID,
    source_execution_ids: list[uuid.UUID],
) -> int:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO gold.toponyme
                (snapshot_id, id_ban_toponyme, id_fantoir, nom_voie, commune_id)
            SELECT DISTINCT ON (NULLIF(BTRIM(s.id_ban_toponyme), ''))
                %s,
                NULLIF(BTRIM(s.id_ban_toponyme), ''),
                NULLIF(BTRIM(s.id_fantoir), ''),
                NULLIF(BTRIM(s.nom_voie), ''),
                c.commune_id
            FROM silver.ban_adresse s
            LEFT JOIN gold.commune c
              ON c.snapshot_id = %s
             AND c.code_insee = NULLIF(BTRIM(s.code_insee), '')
            WHERE s.execution_id = ANY(%s)
              AND NULLIF(BTRIM(s.id_ban_toponyme), '') IS NOT NULL
            ORDER BY
                NULLIF(BTRIM(s.id_ban_toponyme), ''),
                (NULLIF(BTRIM(s.code_insee), '') IS NULL),
                NULLIF(BTRIM(s.code_insee), ''),
                NULLIF(BTRIM(s.id_fantoir), ''),
                NULLIF(BTRIM(s.nom_voie), '')
            """,
            (snapshot_id, snapshot_id, source_execution_ids),
        )
        count = cur.rowcount
    logger.info("Toponymes chargés : %s", count)
    return count


def load_adresses(
    conn: psycopg.Connection,
    snapshot_id: uuid.UUID,
    source_execution_ids: list[uuid.UUID],
) -> int:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO gold.adresse (
                snapshot_id, id_ban_adresse, source_execution_id, source_row_number,
                commune_id, toponyme_id, numero, rep, nom_voie, code_postal,
                code_insee_ancienne_commune, nom_ancienne_commune, alias, nom_ld,
                libelle_acheminement, nom_afnor, id_fantoir, lon, lat, x, y,
                type_position, source_position, source_nom_voie,
                certification_commune
            )
            SELECT
                %s,
                NULLIF(BTRIM(s.id_ban_adresse), ''),
                s.execution_id,
                s.source_row_number,
                c.commune_id,
                t.toponyme_id,
                s.numero, s.rep, s.nom_voie, s.code_postal,
                s.code_insee_ancienne_commune, s.nom_ancienne_commune,
                s.alias, s.nom_ld, s.libelle_acheminement, s.nom_afnor,
                s.id_fantoir, s.lon, s.lat, s.x, s.y,
                s.type_position, s.source_position, s.source_nom_voie,
                s.certification_commune
            FROM silver.ban_adresse s
            LEFT JOIN gold.commune c
              ON c.snapshot_id = %s
             AND c.code_insee = NULLIF(BTRIM(s.code_insee), '')
            LEFT JOIN gold.toponyme t
              ON t.snapshot_id = %s
             AND t.id_ban_toponyme = NULLIF(BTRIM(s.id_ban_toponyme), '')
            WHERE s.execution_id = ANY(%s)
            ORDER BY s.execution_id, s.source_row_number
            """,
            (snapshot_id, snapshot_id, snapshot_id, source_execution_ids),
        )
        count = cur.rowcount
    logger.info("Adresses chargées : %s", count)
    return count


def load_parcelles(
    conn: psycopg.Connection,
    snapshot_id: uuid.UUID,
    source_execution_ids: list[uuid.UUID],
) -> int:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO gold.parcelle (snapshot_id, reference_cadastrale)
            SELECT DISTINCT
                %s,
                BTRIM(ref.reference_cadastrale)
            FROM silver.ban_adresse s
            CROSS JOIN LATERAL
                UNNEST(STRING_TO_ARRAY(COALESCE(s.cad_parcelles, ''), '|'))
                AS ref(reference_cadastrale)
            WHERE s.execution_id = ANY(%s)
              AND NULLIF(BTRIM(ref.reference_cadastrale), '') IS NOT NULL
            ORDER BY BTRIM(ref.reference_cadastrale)
            """,
            (snapshot_id, source_execution_ids),
        )
        count = cur.rowcount
    logger.info("Parcelles chargées : %s", count)
    return count


def load_adresse_parcelles(
    conn: psycopg.Connection,
    snapshot_id: uuid.UUID,
    source_execution_ids: list[uuid.UUID],
) -> int:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO gold.adresse_parcelle
                (snapshot_id, adresse_id, parcelle_id)
            SELECT DISTINCT
                %s,
                a.adresse_id,
                p.parcelle_id
            FROM silver.ban_adresse s
            JOIN gold.adresse a
              ON a.snapshot_id = %s
             AND a.source_execution_id = s.execution_id
             AND a.source_row_number = s.source_row_number
            CROSS JOIN LATERAL
                UNNEST(STRING_TO_ARRAY(COALESCE(s.cad_parcelles, ''), '|'))
                AS ref(reference_cadastrale)
            JOIN gold.parcelle p
              ON p.snapshot_id = %s
             AND p.reference_cadastrale = BTRIM(ref.reference_cadastrale)
            WHERE s.execution_id = ANY(%s)
              AND NULLIF(BTRIM(ref.reference_cadastrale), '') IS NOT NULL
            """,
            (snapshot_id, snapshot_id, snapshot_id, source_execution_ids),
        )
        count = cur.rowcount
    logger.info("Relations adresse-parcelle chargées : %s", count)
    return count


def check_source_duplicates(
    conn: psycopg.Connection,
    source_execution_ids: list[uuid.UUID],
) -> None:
    """Refuse les doublons qui violeraient les clés uniques Gold."""
    checks = [
        (
            "identifiants BAN adresse",
            """
            SELECT NULLIF(BTRIM(id_ban_adresse), '') AS id_ban_adresse,
                   COUNT(*) AS occurrences
            FROM silver.ban_adresse
            WHERE execution_id = ANY(%s)
              AND NULLIF(BTRIM(id_ban_adresse), '') IS NOT NULL
            GROUP BY NULLIF(BTRIM(id_ban_adresse), '')
            HAVING COUNT(*) > 1
            ORDER BY occurrences DESC
            LIMIT 10
            """,
        ),
        (
            "codes INSEE associés à plusieurs identifiants BAN commune",
            """
            SELECT BTRIM(code_insee) AS code_insee,
                   COUNT(DISTINCT NULLIF(BTRIM(id_ban_commune), '')) AS ids
            FROM silver.ban_adresse
            WHERE execution_id = ANY(%s)
              AND NULLIF(BTRIM(code_insee), '') IS NOT NULL
            GROUP BY BTRIM(code_insee)
            HAVING COUNT(DISTINCT NULLIF(BTRIM(id_ban_commune), '')) > 1
            ORDER BY code_insee
            LIMIT 10
            """,
        ),
        (
            "identifiants BAN commune associés à plusieurs codes INSEE",
            """
            SELECT BTRIM(id_ban_commune) AS id_ban_commune,
                   COUNT(DISTINCT NULLIF(BTRIM(code_insee), '')) AS codes_insee
            FROM silver.ban_adresse
            WHERE execution_id = ANY(%s)
              AND NULLIF(BTRIM(id_ban_commune), '') IS NOT NULL
            GROUP BY BTRIM(id_ban_commune)
            HAVING COUNT(DISTINCT NULLIF(BTRIM(code_insee), '')) > 1
            ORDER BY id_ban_commune
            LIMIT 10
            """,
        ),
    ]
    errors: list[str] = []
    with conn.cursor() as cur:
        for label, query in checks:
            cur.execute(query, (source_execution_ids,))
            rows = cur.fetchall()
            if rows:
                errors.append(f"{label} : {rows}")
    if errors:
        raise RuntimeError(
            "Contrôles préalables Gold en échec. Aucune promotion en ACTIVE effectuée :\n- "
            + "\n- ".join(errors)
        )


def collect_counts(conn: psycopg.Connection, snapshot_id: uuid.UUID) -> dict[str, int]:
    counts: dict[str, int] = {}
    with conn.cursor() as cur:
        for table_name in sorted(EXPECTED_GOLD_TABLES):
            query = sql.SQL("SELECT COUNT(*) FROM gold.{} WHERE snapshot_id = %s").format(
                sql.Identifier(table_name)
            )
            cur.execute(query, (snapshot_id,))
            counts[table_name] = cur.fetchone()[0]
    return counts


def record_snapshot_objects(
    conn: psycopg.Connection,
    snapshot_id: uuid.UUID,
    counts: dict[str, int],
) -> None:
    with conn.cursor() as cur:
        for object_name, records_written in counts.items():
            cur.execute(
                """
                INSERT INTO meta.gold_snapshot_object (
                    snapshot_id, object_name, records_written,
                    records_rejected, records_repaired
                )
                VALUES (%s, %s, %s, 0, 0)
                """,
                (snapshot_id, object_name, records_written),
            )


def run_quality_checks(
    conn: psycopg.Connection,
    snapshot_id: uuid.UUID,
    source_execution_ids: list[uuid.UUID],
    expected_silver_count: int,
    counts: dict[str, int],
) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM silver.ban_adresse
            WHERE execution_id = ANY(%s)
            """,
            (source_execution_ids,),
        )
        actual_silver_count = cur.fetchone()[0]

        if actual_silver_count != expected_silver_count:
            raise RuntimeError(
                "Contrôle KO : nombre de lignes Silver différent des compteurs sources "
                f"({actual_silver_count} != {expected_silver_count})."
            )
        if counts["adresse"] != expected_silver_count:
            raise RuntimeError(
                "Contrôle KO : nombre d'adresses Gold différent de Silver "
                f"({counts['adresse']} != {expected_silver_count})."
            )
        if counts["commune"] == 0 or counts["adresse"] == 0:
            raise RuntimeError("Contrôle KO : commune ou adresse absente de Gold.")

        cur.execute(
            """
            SELECT COUNT(*)
            FROM silver.ban_adresse s
            WHERE s.execution_id = ANY(%s)
              AND NULLIF(BTRIM(s.code_insee), '') IS NOT NULL
              AND NOT EXISTS (
                  SELECT 1
                  FROM gold.commune c
                  WHERE c.snapshot_id = %s
                    AND c.code_insee = NULLIF(BTRIM(s.code_insee), '')
              )
            """,
            (source_execution_ids, snapshot_id),
        )
        missing_communes = cur.fetchone()[0]
        if missing_communes:
            raise RuntimeError(
                f"Contrôle KO : {missing_communes} lignes Silver ont un code_insee "
                "non représenté dans Gold."
            )

        cur.execute(
            """
            SELECT COUNT(*)
            FROM gold.adresse a
            WHERE a.snapshot_id = %s
              AND a.toponyme_id IS NOT NULL
              AND NOT EXISTS (
                  SELECT 1
                  FROM gold.toponyme t
                  WHERE t.snapshot_id = a.snapshot_id
                    AND t.toponyme_id = a.toponyme_id
              )
            """,
            (snapshot_id,),
        )
        orphan_toponyms = cur.fetchone()[0]
        if orphan_toponyms:
            raise RuntimeError(
                f"Contrôle KO : {orphan_toponyms} adresses référencent un toponyme absent."
            )

        cur.execute(
            """
            SELECT COUNT(*)
            FROM gold.adresse a
            WHERE a.snapshot_id = %s
              AND a.commune_id IS NOT NULL
              AND NOT EXISTS (
                  SELECT 1
                  FROM gold.commune c
                  WHERE c.snapshot_id = a.snapshot_id
                    AND c.commune_id = a.commune_id
              )
            """,
            (snapshot_id,),
        )
        orphan_communes = cur.fetchone()[0]
        if orphan_communes:
            raise RuntimeError(
                f"Contrôle KO : {orphan_communes} adresses référencent une commune absente."
            )

    logger.info(
        "Contrôles de cohérence validés : Silver=%s, Gold.adresse=%s.",
        expected_silver_count,
        counts["adresse"],
    )


def finalize_snapshot_ready(
    conn: psycopg.Connection,
    snapshot_id: uuid.UUID,
) -> None:
    """Finalise la construction sans publier le snapshot."""
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT object_name
            FROM meta.gold_snapshot_object
            WHERE snapshot_id = %s
            """,
            (snapshot_id,),
        )
        actual_objects = {row[0] for row in cur.fetchall()}

    missing = EXPECTED_GOLD_TABLES - actual_objects
    unexpected = actual_objects - EXPECTED_GOLD_TABLES
    if missing or unexpected:
        raise RuntimeError(
            "Inventaire des objets Gold incomplet : "
            f"manquants={sorted(missing)}, inattendus={sorted(unexpected)}"
        )

    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE meta.gold_snapshot
            SET status = 'READY',
                completed_at = clock_timestamp(),
                published_at = NULL,
                error_message = NULL
            WHERE snapshot_id = %s
              AND domain_name = %s
              AND publication_name = %s
              AND status = 'BUILDING'
            """,
            (snapshot_id, DOMAIN_NAME, PUBLICATION_NAME),
        )
        if cur.rowcount != 1:
            raise RuntimeError(
                f"Transition BUILDING -> READY impossible pour {snapshot_id}."
            )

    logger.info("Snapshot Gold BAN READY : %s | publication non effectuée.", snapshot_id)


def publish_snapshot(
    conn: psycopg.Connection,
    snapshot_id: uuid.UUID,
) -> uuid.UUID | None:
    """Publie atomiquement un snapshot BAN READY et bascule son pointeur."""
    # Lire l'identité avant de verrouiller la ligne de contrôle.
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            """
            SELECT
                snapshot_id,
                domain_name,
                publication_name,
                scope_type,
                scope_key,
                status
            FROM meta.gold_snapshot
            WHERE snapshot_id = %s
            """,
            (snapshot_id,),
        )
        target = cur.fetchone()

    if target is None:
        raise ValueError(f"Snapshot Gold BAN introuvable : {snapshot_id}")

    identity = (
        target["domain_name"],
        target["publication_name"],
        target["scope_type"],
        target["scope_key"],
    )
    if identity[0] != DOMAIN_NAME or identity[1] != PUBLICATION_NAME:
        raise ValueError(
            "Le snapshot ne correspond pas à la publication BAN attendue : "
            f"domain/publication={identity[0:2]!r}."
        )
    if any(not str(value).strip() for value in identity):
        raise ValueError(f"Identité de publication incomplète : {identity!r}")

    # Créer si nécessaire puis verrouiller uniquement le contrôle de cette identité.
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO meta.gold_snapshot_control (
                domain_name, publication_name, scope_type, scope_key,
                active_snapshot_id, updated_at
            )
            VALUES (%s, %s, %s, %s, NULL, clock_timestamp())
            ON CONFLICT (domain_name, publication_name, scope_type, scope_key)
            DO NOTHING
            """,
            identity,
        )

    previous_snapshot_id = lock_snapshot_control(
        conn,
        target["scope_type"],
        target["scope_key"],
    )

    # Relire/verrouiller la cible après le verrou de contrôle.
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            """
            SELECT status, completed_at, published_at
            FROM meta.gold_snapshot
            WHERE snapshot_id = %s
              AND domain_name = %s
              AND publication_name = %s
              AND scope_type = %s
              AND scope_key = %s
            FOR UPDATE
            """,
            (snapshot_id, *identity),
        )
        locked_target = cur.fetchone()

    if locked_target is None:
        raise RuntimeError(
            f"L'identité du snapshot {snapshot_id} a changé pendant la publication."
        )

    # Publication idempotente uniquement si le pointeur et le statut concordent.
    if previous_snapshot_id == snapshot_id:
        if locked_target["status"] != "ACTIVE":
            raise RuntimeError(
                "Le pointeur désigne le snapshot cible mais son statut n'est pas ACTIVE."
            )
        logger.info("Snapshot BAN déjà publié et actif : %s", snapshot_id)
        return previous_snapshot_id

    if locked_target["status"] != "READY":
        raise ValueError(
            "Seul un snapshot READY peut être publié "
            f"(snapshot={snapshot_id}, statut={locked_target['status']!r})."
        )
    if locked_target["completed_at"] is None:
        raise ValueError(f"Le snapshot READY {snapshot_id} n'a pas de completed_at.")
    if locked_target["published_at"] is not None:
        raise ValueError(
            f"Le snapshot READY {snapshot_id} possède déjà un published_at."
        )

    if previous_snapshot_id is not None:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE meta.gold_snapshot
                SET status = 'RETIRED'
                WHERE snapshot_id = %s
                  AND domain_name = %s
                  AND publication_name = %s
                  AND scope_type = %s
                  AND scope_key = %s
                  AND status = 'ACTIVE'
                """,
                (previous_snapshot_id, *identity),
            )
            if cur.rowcount != 1:
                raise RuntimeError(
                    "Le snapshot précédemment actif est absent ou son statut "
                    f"n'est pas ACTIVE : {previous_snapshot_id}"
                )

    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE meta.gold_snapshot
            SET status = 'ACTIVE',
                published_at = clock_timestamp(),
                error_message = NULL
            WHERE snapshot_id = %s
              AND domain_name = %s
              AND publication_name = %s
              AND scope_type = %s
              AND scope_key = %s
              AND status = 'READY'
            """,
            (snapshot_id, *identity),
        )
        if cur.rowcount != 1:
            raise RuntimeError(f"Transition READY -> ACTIVE impossible pour {snapshot_id}.")

        cur.execute(
            """
            UPDATE meta.gold_snapshot_control
            SET active_snapshot_id = %s,
                updated_at = clock_timestamp()
            WHERE domain_name = %s
              AND publication_name = %s
              AND scope_type = %s
              AND scope_key = %s
            """,
            (snapshot_id, *identity),
        )
        if cur.rowcount != 1:
            raise RuntimeError(f"Mise à jour du pointeur BAN impossible pour {identity!r}.")

    logger.info(
        "Snapshot BAN publié : %s | ancien snapshot=%s | identité=%s",
        snapshot_id,
        previous_snapshot_id,
        identity,
    )
    return previous_snapshot_id


def mark_snapshot_failed(
    conn: psycopg.Connection,
    snapshot_id: uuid.UUID,
    error_message: str,
) -> None:
    try:
        conn.rollback()
        with conn.transaction():
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE meta.gold_snapshot
                    SET status = 'FAILED',
                        completed_at = clock_timestamp(),
                        error_message = %s
                    WHERE snapshot_id = %s
                      AND status IN ('BUILDING', 'READY')
                    """,
                    (error_message[:10000], snapshot_id),
                )
        logger.error("Snapshot marqué FAILED : %s", snapshot_id)
    except Exception:
        logger.exception("Impossible de marquer le snapshot FAILED : %s", snapshot_id)


def dry_run_report(
    acquisition: dict[str, Any],
    sources: list[dict[str, Any]],
    scope_type: str,
    scope_key: str,
) -> None:
    total_rows = sum(int(row["records_loaded"]) for row in sources)
    report = {
        "mode": "dry-run",
        "acquisition_id": str(acquisition["acquisition_id"]),
        "acquisition_status": acquisition["acquisition_status"],
        "domain_name": DOMAIN_NAME,
        "publication_name": PUBLICATION_NAME,
        "scope_type": scope_type,
        "scope_key": scope_key,
        "requested_vintage": str(acquisition["vintage"] or ""),
        "source_count": len(sources),
        "expected_silver_rows": total_rows,
        "sources": [
            {
                "source_label": row["source_label"],
                "execution_id": str(row["execution_id"]),
                "dataset_version_id": row["dataset_version_id"],
                "content_hash": row["content_hash"],
                "records_read": row["records_read"],
                "records_loaded": row["records_loaded"],
                "storage_path": row["storage_path"],
            }
            for row in sources
        ],
        "writes_performed": False,
    }
    logger.info("Simulation Gold BAN :\n%s", json.dumps(report, ensure_ascii=False, indent=2))


def execute_snapshot(
    conn: psycopg.Connection,
    snapshot_id: uuid.UUID,
    sources: list[dict[str, Any]],
) -> dict[str, int]:
    source_execution_ids = execution_ids(sources)
    expected_silver_count = sum(int(row["records_loaded"]) for row in sources)

    check_source_duplicates(conn, source_execution_ids)
    load_communes(conn, snapshot_id, source_execution_ids)
    load_toponymes(conn, snapshot_id, source_execution_ids)
    load_adresses(conn, snapshot_id, source_execution_ids)
    load_parcelles(conn, snapshot_id, source_execution_ids)
    load_adresse_parcelles(conn, snapshot_id, source_execution_ids)

    counts = collect_counts(conn, snapshot_id)
    run_quality_checks(
        conn,
        snapshot_id,
        source_execution_ids,
        expected_silver_count,
        counts,
    )
    record_snapshot_objects(conn, snapshot_id, counts)
    finalize_snapshot_ready(conn, snapshot_id)
    return counts


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Construit un snapshot Gold BAN READY ou publie séparément "
            "un snapshot READY."
        )
    )
    operation = parser.add_mutually_exclusive_group(required=True)
    operation.add_argument(
        "--acquisition-id",
        help="Construit un snapshot à partir de toutes les exécutions Silver SUCCESS de l'acquisition.",
    )
    operation.add_argument(
        "--publish-snapshot-id",
        help="Publie un snapshot BAN déjà au statut READY.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Résout les sources et valide les métadonnées sans créer de snapshot ni écrire dans Gold.",
    )
    args = parser.parse_args()
    if args.publish_snapshot_id and args.dry_run:
        parser.error("--dry-run ne s'applique pas à une opération de publication.")
    return args


def main() -> int:
    args = parse_args()
    conn: psycopg.Connection | None = None
    snapshot_id = uuid.uuid4()
    snapshot_created = False

    try:
        config = load_ban_configuration()
        validate_config(config)
        db_config = get_database_config(config)
        if args.publish_snapshot_id:
            db_config["application_name"] = "ban-publish-gold"

        conn = psycopg.connect(**db_config)
        validate_snapshot_metadata_schema(conn)

        # Publication distincte : aucun chargement Gold n'est exécuté ici.
        if args.publish_snapshot_id:
            snapshot_id = uuid.UUID(args.publish_snapshot_id)
            # Terminer la transaction de lecture du contrôle de schéma avant
            # d'ouvrir la transaction atomique de publication.
            conn.commit()
            with conn.transaction():
                publish_snapshot(conn, snapshot_id)
            logger.info("SNAPSHOT GOLD BAN PUBLIÉ : %s", snapshot_id)
            return 0

        acquisition_id = uuid.UUID(args.acquisition_id)
        acquisition = get_acquisition(conn, acquisition_id)
        resource_name = config.get("source", {}).get("resource_name", RESOURCE_NAME)
        sources = resolve_sources(conn, acquisition, resource_name=resource_name)
        scope_type, scope_key = resolve_snapshot_scope(acquisition, sources)

        # Les contrôles de cohérence des clés métier sont exécutés avant
        # toute création de snapshot, y compris en mode dry-run.
        check_source_duplicates(conn, execution_ids(sources))

        if args.dry_run:
            dry_run_report(acquisition, sources, scope_type, scope_key)
            return 0

        definition_hash, source_fingerprint, definition_config = build_snapshot_definition(
            config,
            acquisition,
            sources,
            scope_type,
            scope_key,
        )
        create_snapshot(
            conn,
            snapshot_id,
            acquisition,
            sources,
            scope_type,
            scope_key,
            definition_hash,
            source_fingerprint,
            definition_config,
        )
        snapshot_created = True

        with conn.transaction():
            counts = execute_snapshot(
                conn,
                snapshot_id,
                sources,
            )

        logger.info(
            "SNAPSHOT GOLD BAN CONSTRUIT : acquisition=%s | snapshot=%s | sources=%s | statut=READY | publication=NON",
            acquisition_id,
            snapshot_id,
            len(sources),
        )
        for name, count in sorted(counts.items()):
            logger.info("  %s : %s", name, count)
        logger.info(
            "Pour publier explicitement ce snapshot : python -m scripts.ban.load_gold_ban --publish-snapshot-id %s",
            snapshot_id,
        )
        return 0

    except Exception as exc:
        logger.exception("Échec de l'opération Gold BAN.")
        if conn is not None and snapshot_created:
            mark_snapshot_failed(conn, snapshot_id, str(exc))
        return 1

    finally:
        if conn is not None:
            conn.close()
            logger.info("Connexion PostgreSQL fermée.")


if __name__ == "__main__":
    raise SystemExit(main())
