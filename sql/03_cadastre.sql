CREATE TABLE silver.cad_parcelles (
    silver_id BIGINT GENERATED ALWAYS AS IDENTITY,
    execution_id UUID NOT NULL,
    source_row_number BIGINT NOT NULL,

    id VARCHAR(14),
    commune VARCHAR(5),
    prefixe VARCHAR(3),
    section VARCHAR(2),
    numero VARCHAR(4),

    contenance INTEGER,
    arpente BOOLEAN,
    created DATE,
    updated DATE,

    geom geometry(Polygon, 4326) NOT NULL,

    loaded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT cad_parcelles_pkey
        PRIMARY KEY (silver_id),

    CONSTRAINT fk_cad_parcelles_execution
        FOREIGN KEY (execution_id)
        REFERENCES meta.ingestion_execution(execution_id),

    CONSTRAINT uq_cad_parcelles_execution_row
        UNIQUE (execution_id, source_row_number),

    CONSTRAINT chk_cad_parcelles_source_row
        CHECK (source_row_number > 0)
);

CREATE INDEX idx_cad_parcelles_execution
    ON silver.cad_parcelles(execution_id);

CREATE INDEX idx_cad_parcelles_commune
    ON silver.cad_parcelles(commune);

CREATE INDEX idx_cad_parcelles_id
    ON silver.cad_parcelles(id);

CREATE INDEX idx_cad_parcelles_geom
    ON silver.cad_parcelles
    USING GIST (geom);

GRANT USAGE ON SCHEMA meta TO ban_app;

GRANT SELECT, INSERT, UPDATE
ON TABLE
    meta.acquisition,
    meta.acquisition_dataset,
    meta.content_object,
    meta.dataset_version
TO ban_app;


BEGIN;

-- ============================================================
-- 1. Historique des snapshots Gold Cadastre
-- ============================================================

CREATE TABLE meta.cadastre_gold_snapshot (
    snapshot_id UUID NOT NULL DEFAULT gen_random_uuid(),
    execution_id UUID NOT NULL,
    dataset_version_id BIGINT NOT NULL,

    department_code VARCHAR(3) NOT NULL,
    layer_name VARCHAR(100) NOT NULL,
    vintage DATE NOT NULL,
    content_hash VARCHAR(64) NOT NULL,

    status VARCHAR(20) NOT NULL DEFAULT 'BUILDING',

    started_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMPTZ,
    published_at TIMESTAMPTZ,

    records_parcelle BIGINT,
    error_message TEXT,

    CONSTRAINT cadastre_gold_snapshot_pkey
        PRIMARY KEY (snapshot_id),

    CONSTRAINT fk_cadastre_gold_snapshot_execution
        FOREIGN KEY (execution_id)
        REFERENCES meta.ingestion_execution (execution_id),

    CONSTRAINT fk_cadastre_gold_snapshot_dataset_version
        FOREIGN KEY (dataset_version_id)
        REFERENCES meta.dataset_version (dataset_version_id),

    CONSTRAINT ck_cadastre_gold_snapshot_status
        CHECK (status IN (
            'BUILDING', 'READY', 'ACTIVE', 'RETIRED', 'FAILED'
        )),

    CONSTRAINT ck_cadastre_gold_snapshot_counts
        CHECK (records_parcelle IS NULL OR records_parcelle >= 0),

    CONSTRAINT ck_cadastre_gold_snapshot_dates
        CHECK (
            (completed_at IS NULL OR completed_at >= started_at)
            AND
            (published_at IS NULL OR completed_at IS NOT NULL)
        ),

    CONSTRAINT ck_cadastre_gold_snapshot_layer
        CHECK (layer_name = 'parcelles')
);

CREATE INDEX idx_cadastre_gold_snapshot_execution
    ON meta.cadastre_gold_snapshot (execution_id);

CREATE INDEX idx_cadastre_gold_snapshot_dataset_version
    ON meta.cadastre_gold_snapshot (dataset_version_id);


