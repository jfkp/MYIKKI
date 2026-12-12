-- Refonte des métadonnées de publication Gold
-- Base de développement : les quatre tables sont recréées.
-- Les tables d'acquisition/ingestion et les tables Silver/Gold métier ne sont pas touchées.

BEGIN;

DROP TABLE IF EXISTS meta.gold_snapshot_control CASCADE;
DROP TABLE IF EXISTS meta.gold_snapshot_object CASCADE;
DROP TABLE IF EXISTS meta.gold_snapshot_source CASCADE;
DROP TABLE IF EXISTS meta.gold_snapshot CASCADE;

CREATE TABLE meta.gold_snapshot (
    snapshot_id          UUID PRIMARY KEY,
    domain_name          VARCHAR(100) NOT NULL,
    publication_name     VARCHAR(150) NOT NULL,
    scope_type           VARCHAR(50) NOT NULL,
    scope_key            VARCHAR(250) NOT NULL,
    vintage              DATE,
    status               VARCHAR(20) NOT NULL,
    started_at           TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at         TIMESTAMPTZ,
    published_at         TIMESTAMPTZ,
    error_message        TEXT,
    definition_version   VARCHAR(100) NOT NULL,
    definition_hash      CHAR(64) NOT NULL,
    source_fingerprint   CHAR(64) NOT NULL,
    definition_config    JSONB NOT NULL,
    CONSTRAINT ck_gold_snapshot_domain
        CHECK (btrim(domain_name) <> ''),
    CONSTRAINT ck_gold_snapshot_publication
        CHECK (btrim(publication_name) <> ''),
    CONSTRAINT ck_gold_snapshot_scope_type
        CHECK (btrim(scope_type) <> ''),
    CONSTRAINT ck_gold_snapshot_scope_key
        CHECK (btrim(scope_key) <> ''),
    CONSTRAINT ck_gold_snapshot_status
        CHECK (status IN ('BUILDING', 'READY', 'ACTIVE', 'RETIRED', 'FAILED')),
    CONSTRAINT ck_gold_snapshot_dates
        CHECK (
            (completed_at IS NULL OR completed_at >= started_at)
            AND (published_at IS NULL OR completed_at IS NOT NULL)
        ),
    CONSTRAINT uq_gold_snapshot_identity
        UNIQUE (
            snapshot_id, domain_name, publication_name, scope_type, scope_key
        )
);

CREATE UNIQUE INDEX ux_gold_snapshot_active_publication
    ON meta.gold_snapshot (
        domain_name, publication_name, scope_type, scope_key
    )
    WHERE status = 'ACTIVE';

CREATE INDEX ix_gold_snapshot_publication_started
    ON meta.gold_snapshot (
        domain_name, publication_name, scope_type, scope_key, started_at DESC
    );

CREATE INDEX ix_gold_snapshot_status_started
    ON meta.gold_snapshot (status, started_at DESC);

CREATE TABLE meta.gold_snapshot_source (
    snapshot_id          UUID NOT NULL,
    resource_name        VARCHAR(150) NOT NULL,
    source_name          VARCHAR(150) NOT NULL,
    execution_id         UUID NOT NULL,
    dataset_version_id   BIGINT NOT NULL,
    content_hash         CHAR(64) NOT NULL,
    records_read         BIGINT NOT NULL,
    records_loaded       BIGINT NOT NULL,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_gold_snapshot_source
        PRIMARY KEY (snapshot_id, resource_name),
    CONSTRAINT fk_gold_snapshot_source_snapshot
        FOREIGN KEY (snapshot_id)
        REFERENCES meta.gold_snapshot(snapshot_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_gold_snapshot_source_execution
        FOREIGN KEY (execution_id)
        REFERENCES meta.ingestion_execution(execution_id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_gold_snapshot_source_dataset_version
        FOREIGN KEY (dataset_version_id)
        REFERENCES meta.dataset_version(dataset_version_id)
        ON DELETE RESTRICT,
    CONSTRAINT ck_gold_snapshot_source_counts
        CHECK (records_read >= 0 AND records_loaded >= 0),
    CONSTRAINT ck_gold_snapshot_source_hash
        CHECK (content_hash ~ '^[0-9a-f]{64}$')
);

CREATE INDEX ix_gold_snapshot_source_execution
    ON meta.gold_snapshot_source (execution_id);

CREATE INDEX ix_gold_snapshot_source_dataset_version
    ON meta.gold_snapshot_source (dataset_version_id);

CREATE TABLE meta.gold_snapshot_object (
    snapshot_id       UUID NOT NULL,
    object_name       VARCHAR(150) NOT NULL,
    records_written   BIGINT NOT NULL DEFAULT 0,
    records_rejected  BIGINT NOT NULL DEFAULT 0,
    records_repaired  BIGINT NOT NULL DEFAULT 0,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_gold_snapshot_object
        PRIMARY KEY (snapshot_id, object_name),
    CONSTRAINT fk_gold_snapshot_object_snapshot
        FOREIGN KEY (snapshot_id)
        REFERENCES meta.gold_snapshot(snapshot_id)
        ON DELETE CASCADE,
    CONSTRAINT ck_gold_snapshot_object_counts
        CHECK (
            records_written >= 0
            AND records_rejected >= 0
            AND records_repaired >= 0
        )
);

CREATE TABLE meta.gold_snapshot_control (
    domain_name          VARCHAR(100) NOT NULL,
    publication_name     VARCHAR(150) NOT NULL,
    scope_type           VARCHAR(50) NOT NULL,
    scope_key            VARCHAR(250) NOT NULL,
    active_snapshot_id   UUID,
    updated_at           TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_gold_snapshot_control
        PRIMARY KEY (domain_name, publication_name, scope_type, scope_key),
    CONSTRAINT fk_gold_snapshot_control_active
        FOREIGN KEY (
            active_snapshot_id, domain_name, publication_name, scope_type, scope_key
        )
        REFERENCES meta.gold_snapshot (
            snapshot_id, domain_name, publication_name, scope_type, scope_key
        )
        ON DELETE RESTRICT
);

COMMIT;
