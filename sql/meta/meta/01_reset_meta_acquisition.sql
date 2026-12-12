
-- ============================================================
-- BAN GEOLOCALISATION
-- RESET DU MODELE DE METADONNEES ACQUISITION / INGESTION
--
-- Modele international :
--   country_code
--   scope_type
--   scope_code
--   resource_name
--
-- Tables conservees :
--   meta.acquisition
--   meta.dataset_version
--   meta.content_object
--
-- Les donnees de acquisition_dataset et ingestion_execution
-- sont supprimees.
--
-- Les FK entrantes vers ingestion_execution sont sauvegardees
-- puis recreees automatiquement.
--
-- AUCUN CASCADE.
-- ============================================================

BEGIN;

-- ------------------------------------------------------------
-- 1. Sauvegarder les FK entrantes vers ingestion_execution
-- ------------------------------------------------------------

CREATE TEMP TABLE tmp_ingestion_execution_fks (
    source_schema TEXT NOT NULL,
    source_table TEXT NOT NULL,
    constraint_name TEXT NOT NULL,
    constraint_definition TEXT NOT NULL
) ON COMMIT DROP;

INSERT INTO tmp_ingestion_execution_fks (
    source_schema,
    source_table,
    constraint_name,
    constraint_definition
)
SELECT
    source_ns.nspname,
    source.relname,
    con.conname,
    pg_get_constraintdef(con.oid)
FROM pg_constraint con
JOIN pg_class source
    ON source.oid = con.conrelid
JOIN pg_namespace source_ns
    ON source.relnamespace = source_ns.oid
JOIN pg_class target
    ON target.oid = con.confrelid
JOIN pg_namespace target_ns
    ON target.relnamespace = target_ns.oid
WHERE con.contype = 'f'
  AND target_ns.nspname = 'meta'
  AND target.relname = 'ingestion_execution'
  AND NOT (
      source_ns.nspname = 'meta'
      AND source.relname = 'ingestion_execution'
  );

-- ------------------------------------------------------------
-- 2. Verifier les dependances entrantes vers acquisition_dataset
-- ------------------------------------------------------------

DO $$
DECLARE
    unexpected_dependencies INTEGER;
BEGIN
    SELECT COUNT(*)
    INTO unexpected_dependencies
    FROM pg_constraint con
    JOIN pg_class source
        ON source.oid = con.conrelid
    JOIN pg_namespace source_ns
        ON source.relnamespace = source_ns.oid
    JOIN pg_class target
        ON target.oid = con.confrelid
    JOIN pg_namespace target_ns
        ON target.relnamespace = target_ns.oid
    WHERE con.contype = 'f'
      AND target_ns.nspname = 'meta'
      AND target.relname = 'acquisition_dataset'
      AND NOT (
          source_ns.nspname = 'meta'
          AND source.relname = 'ingestion_execution'
      );

    IF unexpected_dependencies > 0 THEN
        RAISE EXCEPTION
            'Des tables autres que ingestion_execution referencent acquisition_dataset. Arret du reset.';
    END IF;
END $$;

-- ------------------------------------------------------------
-- 3. Supprimer les FK entrantes vers ingestion_execution
-- ------------------------------------------------------------

DO $$
DECLARE
    fk RECORD;
BEGIN
    FOR fk IN
        SELECT *
        FROM tmp_ingestion_execution_fks
    LOOP
        EXECUTE format(
            'ALTER TABLE %I.%I DROP CONSTRAINT %I',
            fk.source_schema,
            fk.source_table,
            fk.constraint_name
        );
    END LOOP;
END $$;

-- ------------------------------------------------------------
-- 4. Supprimer les deux anciennes tables
-- ------------------------------------------------------------

DROP TABLE meta.ingestion_execution;
DROP TABLE meta.acquisition_dataset;

-- ------------------------------------------------------------
-- 5. Recreer meta.acquisition_dataset
-- ------------------------------------------------------------