-- ============================================================
-- 2. Contrôle du snapshot actif
-- ============================================================

CREATE TABLE meta.cadastre_gold_snapshot_control (
    control_id SMALLINT NOT NULL DEFAULT 1,
    active_snapshot_id UUID,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT cadastre_gold_snapshot_control_pkey
        PRIMARY KEY (control_id),

    CONSTRAINT ck_cadastre_gold_snapshot_control_singleton
        CHECK (control_id = 1),

    CONSTRAINT fk_cadastre_gold_snapshot_control_active
        FOREIGN KEY (active_snapshot_id)
        REFERENCES meta.cadastre_gold_snapshot (snapshot_id)
);

INSERT INTO meta.cadastre_gold_snapshot_control (
    control_id,
    active_snapshot_id
)
VALUES (1, NULL);


-- ============================================================
-- 3. Parcelles cadastrales Gold
-- ============================================================

CREATE TABLE gold.cad_parcelle (
    snapshot_id UUID NOT NULL,
    id VARCHAR NOT NULL,

    commune VARCHAR,
    prefixe VARCHAR,
    section VARCHAR,
    numero VARCHAR,

    contenance INTEGER,
    arpente BOOLEAN,

    created DATE,
    updated DATE,

    geom geometry(MULTIPOLYGON, 4326) NOT NULL,

    geometry_was_repaired BOOLEAN NOT NULL DEFAULT FALSE,
    geometry_validity_reason TEXT,

    source_silver_id BIGINT NOT NULL,
    source_row_number BIGINT NOT NULL,

    CONSTRAINT cad_parcelle_pkey
        PRIMARY KEY (snapshot_id, id),

    CONSTRAINT fk_cad_parcelle_snapshot
        FOREIGN KEY (snapshot_id)
        REFERENCES meta.cadastre_gold_snapshot (snapshot_id),

    CONSTRAINT ck_cad_parcelle_geom_valid
        CHECK (ST_IsValid(geom)),

    CONSTRAINT ck_cad_parcelle_geom_not_empty
        CHECK (NOT ST_IsEmpty(geom)),

    CONSTRAINT ck_cad_parcelle_contenance
        CHECK (contenance IS NULL OR contenance >= 0),

    CONSTRAINT ck_cad_parcelle_source_ids
        CHECK (source_silver_id > 0 AND source_row_number > 0)
);

CREATE INDEX idx_cad_parcelle_geom
    ON gold.cad_parcelle
    USING GIST (geom);

CREATE INDEX idx_cad_parcelle_commune
    ON gold.cad_parcelle (commune);

CREATE INDEX idx_cad_parcelle_section
    ON gold.cad_parcelle (commune, prefixe, section);

CREATE INDEX idx_cad_parcelle_source_silver
    ON gold.cad_parcelle (source_silver_id);

COMMIT;

-- Accès aux schémas
GRANT USAGE ON SCHEMA meta TO ban_app;
GRANT USAGE ON SCHEMA gold TO ban_app;

-- Table de gestion des snapshots
GRANT SELECT, INSERT, UPDATE
ON TABLE meta.cadastre_gold_snapshot
TO ban_app;

-- Table de contrôle du snapshot actif
GRANT SELECT, UPDATE
ON TABLE meta.cadastre_gold_snapshot_control
TO ban_app;

-- Table des parcelles Gold
GRANT SELECT, INSERT
ON TABLE gold.cad_parcelle
TO ban_app;


-- ============================================================
-- Silver - Cadastre : communes
-- Source de vérité : config/cadastre/ingestion.yaml
-- ============================================================

CREATE TABLE IF NOT EXISTS silver.cad_communes (
    silver_id BIGINT GENERATED ALWAYS AS IDENTITY,

    execution_id UUID NOT NULL,

    source_row_number BIGINT NOT NULL,

    id VARCHAR(5) NOT NULL,

    nom VARCHAR(30) NOT NULL,

    created DATE NOT NULL,

    updated DATE NOT NULL,

    geom geometry(MultiPolygon, 4326),

    loaded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_cad_communes
        PRIMARY KEY (silver_id),

    CONSTRAINT fk_cad_communes_execution
        FOREIGN KEY (execution_id)
        REFERENCES meta.ingestion_execution (execution_id),

    CONSTRAINT uq_cad_communes_execution_row
        UNIQUE (execution_id, source_row_number)
);

