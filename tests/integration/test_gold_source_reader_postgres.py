
"""Integration tests for the PostgreSQL Gold source reader.

Run explicitly with:
    $env:RUN_POSTGRES_INTEGRATION="1"
    python -m pytest -q tests/integration/test_gold_source_reader_postgres.py

The test reads the real Cadastre Silver table.
It never modifies Silver data.
"""

from __future__ import annotations

import os

from pathlib import Path

import pytest

from scripts.common.database import get_cursor
from scripts.gold.config import load_gold_config
from scripts.gold.source.source_reader import PostgresSourceReader
from scripts.gold.source.source_resolver import resolve_source_layer


PROJECT_ROOT = Path(__file__).resolve().parents[2]

CADASTRE_CONFIG = (
    PROJECT_ROOT
    / "config"
    / "cadastre"
    / "ingestion.yaml"
)

BATCH_SIZE = 50_000

EXPECTED_SCHEMA = "silver"
EXPECTED_TABLE = "cad_parcelles"

EXPECTED_TOTAL_ROWS = 1_332_715
EXPECTED_INVALID_GEOMETRIES = 6


pytestmark = pytest.mark.skipif(
    os.getenv("RUN_POSTGRES_INTEGRATION") != "1",
    reason="PostgreSQL integration tests are disabled.",
)


def get_silver_reference() -> dict:
    """Read reference metrics directly from PostgreSQL."""

    query = """
        SELECT
            COUNT(*) AS total_rows,
            COUNT(DISTINCT silver_id) AS distinct_silver_ids,
            COUNT(*) FILTER (
                WHERE silver_id IS NULL
            ) AS null_silver_ids,
            COUNT(*) FILTER (
                WHERE geom IS NULL
            ) AS null_geometries,
            COUNT(*) FILTER (
                WHERE NOT ST_IsValid(geom)
            ) AS invalid_geometries,
            COUNT(*) FILTER (
                WHERE ST_SRID(geom) = 4326
            ) AS geometries_srid_4326,
            COUNT(*) FILTER (
                WHERE ST_NDims(geom) = 2
            ) AS geometries_2d,
            COUNT(*) FILTER (
                WHERE GeometryType(geom) = 'POLYGON'
            ) AS polygon_geometries
        FROM silver.cad_parcelles
    """

    with get_cursor() as cursor:
        cursor.execute(query)
        result = cursor.fetchone()

    return dict(result)


def test_postgres_source_reader_cadastre_parcelles():
    """Read the complete Cadastre Silver table in server-side batches."""

    assert CADASTRE_CONFIG.is_file(), (
        f"Configuration Cadastre introuvable : {CADASTRE_CONFIG}"
    )

    # 1. Load the real executable Gold configuration.
    config = load_gold_config(
        CADASTRE_CONFIG,
        require_executable=True,
    )

    # 2. Resolve the logical source layer.
    source = resolve_source_layer(
        config,
        "parcelles",
    )

    assert source.silver_schema == EXPECTED_SCHEMA
    assert source.silver_table == EXPECTED_TABLE

    assert "silver_id" in source.columns
    assert "geom" in source.columns

    # 3. Capture the database reference before reading.
    reference_before = get_silver_reference()

    assert reference_before["total_rows"] == EXPECTED_TOTAL_ROWS
    assert (
        reference_before["distinct_silver_ids"]
        == EXPECTED_TOTAL_ROWS
    )
    assert reference_before["null_silver_ids"] == 0
    assert reference_before["null_geometries"] == 0
    assert (
        reference_before["invalid_geometries"]
        == EXPECTED_INVALID_GEOMETRIES
    )
    assert (
        reference_before["geometries_srid_4326"]
        == EXPECTED_TOTAL_ROWS
    )
    assert reference_before["geometries_2d"] == EXPECTED_TOTAL_ROWS
    assert (
        reference_before["polygon_geometries"]
        == EXPECTED_TOTAL_ROWS
    )

    # 4. Read the source through the Gold reader.
    reader = PostgresSourceReader()

    total_read = 0
    batch_count = 0
    silver_ids: set[int] = set()

    for batch in reader.read_batches(
        source=source,
        batch_size=BATCH_SIZE,
    ):
        batch_count += 1

        assert batch.batch_number == batch_count
        assert batch.row_count > 0

        for row in batch.rows:
            silver_id = row["silver_id"]

            assert silver_id is not None
            assert silver_id not in silver_ids

            silver_ids.add(silver_id)

            # Geometry must be returned, not transformed or discarded.
            assert row["geom"] is not None

        total_read += batch.row_count

    # 5. Verify completeness and uniqueness.
    assert total_read == EXPECTED_TOTAL_ROWS
    assert len(silver_ids) == EXPECTED_TOTAL_ROWS

    assert batch_count == (
        EXPECTED_TOTAL_ROWS + BATCH_SIZE - 1
    ) // BATCH_SIZE

    # 6. Verify that Silver was not modified.
    reference_after = get_silver_reference()

    assert reference_after == reference_before
