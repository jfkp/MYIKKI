
CREATE SCHEMA IF NOT EXISTS meta;

-- Une ligne par opération d'acquisition.
CREATE TABLE IF NOT EXISTS meta.acquisition (
    acquisition_id UUID PRIMARY KEY,
    source_name VARCHAR(100) NOT NULL,
    vintage DATE,
    scope_type VARCHAR(30) NOT NULL,
    scope_codes JSONB NOT NULL,
    acquisition_status VARCHAR(20) NOT NULL,
    started_at TIMESTAMPTZ NOT NULL,
    completed_at TIMESTAMPTZ,
    manifest_path TEXT,
    error_message TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT ck_acquisition_status
        CHECK (
            acquisition_status IN (
                'RUNNING',
                'SUCCESS',
                'PARTIAL',
                'FAILED'
            )
        )
);

-- Identité physique d'un contenu acquis.
-- Un même contenu peut être réutilisé par plusieurs acquisitions.
CREATE TABLE IF NOT EXISTS meta.dataset_version (
    dataset_version_id BIGINT GENERATED ALWAYS AS IDENTITY
        PRIMARY KEY,
    source_name VARCHAR(100) NOT NULL,
    department_code VARCHAR(3) NOT NULL,
    layer_name VARCHAR(100) NOT NULL,
    vintage DATE NOT NULL,
    file_format VARCHAR(30) NOT NULL,
    compression VARCHAR(20),
    content_hash CHAR(64) NOT NULL,
    file_size_bytes BIGINT NOT NULL,
    bronze_path TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_dataset_content
        UNIQUE (source_name, content_hash)
);

-- Relation entre une acquisition et ses fichiers.
CREATE TABLE IF NOT EXISTS meta.acquisition_dataset (
    acquisition_id UUID NOT NULL
        REFERENCES meta.acquisition(acquisition_id),
    dataset_version_id BIGINT
        REFERENCES meta.dataset_version(dataset_version_id),
    department_code VARCHAR(3) NOT NULL,
    layer_name VARCHAR(100) NOT NULL,
    acquisition_status VARCHAR(20) NOT NULL,
    source_url TEXT NOT NULL,
    sha256 CHAR(64),
    file_size_bytes BIGINT,
    bronze_path TEXT,
    attempts INTEGER,
    acquired_at TIMESTAMPTZ,
    error_message TEXT,

    PRIMARY KEY (
        acquisition_id,
        department_code,
        layer_name
    )
);

GRANT USAGE ON SCHEMA silver TO ban_app;

GRANT INSERT, SELECT
ON TABLE silver.cad_parcelles
TO ban_app;
GRANT USAGE, SELECT
ON SEQUENCE silver.cad_parcelles_silver_id_seq
TO ban_app;