-- Index secondaires
CREATE INDEX IF NOT EXISTS idx_cad_communes_execution
    ON silver.cad_communes (execution_id);

CREATE INDEX IF NOT EXISTS idx_cad_communes_id
    ON silver.cad_communes (id);

-- Index spatial
CREATE INDEX IF NOT EXISTS idx_cad_communes_geom
    ON silver.cad_communes
    USING GIST (geom);

-- Commentaires de documentation
COMMENT ON TABLE silver.cad_communes IS
    'Communes issues du référentiel cadastral Etalab, couche Silver.';

COMMENT ON COLUMN silver.cad_communes.silver_id IS
    'Identifiant technique unique de la ligne Silver.';

COMMENT ON COLUMN silver.cad_communes.execution_id IS
    'Identifiant de l''exécution d''ingestion Silver ayant chargé la ligne.';

COMMENT ON COLUMN silver.cad_communes.source_row_number IS
    'Numéro ordinal de la feature dans le fichier GeoJSON source.';

COMMENT ON COLUMN silver.cad_communes.id IS
    'Code INSEE de la commune.';

COMMENT ON COLUMN silver.cad_communes.nom IS
    'Nom de la commune selon la source cadastrale.';

COMMENT ON COLUMN silver.cad_communes.created IS
    'Date de création de l''objet dans les données sources.';

COMMENT ON COLUMN silver.cad_communes.updated IS
    'Date de dernière mise à jour de l''objet dans les données sources.';

COMMENT ON COLUMN silver.cad_communes.geom IS
    'Géométrie multipolygonale de la commune en SRID 4326.';

COMMENT ON COLUMN silver.cad_communes.loaded_at IS
    'Horodatage du chargement de la ligne dans Silver.';


GRANT USAGE ON SCHEMA silver TO ban_app;

GRANT INSERT, SELECT
ON TABLE silver.cad_communes
TO ban_app;

GRANT USAGE, SELECT
ON SEQUENCE silver.cad_communes_silver_id_seq
TO ban_app;


CREATE TABLE IF NOT EXISTS silver.cad_sections (
    silver_id BIGINT GENERATED ALWAYS AS IDENTITY,

    execution_id UUID NOT NULL,
    source_row_number BIGINT NOT NULL,

    id VARCHAR(10) NOT NULL,
    commune VARCHAR(5) NOT NULL,
    prefixe VARCHAR(3) NOT NULL,
    code VARCHAR(2) NOT NULL,

    created DATE NOT NULL,
    updated DATE NOT NULL,

    geom geometry(MultiPolygon, 4326),

    loaded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_cad_sections
        PRIMARY KEY (silver_id),

    CONSTRAINT fk_cad_sections_execution
        FOREIGN KEY (execution_id)
        REFERENCES meta.ingestion_execution (execution_id),

    CONSTRAINT uq_cad_sections_execution_row
        UNIQUE (execution_id, source_row_number)
);

CREATE INDEX IF NOT EXISTS idx_cad_sections_execution
    ON silver.cad_sections (execution_id);

CREATE INDEX IF NOT EXISTS idx_cad_sections_id
    ON silver.cad_sections (id);

CREATE INDEX IF NOT EXISTS idx_cad_sections_commune
    ON silver.cad_sections (commune);

CREATE INDEX IF NOT EXISTS idx_cad_sections_geom
    ON silver.cad_sections
    USING GIST (geom);


ALTER TABLE silver.cad_communes
ADD CONSTRAINT uq_cad_communes_id
UNIQUE (id);

ALTER TABLE silver.cad_sections
ADD CONSTRAINT fk_cad_sections_commune
FOREIGN KEY (commune)
REFERENCES silver.cad_communes (id);

