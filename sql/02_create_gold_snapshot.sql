-- BAN Geolocalisation - Pilotage des snapshots Gold
-- A executer avant 03_create_gold.sql.
-- Les schemas meta et gold ainsi que meta.ingestion_execution doivent exister.

CREATE TABLE IF NOT EXISTS meta.gold_snapshot (
    snapshot_id UUID PRIMARY KEY,
    execution_id UUID NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'BUILDING',
    started_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMPTZ,
    published_at TIMESTAMPTZ,
    records_commune BIGINT,
    records_toponyme BIGINT,
    records_adresse BIGINT,
    records_parcelle BIGINT,
    records_adresse_parcelle BIGINT,
    error_message TEXT,

    CONSTRAINT fk_gold_snapshot_execution
        FOREIGN KEY (execution_id)
        REFERENCES meta.ingestion_execution (execution_id)
        ON DELETE RESTRICT,

    CONSTRAINT ck_gold_snapshot_status
        CHECK (status IN ('BUILDING', 'READY', 'ACTIVE', 'RETIRED', 'FAILED')),

    CONSTRAINT ck_gold_snapshot_counts
        CHECK (
            (records_commune IS NULL OR records_commune >= 0) AND
            (records_toponyme IS NULL OR records_toponyme >= 0) AND
            (records_adresse IS NULL OR records_adresse >= 0) AND
            (records_parcelle IS NULL OR records_parcelle >= 0) AND
            (records_adresse_parcelle IS NULL OR records_adresse_parcelle >= 0)
        ),

    CONSTRAINT ck_gold_snapshot_dates
        CHECK (
            (completed_at IS NULL OR completed_at >= started_at) AND
            (published_at IS NULL OR completed_at IS NOT NULL)
        )
);

CREATE INDEX IF NOT EXISTS ix_gold_snapshot_execution
    ON meta.gold_snapshot (execution_id);

CREATE INDEX IF NOT EXISTS ix_gold_snapshot_status_started
    ON meta.gold_snapshot (status, started_at DESC);

-- Au plus un snapshot peut porter le statut ACTIVE.
CREATE UNIQUE INDEX IF NOT EXISTS ux_gold_snapshot_single_active
    ON meta.gold_snapshot ((status))
    WHERE status = 'ACTIVE';

-- Une seule ligne de contrôle : control_id = 1.
-- active_snapshot_id reste NULL tant que le premier snapshot n'est pas publié.
CREATE TABLE IF NOT EXISTS meta.gold_snapshot_control (
    control_id SMALLINT PRIMARY KEY DEFAULT 1,
    active_snapshot_id UUID,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT ck_gold_snapshot_control_singleton
        CHECK (control_id = 1),

    CONSTRAINT fk_gold_snapshot_control_active
        FOREIGN KEY (active_snapshot_id)
        REFERENCES meta.gold_snapshot (snapshot_id)
        ON DELETE RESTRICT
);

INSERT INTO meta.gold_snapshot_control (control_id, active_snapshot_id)
VALUES (1, NULL)
ON CONFLICT (control_id) DO NOTHING;

GRANT SELECT, INSERT, UPDATE
ON TABLE meta.gold_snapshot
TO ban_app;

GRANT SELECT, INSERT, UPDATE
ON TABLE meta.gold_snapshot_control
TO ban_app;

GRANT SELECT ON
    gold.v_commune,
    gold.v_toponyme,
    gold.v_adresse,
    gold.v_parcelle,
    gold.v_adresse_parcelle
TO ban_app;

GRANT USAGE, SELECT
ON ALL SEQUENCES IN SCHEMA gold
TO ban_app;

GRANT SELECT, INSERT, UPDATE, DELETE
ON ALL TABLES IN SCHEMA gold
TO ban_app;