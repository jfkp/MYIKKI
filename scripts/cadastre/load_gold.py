
"""Cadastre Gold BUILD entry point.

The generic BUILD lifecycle is delegated to GoldBuildFactory and
GoldBuildEngine. This module only handles Cadastre configuration,
CLI, logging and publication.
"""

from __future__ import annotations

import argparse
import logging
import sys
import uuid
from pathlib import Path
from typing import Any

# Support: python -m scripts.cadastre.load_gold
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.common.paths import CADASTRE_INGESTION_CONFIG
from scripts.common.publication_manager import publish_snapshot
from scripts.gold.build.factory import GoldBuildFactory
from scripts.gold.build.models import GoldBuildRequest
from scripts.gold.config import load_gold_config
from scripts.gold.source.discovery_models import SourceDiscoveryPolicy


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    stream=sys.stdout,
)

logger = logging.getLogger("cadastre-gold-loader")


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

def load_configuration(*, require_executable: bool = False):
    """Load the Cadastre Gold V2 configuration."""

    return load_gold_config(
        CADASTRE_INGESTION_CONFIG,
        require_executable=require_executable,
    )


def build_discovery_policy(
    config: Any,
    required_layers: tuple[str, ...],
) -> SourceDiscoveryPolicy:
    """Build the Cadastre source-discovery policy from V2 configuration."""

    dataset_ref = config.sources.resolution.get("dataset_ref")
    scope_type = config.domain.scope.get("scope_type")

    if not isinstance(dataset_ref, str) or not dataset_ref.strip():
        raise ValueError(
            "Gold configuration must declare dataset_ref."
        )

    if not isinstance(scope_type, str) or not scope_type.strip():
        raise ValueError(
            "Gold configuration must declare target.domain.scope_type."
        )

    if not required_layers:
        raise ValueError(
            "No Silver source layer is required by the enabled Gold objects."
        )

    return SourceDiscoveryPolicy(
        source_name=dataset_ref,
        expected_scope_type=scope_type,
        required_layers=required_layers,
        allowed_scope_codes=(),
    )


# ---------------------------------------------------------------------------
# Factory and BUILD
# ---------------------------------------------------------------------------

def create_build_engine(config: Any):
    """Create the generic Gold BUILD engine for Cadastre."""

    factory = GoldBuildFactory(
        discovery_policy_builder=build_discovery_policy,
    )

    return factory.create(config)


def build_snapshot(
    anchor_execution_id: uuid.UUID,
    *,
    dry_run: bool = False,
) -> int:
    """Build a Cadastre Gold snapshot or execute a non-writing dry-run."""

    config = load_configuration(
        require_executable=not dry_run,
    )

    logger.info(
        "Construction Gold Cadastre | anchor_execution_id=%s | dry_run=%s",
        anchor_execution_id,
        dry_run,
    )

    engine = create_build_engine(config)

    request = GoldBuildRequest(
        config=config,
        anchor_execution_id=anchor_execution_id,
        dry_run=dry_run,
    )

    result = engine.run(request)

    logger.info(
        "BUILD Gold terminé | status=%s | snapshot_id=%s",
        result.status,
        result.snapshot_id,
    )

    logger.info(
        "Sources Silver validées : %d",
        len(result.source_executions),
    )

    for layer_name, execution in result.source_executions.items():
        logger.info(
            "Source retenue : %s | execution_id=%s | records_loaded=%s",
            layer_name,
            execution.get("execution_id"),
            execution.get("records_loaded"),
        )

    for object_name, details in result.objects.items():
        logger.info(
            "Objet Gold : %s | source=%s | cible=%s.%s",
            object_name,
            details.get("source_layer"),
            details.get("target_schema"),
            details.get("target_table"),
        )

    if dry_run:
        logger.info(
            "DRY-RUN terminé : aucune écriture Gold ni création de snapshot."
        )
        return 0

    logger.info(
        "Snapshot Gold READY : %s",
        result.snapshot_id,
    )
    logger.info(
        "Publication non effectuée : utiliser --publish-snapshot-id %s",
        result.snapshot_id,
    )

    return 0


# ---------------------------------------------------------------------------
# Publication
# ---------------------------------------------------------------------------

def split_qualified_name(value: str) -> tuple[str, str]:
    """Split a schema-qualified PostgreSQL relation name."""

    if not isinstance(value, str) or not value.strip():
        raise ValueError(
            f"Invalid qualified SQL relation: {value!r}"
        )

    parts = value.split(".")

    if len(parts) != 2 or not all(part.strip() for part in parts):
        raise ValueError(
            f"Invalid qualified SQL relation: {value!r}"
        )

    return parts[0].strip(), parts[1].strip()


def build_publication_settings(config: Any) -> dict[str, Any]:
    """Adapt V2 publication configuration to PublicationManager settings."""

    snapshot_config = config.publication.snapshot
    metadata_tables = config.storage.metadata_tables

    snapshot_table = snapshot_config.get("metadata_table")
    control_table = snapshot_config.get("control_table")

    if not snapshot_table:
        snapshot_table = metadata_tables.get("snapshot")

    if not control_table:
        control_table = metadata_tables.get("control")

    if not snapshot_table:
        raise ValueError(
            "Publication configuration must declare the snapshot metadata table."
        )

    if not control_table:
        raise ValueError(
            "Publication configuration must declare the snapshot control table."
        )

    ready_status = snapshot_config.get("ready_status")
    published_status = snapshot_config.get("published_status")
    retired_status = snapshot_config.get("retired_status")

    if not ready_status or not published_status or not retired_status:
        raise ValueError(
            "Publication configuration must declare ready_status, "
            "published_status and retired_status."
        )

    return {
        "snapshot_table": split_qualified_name(snapshot_table),
        "control_table": split_qualified_name(control_table),
        "ready_status": ready_status,
        "published_status": published_status,
        "retired_status": retired_status,
    }


def publish_gold_snapshot(snapshot_id: uuid.UUID) -> int:
    """Publish a READY Cadastre snapshot."""

    config = load_configuration(
        require_executable=True,
    )

    settings = build_publication_settings(config)

    logger.info(
        "Publication du snapshot Gold Cadastre : %s",
        snapshot_id,
    )

    publish_snapshot(
        snapshot_id,
        settings,
    )

    logger.info(
        "Publication terminée : snapshot %s",
        snapshot_id,
    )

    return 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Construction et publication des snapshots Gold Cadastre."
        )
    )

    operation = parser.add_mutually_exclusive_group(required=True)

    operation.add_argument(
        "--execution-id",
        help=(
            "UUID d'une exécution Silver SUCCESS servant "
            "d'ancrage au périmètre et au millésime."
        ),
    )

    operation.add_argument(
        "--publish-snapshot-id",
        help="UUID d'un snapshot READY à publier.",
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help=(
            "Valide les sources et la configuration sans "
            "créer de snapshot ni écrire dans Gold."
        ),
    )

    args = parser.parse_args()

    try:
        if args.publish_snapshot_id:
            if args.dry_run:
                parser.error(
                    "--dry-run ne s'applique pas à une publication."
                )

            snapshot_id = uuid.UUID(args.publish_snapshot_id)

            return publish_gold_snapshot(snapshot_id)

        execution_id = uuid.UUID(args.execution_id)

        return build_snapshot(
            execution_id,
            dry_run=args.dry_run,
        )

    except Exception:
        logger.exception(
            "Opération Gold Cadastre en échec."
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