CREATE INDEX CONCURRENTLY idx_cad_parcelles_section_lookup
ON silver.cad_parcelles (commune, prefixe, section);

CREATE INDEX idx_cad_sections_lookup
ON silver.cad_sections (commune, prefixe, code);

CREATE TABLE silver.cad_prefixes_sections (
    silver_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    execution_id UUID NOT NULL,
    source_row_number BIGINT NOT NULL,

    id VARCHAR(8) NOT NULL,
    commune VARCHAR(5) NOT NULL,
    prefixe VARCHAR(3) NOT NULL,

    geom geometry(Geometry, 4326),

    loaded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_cad_prefixes_sections_execution
        FOREIGN KEY (execution_id)
        REFERENCES meta.ingestion_execution (execution_id),

    CONSTRAINT uq_cad_prefixes_sections_execution_row
        UNIQUE (execution_id, source_row_number)
);

CREATE INDEX idx_cad_prefixes_sections_execution
    ON silver.cad_prefixes_sections (execution_id);

CREATE INDEX idx_cad_prefixes_sections_id
    ON silver.cad_prefixes_sections (id);

CREATE INDEX idx_cad_prefixes_sections_commune_prefixe
    ON silver.cad_prefixes_sections (commune, prefixe);

CREATE INDEX idx_cad_prefixes_sections_geom
    ON silver.cad_prefixes_sections
    USING GIST (geom);

-- Autoriser l'accès au schéma Silver
GRANT USAGE ON SCHEMA silver TO ban_app;

-- Autoriser la lecture et l'insertion dans la table
GRANT SELECT, INSERT
ON TABLE silver.cad_prefixes_sections
TO ban_app;

-- Autoriser l'utilisation de la séquence de l'identifiant technique
GRANT USAGE, SELECT
ON SEQUENCE silver.cad_prefixes_sections_silver_id_seq
TO ban_app;

CREATE TABLE silver.cad_feuilles (
    silver_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    execution_id UUID NOT NULL,
    source_row_number BIGINT NOT NULL,

    id VARCHAR(12) NOT NULL,
    commune VARCHAR(5) NOT NULL,
    prefixe VARCHAR(3) NOT NULL,
    section VARCHAR(2) NOT NULL,
    numero VARCHAR(2) NOT NULL,
    qualite VARCHAR(2) NOT NULL,
    mode_confection VARCHAR(2) NOT NULL,
    echelle INTEGER NOT NULL,

    created DATE NOT NULL,
    updated DATE NOT NULL,

    geom geometry(MultiPolygon, 4326),

    loaded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_cad_feuilles_execution
        FOREIGN KEY (execution_id)
        REFERENCES meta.ingestion_execution (execution_id),

    CONSTRAINT uq_cad_feuilles_execution_row
        UNIQUE (execution_id, source_row_number)
);

CREATE INDEX idx_cad_feuilles_execution
    ON silver.cad_feuilles (execution_id);

CREATE INDEX idx_cad_feuilles_id
    ON silver.cad_feuilles (id);

CREATE INDEX idx_cad_feuilles_commune
    ON silver.cad_feuilles (commune);

CREATE INDEX idx_cad_feuilles_commune_prefixe_section
    ON silver.cad_feuilles (commune, prefixe, section);

CREATE INDEX idx_cad_feuilles_geom
    ON silver.cad_feuilles USING GIST (geom);

-- Accès au schéma Silver
GRANT USAGE ON SCHEMA silver TO ban_app;

-- Lecture et insertion dans la table
GRANT SELECT, INSERT
ON TABLE silver.cad_feuilles
TO ban_app;

-- Utilisation de la séquence de l'identifiant technique
GRANT USAGE, SELECT
ON SEQUENCE silver.cad_feuilles_silver_id_seq
TO ban_app;

