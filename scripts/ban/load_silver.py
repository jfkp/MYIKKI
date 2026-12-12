from __future__ import annotations

import argparse
import logging
import sys
import uuid
from pathlib import Path
from typing import Any

from psycopg.rows import dict_row

from scripts.ban import normalize_ban
from scripts.common.database import get_connection
from scripts.common.metadata import (
    claim_dataset_execution,
    complete_execution,
    fail_execution,
    get_acquired_dataset,
    get_dataset_load_status,
)

logger = logging.getLogger("ban-silver-loader")


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
        force=True,
    )


def get_acquisition_targets(acquisition_id: uuid.UUID) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Retourne l'acquisition parent et toutes ses associations de ressources."""
    query = """
        SELECT
            a.acquisition_id,
            a.source_name,
            a.vintage,
            a.acquisition_status AS parent_status,
            ad.acquisition_dataset_id,
            ad.resource_name,
            ad.country_code,
            ad.scope_type,
            ad.scope_code,
            ad.acquisition_status AS dataset_status,
            ad.dataset_version_id
        FROM meta.acquisition a
        JOIN meta.acquisition_dataset ad
          ON ad.acquisition_id = a.acquisition_id
        WHERE a.acquisition_id = %s
        ORDER BY ad.country_code, ad.scope_type, ad.scope_code, ad.resource_name
    """
    with get_connection() as connection:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(query, (acquisition_id,))
            rows = cursor.fetchall()

    if not rows:
        raise ValueError(f"Aucune ressource trouvée pour l'acquisition {acquisition_id}.")

    parent = {
        "acquisition_id": rows[0]["acquisition_id"],
        "source_name": rows[0]["source_name"],
        "vintage": rows[0]["vintage"],
        "status": rows[0]["parent_status"],
    }
    targets = [dict(row) for row in rows]
    return parent, targets


def _get_dataset(target: dict[str, Any]) -> dict[str, Any]:
    return get_acquired_dataset(
        target["acquisition_id"],
        resource_name=target["resource_name"],
        country_code=target["country_code"],
        scope_type=target["scope_type"],
        scope_code=target["scope_code"],
    )


def _validate_dataset_file(
    dataset: dict[str, Any],
    config: dict[str, Any],
    schema: list[dict[str, str]],
    *,
    verify_hash: bool,
    verify_gzip: bool = True,
    verify_header: bool = True,
) -> Path:
    source_file = Path(dataset["content_path"])
    normalize_ban.validate_source_file(
        source_file=source_file,
        dataset=dataset,
        config=config,
        schema=schema,
        verify_hash=verify_hash,
        verify_gzip=verify_gzip,
        verify_header=verify_header,
    )
    return source_file


def run_dry_run(
    parent: dict[str, Any],
    targets: list[dict[str, Any]],
    config: dict[str, Any],
    schema: list[dict[str, str]],
    *,
    verify_hash: bool,
) -> int:
    """Contrôle les associations et fichiers sans réserver ni écrire d'exécution."""
    valid = 0
    skipped = 0
    errors = 0

    logger.info(
        "Simulation chargement Silver BAN : acquisition=%s, parent_status=%s",
        parent["acquisition_id"], parent["status"],
    )

    for target in targets:
        label = (
            f"{target['country_code']}/{target['scope_type']}/"
            f"{target['scope_code']}/{target['resource_name']}"
        )
        if target["dataset_status"] != "SUCCESS":
            logger.warning("Ressource ignorée (acquisition %s) : %s", target["dataset_status"], label)
            skipped += 1
            continue
        try:
            dataset = _get_dataset({**target, "acquisition_id": parent["acquisition_id"]})
            source_file = Path(dataset["content_path"])
            if not source_file.is_file():
                raise FileNotFoundError(f"Fichier Content Store introuvable : {source_file}")
            if source_file.stat().st_size != int(dataset["file_size_bytes"]):
                raise ValueError(
                    "Taille physique différente des métadonnées pour "
                    f"{source_file}: {source_file.stat().st_size} != {dataset['file_size_bytes']}"
                )
            if verify_hash:
                _validate_dataset_file(
                    dataset, config, schema, verify_hash=True,
                    verify_gzip=True, verify_header=True,
                )
            history = get_dataset_load_status(dataset["dataset_version_id"])
            logger.info(
                "DRY-RUN OK : %s | version=%s | taille=%s | hash vérifié=%s "
                "| statut Silver=%s | fichier=%s",
                label,
                dataset["dataset_version_id"],
                dataset["file_size_bytes"],
                verify_hash,
                history["status"],
                source_file,
            )
            valid += 1
        except Exception:
            logger.exception("DRY-RUN échec : %s", label)
            errors += 1

    logger.info(
        "Simulation terminée : valides=%s, ignorées=%s, erreurs=%s",
        valid, skipped, errors,
    )
    return 1 if errors else 0