CREATE TABLE meta.acquisition_dataset (

    acquisition_dataset_id BIGINT
        GENERATED ALWAYS AS IDENTITY,

    acquisition_id UUID NOT NULL,
    dataset_version_id BIGINT,

    resource_name VARCHAR(100) NOT NULL,

    country_code CHAR(2) NOT NULL,
    scope_type VARCHAR(30) NOT NULL,
    scope_code VARCHAR(100) NOT NULL,

    acquisition_status VARCHAR(20) NOT NULL,
    source_url TEXT NOT NULL,

    sha256 CHAR(64),
    file_size_bytes BIGINT,
    bronze_path TEXT,

    attempts INTEGER NOT NULL DEFAULT 1,
    acquired_at TIMESTAMPTZ,
    error_message TEXT,

    CONSTRAINT acquisition_dataset_pkey
        PRIMARY KEY (acquisition_dataset_id),

    CONSTRAINT uq_acquisition_dataset_resource
        UNIQUE (
            acquisition_id,
            resource_name,
            country_code,
            scope_type,
            scope_code
        ),

    CONSTRAINT fk_acquisition_dataset_acquisition
        FOREIGN KEY (acquisition_id)
        REFERENCES meta.acquisition(acquisition_id),

    CONSTRAINT fk_acquisition_dataset_version
        FOREIGN KEY (dataset_version_id)
        REFERENCES meta.dataset_version(dataset_version_id),

    CONSTRAINT fk_acquisition_dataset_content_object
        FOREIGN KEY (sha256)
        REFERENCES meta.content_object(sha256),

    CONSTRAINT chk_acquisition_dataset_country
        CHECK (country_code ~ '^[A-Z]{2}$'),

    CONSTRAINT chk_acquisition_dataset_scope_type
        CHECK (length(trim(scope_type)) > 0),

    CONSTRAINT chk_acquisition_dataset_scope_code
        CHECK (length(trim(scope_code)) > 0),

    CONSTRAINT chk_acquisition_dataset_resource
        CHECK (length(trim(resource_name)) > 0),

    CONSTRAINT chk_acquisition_dataset_attempts
        CHECK (attempts >= 1),

    CONSTRAINT chk_acquisition_dataset_file_size
        CHECK (
            file_size_bytes IS NULL
            OR file_size_bytes >= 0
        )
);

-- Index de recherche par version
CREATE INDEX idx_acquisition_dataset_version
    ON meta.acquisition_dataset(dataset_version_id);

-- Index de recherche par contenu
CREATE INDEX idx_acquisition_dataset_sha256
    ON meta.acquisition_dataset(sha256);

-- Index de recherche par statut
CREATE INDEX idx_acquisition_dataset_status
    ON meta.acquisition_dataset(acquisition_status);

-- Index de recherche geographique
CREATE INDEX idx_acquisition_dataset_scope
    ON meta.acquisition_dataset(
        country_code,
        scope_type,
        scope_code
    );

-- ------------------------------------------------------------
-- 6. Recreer meta.ingestion_execution
-- ------------------------------------------------------------

CREATE TABLE meta.ingestion_execution (

    execution_id UUID NOT NULL,

    acquisition_dataset_id BIGINT,

    source_url TEXT NOT NULL,
    source_filename VARCHAR(255) NOT NULL,
    source_sha256 CHAR(64) NOT NULL,
    file_size_bytes BIGINT NOT NULL,

    started_at TIMESTAMPTZ NOT NULL,
    completed_at TIMESTAMPTZ,

    records_read BIGINT NOT NULL DEFAULT 0,
    records_loaded BIGINT NOT NULL DEFAULT 0,

    status VARCHAR(20) NOT NULL DEFAULT 'RUNNING',
    error_message TEXT,

    CONSTRAINT ingestion_execution_pkey
        PRIMARY KEY (execution_id),

    CONSTRAINT fk_ingestion_execution_acquisition_dataset
        FOREIGN KEY (acquisition_dataset_id)
        REFERENCES meta.acquisition_dataset(acquisition_dataset_id),

    CONSTRAINT chk_ingestion_dates
        CHECK (
            completed_at IS NULL
            OR completed_at >= started_at
        ),

    CONSTRAINT chk_ingestion_file_size
        CHECK (file_size_bytes >= 0),

    CONSTRAINT chk_ingestion_records
        CHECK (
            records_read >= 0
            AND records_loaded >= 0
        ),

    CONSTRAINT chk_ingestion_status
        CHECK (
            status IN ('RUNNING', 'SUCCESS', 'FAILED')
        )
);

-- ------------------------------------------------------------
-- 7. Index ingestion_execution
-- ------------------------------------------------------------

CREATE INDEX idx_ingestion_started_at
    ON meta.ingestion_execution(started_at DESC);

CREATE INDEX idx_ingestion_status
    ON meta.ingestion_execution(status);

CREATE INDEX idx_ingestion_acquisition_dataset
    ON meta.ingestion_execution(acquisition_dataset_id);

-- ------------------------------------------------------------
-- 8. Restaurer les FK des tables Silver
-- ------------------------------------------------------------

DO $$
DECLARE
    fk RECORD;
BEGIN
    FOR fk IN
        SELECT *
        FROM tmp_ingestion_execution_fks
    LOOP
        EXECUTE format(
            'ALTER TABLE %I.%I ADD CONSTRAINT %I %s',
            fk.source_schema,
            fk.source_table,
            fk.constraint_name,
            fk.constraint_definition
        );
    END LOOP;
END $$;

-- ------------------------------------------------------------
-- 9. Controle final des objets
-- ------------------------------------------------------------

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM information_schema.tables
        WHERE table_schema = 'meta'
          AND table_name = 'acquisition_dataset'
    ) THEN
        RAISE EXCEPTION 'acquisition_dataset absente';
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM information_schema.tables
        WHERE table_schema = 'meta'
          AND table_name = 'ingestion_execution'
    ) THEN
        RAISE EXCEPTION 'ingestion_execution absente';
    END IF;
END $$;

COMMIT;

-- ============================================================
-- FIN DU RESET
-- ============================================================