CREATE TABLE IF NOT EXISTS silver.cad_batiments
(
    silver_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    execution_id UUID NOT NULL,
    source_row_number BIGINT NOT NULL,

    type VARCHAR(2) NOT NULL,
    nom VARCHAR(38),
    commune VARCHAR(5) NOT NULL,

    created DATE NOT NULL,
    updated DATE NOT NULL,

    geom geometry(MultiPolygon, 4326),

    loaded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_cad_batiments_execution
        FOREIGN KEY (execution_id)
        REFERENCES meta.ingestion_execution (execution_id),

    CONSTRAINT uq_cad_batiments_execution_row
        UNIQUE (execution_id, source_row_number)
);

CREATE INDEX IF NOT EXISTS idx_cad_batiments_execution
    ON silver.cad_batiments (execution_id);

CREATE INDEX IF NOT EXISTS idx_cad_batiments_commune
    ON silver.cad_batiments (commune);

CREATE INDEX IF NOT EXISTS idx_cad_batiments_type
    ON silver.cad_batiments (type);

CREATE INDEX IF NOT EXISTS idx_cad_batiments_geom
    ON silver.cad_batiments
    USING GIST (geom);

GRANT USAGE ON SCHEMA silver TO ban_app;

GRANT SELECT, INSERT
    ON TABLE silver.cad_batiments
    TO ban_app;

GRANT USAGE, SELECT
    ON SEQUENCE silver.cad_batiments_silver_id_seq
    TO ban_app;

CREATE TABLE IF NOT EXISTS silver.cad_lieux_dits
(
    silver_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    execution_id UUID NOT NULL,
    source_row_number BIGINT NOT NULL,

    nom VARCHAR(89) NOT NULL,
    commune VARCHAR(5) NOT NULL,

    created DATE NOT NULL,
    updated DATE NOT NULL,

    geom geometry(Polygon, 4326),

    loaded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_cad_lieux_dits_execution
        FOREIGN KEY (execution_id)
        REFERENCES meta.ingestion_execution (execution_id),

    CONSTRAINT uq_cad_lieux_dits_execution_row
        UNIQUE (execution_id, source_row_number)
);

CREATE INDEX IF NOT EXISTS idx_cad_lieux_dits_execution
    ON silver.cad_lieux_dits (execution_id);

CREATE INDEX IF NOT EXISTS idx_cad_lieux_dits_commune
    ON silver.cad_lieux_dits (commune);

CREATE INDEX IF NOT EXISTS idx_cad_lieux_dits_geom
    ON silver.cad_lieux_dits
    USING GIST (geom);

GRANT USAGE ON SCHEMA silver TO ban_app;

GRANT SELECT, INSERT
ON TABLE silver.cad_lieux_dits
TO ban_app;

GRANT USAGE, SELECT
ON SEQUENCE silver.cad_lieux_dits_silver_id_seq
TO ban_app;

CREATE TABLE silver.cad_subdivisions_fiscales (
    silver_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    execution_id UUID NOT NULL,
    source_row_number BIGINT NOT NULL,

    parcelle VARCHAR(14),
    lettre VARCHAR(3),

    created DATE NOT NULL,
    updated DATE NOT NULL,

    geom geometry(Polygon, 4326),

    loaded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_cad_subdivisions_fiscales_execution
        FOREIGN KEY (execution_id)
        REFERENCES meta.ingestion_execution (execution_id),

    CONSTRAINT uq_cad_subdivisions_fiscales_execution_row
        UNIQUE (execution_id, source_row_number)
);


CREATE INDEX idx_cad_subdivisions_fiscales_execution
    ON silver.cad_subdivisions_fiscales (execution_id);

CREATE INDEX idx_cad_subdivisions_fiscales_parcelle
    ON silver.cad_subdivisions_fiscales (parcelle);

CREATE INDEX idx_cad_subdivisions_fiscales_lettre
    ON silver.cad_subdivisions_fiscales (lettre);

CREATE INDEX idx_cad_subdivisions_fiscales_geom
    ON silver.cad_subdivisions_fiscales
    USING GIST (geom);

GRANT USAGE ON SCHEMA silver TO ban_app;