def load_one_dataset(
    target: dict[str, Any],
    acquisition_id: uuid.UUID,
    config: dict[str, Any],
    schema: list[dict[str, str]],
) -> dict[str, Any]:
    """Réserve puis charge une seule association dans une transaction atomique."""
    label = (
        f"{target['country_code']}/{target['scope_type']}/"
        f"{target['scope_code']}/{target['resource_name']}"
    )
    dataset = get_acquired_dataset(
        acquisition_id,
        resource_name=target["resource_name"],
        country_code=target["country_code"],
        scope_type=target["scope_type"],
        scope_code=target["scope_code"],
    )

    claim = claim_dataset_execution(dataset)
    if not claim["claimed"]:
        logger.info(
            "Chargement ignoré : %s | version=%s | statut=%s",
            label, dataset["dataset_version_id"], claim["status"],
        )
        return {"label": label, "status": claim["status"], "execution_id": None}

    execution_id = claim["execution_id"]
    if execution_id is None:
        raise RuntimeError("Réservation acquise sans execution_id.")

    progress = {"records_read": 0, "records_loaded": 0}

    try:
        source_file = Path(dataset["content_path"])
        # Vérification du fichier après réservation : toute corruption physique
        # devient une tentative FAILED traçable dans ingestion_execution.
        normalize_ban.validate_source_file(
            source_file=source_file,
            dataset=dataset,
            config=config,
            schema=schema,
            verify_hash=True,
        )

        with get_connection() as connection:
            with connection.transaction():
                records_read, records_loaded = normalize_ban.load_silver(
                    connection=connection,
                    config=config,
                    source_file=source_file,
                    execution_id=execution_id,
                    schema=schema,
                    progress=progress,
                )
                # La clôture SUCCESS appartient à la même transaction que les INSERT.
                complete_execution(
                    execution_id=execution_id,
                    records_read=records_read,
                    records_loaded=records_loaded,
                    connection=connection,
                )

        logger.info(
            "Chargement Silver réussi : %s | exécution=%s | lus=%s | chargés=%s",
            label, execution_id, records_read, records_loaded,
        )
        return {
            "label": label,
            "status": "SUCCESS",
            "execution_id": execution_id,
            "records_read": records_read,
            "records_loaded": records_loaded,
        }

    except Exception as exc:
        # La transaction Silver a été annulée ; aucune ligne de cette exécution
        # ne doit être déclarée chargée. records_read reste utile au diagnostic.
        try:
            fail_execution(
                execution_id=execution_id,
                records_read=progress["records_read"],
                records_loaded=0,
                error_message=str(exc),
            )
        except Exception:
            logger.exception("Impossible de clôturer FAILED pour %s", execution_id)
        logger.exception("Chargement Silver échoué : %s | exécution=%s", label, execution_id)
        return {
            "label": label,
            "status": "FAILED",
            "execution_id": execution_id,
            "records_read": progress["records_read"],
            "records_loaded": 0,
            "error": str(exc),
        }