GRANT SELECT, INSERT
    ON TABLE silver.cad_subdivisions_fiscales
    TO ban_app;

GRANT USAGE, SELECT
    ON SEQUENCE silver.cad_subdivisions_fiscales_silver_id_seq
    TO ban_app;



BEGIN;

-- ============================================================
-- 1. SECTIONS CADASTRALES
-- ============================================================

CREATE TABLE gold.cad_section (
    snapshot_id UUID NOT NULL,
    id VARCHAR NOT NULL,
    commune VARCHAR NOT NULL,
    prefixe VARCHAR NOT NULL,
    code VARCHAR NOT NULL,

    created DATE NOT NULL,
    updated DATE NOT NULL,

    geom geometry(MultiPolygon, 4326) NOT NULL,

    geometry_was_repaired BOOLEAN NOT NULL DEFAULT FALSE,
    geometry_validity_reason TEXT,

    source_silver_id BIGINT NOT NULL,
    source_row_number BIGINT NOT NULL,

    CONSTRAINT cad_section_pkey
        PRIMARY KEY (snapshot_id, id),

    CONSTRAINT fk_cad_section_snapshot
        FOREIGN KEY (snapshot_id)
        REFERENCES meta.gold_snapshot(snapshot_id),

    CONSTRAINT fk_cad_section_commune
        FOREIGN KEY (snapshot_id, commune)
        REFERENCES gold.cad_communes(snapshot_id, code_insee),

    CONSTRAINT ck_cad_section_geom_not_empty
        CHECK (NOT ST_IsEmpty(geom)),

    CONSTRAINT ck_cad_section_geom_valid
        CHECK (ST_IsValid(geom)),

    CONSTRAINT ck_cad_section_source_ids
        CHECK (
            source_silver_id > 0
            AND source_row_number > 0
        )
);

CREATE INDEX idx_cad_section_commune
    ON gold.cad_section (snapshot_id, commune);

CREATE INDEX idx_cad_section_geom
    ON gold.cad_section
    USING GIST (geom);


-- ============================================================
-- 2. PREFIXES DE SECTIONS CADASTRALES
-- ============================================================

CREATE TABLE gold.cad_prefixe_section (
    snapshot_id UUID NOT NULL,
    id VARCHAR NOT NULL,
    commune VARCHAR NOT NULL,
    prefixe VARCHAR NOT NULL,

    geom geometry(MultiPolygon, 4326) NOT NULL,

    geometry_was_repaired BOOLEAN NOT NULL DEFAULT FALSE,
    geometry_validity_reason TEXT,

    source_silver_id BIGINT NOT NULL,
    source_row_number BIGINT NOT NULL,

    CONSTRAINT cad_prefixe_section_pkey
        PRIMARY KEY (snapshot_id, id),

    CONSTRAINT fk_cad_prefixe_section_snapshot
        FOREIGN KEY (snapshot_id)
        REFERENCES meta.gold_snapshot(snapshot_id),

    CONSTRAINT fk_cad_prefixe_section_commune
        FOREIGN KEY (snapshot_id, commune)
        REFERENCES gold.cad_communes(snapshot_id, code_insee),

    CONSTRAINT ck_cad_prefixe_section_geom_not_empty
        CHECK (NOT ST_IsEmpty(geom)),

    CONSTRAINT ck_cad_prefixe_section_geom_valid
        CHECK (ST_IsValid(geom)),

    CONSTRAINT ck_cad_prefixe_section_source_ids
        CHECK (
            source_silver_id > 0
            AND source_row_number > 0
        )
);

CREATE INDEX idx_cad_prefixe_section_commune
    ON gold.cad_prefixe_section (snapshot_id, commune);

CREATE INDEX idx_cad_prefixe_section_geom
    ON gold.cad_prefixe_section
    USING GIST (geom);

COMMIT;



-- ============================================================
-- GOLD CADASTRE : FEUILLES, BATIMENTS, LIEUX-DITS,
--                 SUBDIVISIONS FISCALES
-- ============================================================

-- ------------------------------------------------------------
-- 1. FEUILLES CADASTRALES
-- ------------------------------------------------------------

CREATE TABLE gold.cad_feuille (
    snapshot_id UUID NOT NULL,
    id VARCHAR(12) NOT NULL,

    commune VARCHAR(5) NOT NULL,
    prefixe VARCHAR(3) NOT NULL,
    section VARCHAR(2) NOT NULL,
    numero VARCHAR(2) NOT NULL,

    qualite VARCHAR(2) NOT NULL,
    mode_confection VARCHAR(2) NOT NULL,
    echelle INTEGER NOT NULL,

    created DATE NOT NULL,
    updated DATE NOT NULL,

    geom geometry(MultiPolygon, 4326) NOT NULL,

    geometry_was_repaired BOOLEAN NOT NULL DEFAULT FALSE,
    geometry_validity_reason TEXT,

    source_silver_id BIGINT NOT NULL,
    source_row_number BIGINT NOT NULL,

    CONSTRAINT pk_cad_feuille
        PRIMARY KEY (snapshot_id, id),

    CONSTRAINT fk_cad_feuille_snapshot
        FOREIGN KEY (snapshot_id)
        REFERENCES meta.gold_snapshot(snapshot_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_cad_feuille_commune
        FOREIGN KEY (snapshot_id, commune)
        REFERENCES gold.cad_communes(snapshot_id, code_insee)
        ON DELETE RESTRICT,

    CONSTRAINT uq_cad_feuille_source
        UNIQUE (snapshot_id, source_silver_id),

    CONSTRAINT ck_cad_feuille_geom_valid
        CHECK (ST_IsValid(geom) AND NOT ST_IsEmpty(geom)),

    CONSTRAINT ck_cad_feuille_source_silver_id
        CHECK (source_silver_id > 0),

    CONSTRAINT ck_cad_feuille_source_row_number
        CHECK (source_row_number > 0)
);

CREATE INDEX ix_cad_feuille_geom
    ON gold.cad_feuille USING GIST (geom);

CREATE INDEX ix_cad_feuille_commune
    ON gold.cad_feuille (snapshot_id, commune);

CREATE INDEX ix_cad_feuille_section
    ON gold.cad_feuille (snapshot_id, commune, prefixe, section);


-- ------------------------------------------------------------
-- 2. BATIMENTS
-- ------------------------------------------------------------

CREATE TABLE gold.cad_batiment (
    snapshot_id UUID NOT NULL,
    source_silver_id BIGINT NOT NULL,

    type VARCHAR(2) NOT NULL,
    nom VARCHAR(38),
    commune VARCHAR(5) NOT NULL,

    created DATE NOT NULL,
    updated DATE NOT NULL,

    geom geometry(MultiPolygon, 4326) NOT NULL,

    geometry_was_repaired BOOLEAN NOT NULL DEFAULT FALSE,
    geometry_validity_reason TEXT,

    source_row_number BIGINT NOT NULL,

    CONSTRAINT pk_cad_batiment
        PRIMARY KEY (snapshot_id, source_silver_id),

    CONSTRAINT fk_cad_batiment_snapshot
        FOREIGN KEY (snapshot_id)
        REFERENCES meta.gold_snapshot(snapshot_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_cad_batiment_commune
        FOREIGN KEY (snapshot_id, commune)
        REFERENCES gold.cad_communes(snapshot_id, code_insee)
        ON DELETE RESTRICT,

    CONSTRAINT ck_cad_batiment_geom_valid
        CHECK (ST_IsValid(geom) AND NOT ST_IsEmpty(geom)),

    CONSTRAINT ck_cad_batiment_source_silver_id
        CHECK (source_silver_id > 0),

    CONSTRAINT ck_cad_batiment_source_row_number
        CHECK (source_row_number > 0)
);

CREATE INDEX ix_cad_batiment_geom
    ON gold.cad_batiment USING GIST (geom);

CREATE INDEX ix_cad_batiment_commune
    ON gold.cad_batiment (snapshot_id, commune);

CREATE INDEX ix_cad_batiment_type
    ON gold.cad_batiment (snapshot_id, type);


-- ------------------------------------------------------------
-- 3. LIEUX-DITS
-- ------------------------------------------------------------

CREATE TABLE gold.cad_lieu_dit (
    snapshot_id UUID NOT NULL,
    source_silver_id BIGINT NOT NULL,

    nom VARCHAR(89) NOT NULL,
    commune VARCHAR(5) NOT NULL,

    created DATE NOT NULL,
    updated DATE NOT NULL,

    geom geometry(MultiPolygon, 4326) NOT NULL,

    geometry_was_repaired BOOLEAN NOT NULL DEFAULT FALSE,
    geometry_validity_reason TEXT,

    source_row_number BIGINT NOT NULL,

    CONSTRAINT pk_cad_lieu_dit
        PRIMARY KEY (snapshot_id, source_silver_id),

    CONSTRAINT fk_cad_lieu_dit_snapshot
        FOREIGN KEY (snapshot_id)
        REFERENCES meta.gold_snapshot(snapshot_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_cad_lieu_dit_commune
        FOREIGN KEY (snapshot_id, commune)
        REFERENCES gold.cad_communes(snapshot_id, code_insee)
        ON DELETE RESTRICT,

    CONSTRAINT ck_cad_lieu_dit_geom_valid
        CHECK (ST_IsValid(geom) AND NOT ST_IsEmpty(geom)),

    CONSTRAINT ck_cad_lieu_dit_source_silver_id
        CHECK (source_silver_id > 0),

    CONSTRAINT ck_cad_lieu_dit_source_row_number
        CHECK (source_row_number > 0)
);

CREATE INDEX ix_cad_lieu_dit_geom
    ON gold.cad_lieu_dit USING GIST (geom);

CREATE INDEX ix_cad_lieu_dit_commune
    ON gold.cad_lieu_dit (snapshot_id, commune);


-- ------------------------------------------------------------
-- 4. SUBDIVISIONS FISCALES
-- ------------------------------------------------------------

CREATE TABLE gold.cad_subdivision_fiscale (
    snapshot_id UUID NOT NULL,
    source_silver_id BIGINT NOT NULL,

    parcelle VARCHAR(14),
    lettre VARCHAR(3),

    created DATE NOT NULL,
    updated DATE NOT NULL,

    geom geometry(MultiPolygon, 4326) NOT NULL,

    geometry_was_repaired BOOLEAN NOT NULL DEFAULT FALSE,
    geometry_validity_reason TEXT,

    source_row_number BIGINT NOT NULL,

    CONSTRAINT pk_cad_subdivision_fiscale
        PRIMARY KEY (snapshot_id, source_silver_id),

    CONSTRAINT fk_cad_subdivision_fiscale_snapshot
        FOREIGN KEY (snapshot_id)
        REFERENCES meta.gold_snapshot(snapshot_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_cad_subdivision_fiscale_parcelle
        FOREIGN KEY (snapshot_id, parcelle)
        REFERENCES gold.cad_parcelle(snapshot_id, id)
        ON DELETE RESTRICT,

    CONSTRAINT ck_cad_subdivision_fiscale_geom_valid
        CHECK (ST_IsValid(geom) AND NOT ST_IsEmpty(geom)),

    CONSTRAINT ck_cad_subdivision_fiscale_source_silver_id
        CHECK (source_silver_id > 0),

    CONSTRAINT ck_cad_subdivision_fiscale_source_row_number
        CHECK (source_row_number > 0)
);

CREATE INDEX ix_cad_subdivision_fiscale_geom
    ON gold.cad_subdivision_fiscale USING GIST (geom);

CREATE INDEX ix_cad_subdivision_fiscale_parcelle
    ON gold.cad_subdivision_fiscale (snapshot_id, parcelle);

CREATE INDEX ix_cad_subdivision_fiscale_lettre
    ON gold.cad_subdivision_fiscale (snapshot_id, lettre);