def run_load(
    acquisition_id: uuid.UUID,
    *,
    dry_run: bool = False,
    verify_hash_dry_run: bool = False,
    stop_on_error: bool = False,
) -> int:
    config = normalize_ban.load_configuration()
    schema = normalize_ban.get_source_schema(config)
    parent, targets = get_acquisition_targets(acquisition_id)

    if parent["source_name"] != config["source"]["name"]:
        raise ValueError(
            f"L'acquisition {acquisition_id} appartient à la source "
            f"{parent['source_name']!r}, attendue : {config['source']['name']!r}."
        )
    if parent["status"] not in {"SUCCESS", "PARTIAL"}:
        raise ValueError(
            f"Statut parent incompatible avec un chargement Silver : {parent['status']}"
        )

    if dry_run:
        return run_dry_run(
            parent, targets, config, schema, verify_hash=verify_hash_dry_run
        )

    results: list[dict[str, Any]] = []
    acquisition_failures = 0

    for target in targets:
        if target["dataset_status"] != "SUCCESS":
            acquisition_failures += 1
            logger.warning(
                "Ressource non chargée car son acquisition est %s : %s/%s/%s",
                target["dataset_status"],
                target["country_code"], target["scope_type"], target["scope_code"],
            )
            results.append({
                "label": f"{target['scope_type']}/{target['scope_code']}/{target['resource_name']}",
                "status": "ACQUISITION_" + str(target["dataset_status"]),
            })
            continue

        try:
            result = load_one_dataset(target, acquisition_id, config, schema)
        except Exception as exc:
            label = (
                f"{target['country_code']}/{target['scope_type']}/"
                f"{target['scope_code']}/{target['resource_name']}"
            )
            logger.exception("Préparation du chargement impossible : %s", label)
            result = {
                "label": label,
                "status": "FAILED_PREPARATION",
                "error": str(exc),
            }
        results.append(result)
        if result["status"] in {"FAILED", "FAILED_PREPARATION"} and stop_on_error:
            logger.error("Arrêt demandé après le premier échec.")
            break

    successes = sum(result["status"] == "SUCCESS" for result in results)
    failed_loads = sum(
        result["status"] in {"FAILED", "FAILED_PREPARATION"}
        for result in results
    )
    skipped = sum(result["status"] in {"ALREADY_LOADED", "IN_PROGRESS"} for result in results)
    partial = acquisition_failures > 0 or failed_loads > 0

    final_status = "PARTIAL" if partial else "SUCCESS"
    logger.info(
        "Bilan chargement Silver BAN : acquisition=%s | statut=%s | "
        "succès=%s | ignorés=%s | échecs chargement=%s | échecs acquisition=%s",
        acquisition_id, final_status, successes, skipped, failed_loads, acquisition_failures,
    )
    for result in results:
        logger.info("Résultat ressource : %s", result)

    return 1 if partial else 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Charge dans Silver les ressources d'une acquisition BAN existante."
    )
    parser.add_argument(
        "--acquisition-id",
        required=True,
        help="UUID de l'acquisition parent BAN enregistrée dans meta.acquisition.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Contrôle les associations et les fichiers sans créer d'exécution Silver.",
    )
    parser.add_argument(
        "--verify-hash",
        action="store_true",
        help="En dry-run, recalcule aussi le SHA-256 et lit intégralement le GZIP.",
    )
    parser.add_argument(
        "--stop-on-error",
        action="store_true",
        help="Arrête le traitement après le premier échec de chargement.",
    )
    return parser.parse_args()


def main() -> int:
    configure_logging()
    args = parse_args()
    try:
        acquisition_id = uuid.UUID(args.acquisition_id)
    except ValueError as exc:
        raise SystemExit(f"acquisition_id invalide : {args.acquisition_id}") from exc

    try:
        return run_load(
            acquisition_id,
            dry_run=args.dry_run,
            verify_hash_dry_run=args.verify_hash,
            stop_on_error=args.stop_on_error,
        )
    except Exception:
        logger.exception("Échec de l'orchestration du chargement Silver BAN.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
