
-- ============================================================
-- BAN GEOLOCALISATION
-- Initialisation des schemas META et SILVER
-- PostgreSQL
-- ============================================================
-- Base cible : ban_geolocalisation
--
-- Execution :
-- psql -U ban_app -d ban_geolocalisation \
--      -f sql/01_init_database.sql
--
-- Bronze : fichiers sources sur le systeme de fichiers
-- META   : metadonnees et historique des executions
-- SILVER : donnees BAN structurees
-- GOLD   : futur referentiel metier
-- ============================================================

-- =====================================================
-- 0. CREATION DE LA BASE
-- =====================================================
-- Création du rôle applicatif
CREATE ROLE ban_app
    LOGIN
    PASSWORD 'REMPLACER_PAR_UN_MOT_DE_PASSE_FORT';

-- Autorisation de connexion
ALTER ROLE ban_app
    NOSUPERUSER
    NOCREATEDB
    NOCREATEROLE
    NOREPLICATION;
CREATE DATABASE ban_geolocalisation
    WITH
    OWNER = ban_app
    ENCODING = 'UTF8'
    TEMPLATE = template0;

-- ============================================================
-- 1. CREATION DES SCHEMAS
-- ============================================================

CREATE SCHEMA IF NOT EXISTS meta;
CREATE SCHEMA IF NOT EXISTS silver;
CREATE SCHEMA IF NOT EXISTS gold;


-- ============================================================
-- 2. SCHEMA META
-- Table : ingestion_execution
-- ============================================================

CREATE TABLE IF NOT EXISTS meta.ingestion_execution (

    execution_id UUID PRIMARY KEY,

    source_url TEXT NOT NULL,
    source_filename VARCHAR(255) NOT NULL,
    source_sha256 CHAR(64) NOT NULL,
    file_size_bytes BIGINT NOT NULL,

    started_at TIMESTAMP WITH TIME ZONE NOT NULL,
    completed_at TIMESTAMP WITH TIME ZONE,

    records_read BIGINT NOT NULL DEFAULT 0,
    records_loaded BIGINT NOT NULL DEFAULT 0,

    status VARCHAR(20) NOT NULL DEFAULT 'RUNNING',

    error_message TEXT,

    CONSTRAINT chk_ingestion_status
        CHECK (status IN ('RUNNING', 'SUCCESS', 'FAILED')),

    CONSTRAINT chk_ingestion_records
        CHECK (
            records_read >= 0
            AND records_loaded >= 0
        ),

    CONSTRAINT chk_ingestion_dates
        CHECK (
            completed_at IS NULL
            OR completed_at >= started_at
        ),

    CONSTRAINT chk_ingestion_file_size
        CHECK (file_size_bytes >= 0)
);


-- Index META

CREATE INDEX IF NOT EXISTS idx_ingestion_started_at
    ON meta.ingestion_execution (started_at DESC);

CREATE INDEX IF NOT EXISTS idx_ingestion_status
    ON meta.ingestion_execution (status);


COMMENT ON TABLE meta.ingestion_execution IS
'Historique des executions du pipeline BAN.';

COMMENT ON COLUMN meta.ingestion_execution.execution_id IS
'Identifiant UUID unique de chaque execution.';

COMMENT ON COLUMN meta.ingestion_execution.source_sha256 IS
'Empreinte SHA-256 du fichier source traite.';

COMMENT ON COLUMN meta.ingestion_execution.status IS
'Statut de execution : RUNNING, SUCCESS ou FAILED.';


-- ============================================================
-- 3. SCHEMA SILVER
-- Table : ban_adresse
-- Grain : une ligne source BAN = une ligne SILVER
-- ============================================================

CREATE TABLE IF NOT EXISTS silver.ban_adresse (

    -- Identifiants techniques

    silver_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    execution_id UUID NOT NULL,

    source_row_number BIGINT NOT NULL,


    -- Identifiants source

    id VARCHAR(100),
    id_fantoir VARCHAR(50),


    -- Adresse

    numero VARCHAR(20),
    rep VARCHAR(20),
    nom_voie VARCHAR(255),


    -- Commune

    code_postal VARCHAR(10),
    code_insee VARCHAR(10),
    nom_commune VARCHAR(255),

    code_insee_ancienne_commune VARCHAR(10),
    nom_ancienne_commune VARCHAR(255),


    -- Coordonnees Lambert 93

    x NUMERIC(12,3),
    y NUMERIC(12,3),


    -- Coordonnees WGS84

    lon NUMERIC(11,8),
    lat NUMERIC(11,8),


    -- Position et denomination

    type_position VARCHAR(50),

    alias VARCHAR(255),
    nom_ld TEXT,

    libelle_acheminement VARCHAR(255),
    nom_afnor VARCHAR(255),

    source_position VARCHAR(50),
    source_nom_voie VARCHAR(50),


    -- Certification

    certification_commune SMALLINT,


    -- References cadastrales

    cad_parcelles TEXT,


    -- Identifiants BAN

    id_ban_adresse VARCHAR(36),
    id_ban_toponyme VARCHAR(36),
    id_ban_commune VARCHAR(36),


    -- Metadonnees techniques

    loaded_at TIMESTAMP WITH TIME ZONE NOT NULL
        DEFAULT CURRENT_TIMESTAMP,


    -- Contraintes

    CONSTRAINT fk_silver_execution
        FOREIGN KEY (execution_id)
        REFERENCES meta.ingestion_execution (execution_id),

    CONSTRAINT uq_silver_execution_row
        UNIQUE (execution_id, source_row_number),

    CONSTRAINT chk_silver_certification
        CHECK (
            certification_commune IS NULL
            OR certification_commune IN (0, 1)
        ),

    CONSTRAINT chk_silver_source_row
        CHECK (source_row_number > 0)
);


-- ============================================================
-- 4. INDEX SILVER
-- ============================================================

CREATE INDEX IF NOT EXISTS idx_silver_execution
    ON silver.ban_adresse (execution_id);

CREATE INDEX IF NOT EXISTS idx_silver_code_insee
    ON silver.ban_adresse (code_insee);

CREATE INDEX IF NOT EXISTS idx_silver_id_ban_adresse
    ON silver.ban_adresse (id_ban_adresse);

CREATE INDEX IF NOT EXISTS idx_silver_id_ban_toponyme
    ON silver.ban_adresse (id_ban_toponyme);

CREATE INDEX IF NOT EXISTS idx_silver_id_ban_commune
    ON silver.ban_adresse (id_ban_commune);

CREATE INDEX IF NOT EXISTS idx_silver_id_fantoir
    ON silver.ban_adresse (id_fantoir);


-- ============================================================
-- 5. COMMENTAIRES SILVER
-- ============================================================

COMMENT ON TABLE silver.ban_adresse IS
'Données BAN structurées, conservant le grain du fichier source.';

COMMENT ON COLUMN silver.ban_adresse.silver_id IS
'Identifiant technique interne de la ligne Silver.';

COMMENT ON COLUMN silver.ban_adresse.execution_id IS
'Référence vers l execution ayant chargé cette ligne.';

COMMENT ON COLUMN silver.ban_adresse.source_row_number IS
'Numéro de ligne dans le fichier CSV source, hors en-tête.';

COMMENT ON COLUMN silver.ban_adresse.id_fantoir IS
'Référence FANTOIR historique fournie par la BAN.';

COMMENT ON COLUMN silver.ban_adresse.cad_parcelles IS
'Liste des références cadastrales telle que fournie par la source.';

COMMENT ON COLUMN silver.ban_adresse.x IS
'Coordonnée X en projection Lambert-93 (EPSG:2154).';

COMMENT ON COLUMN silver.ban_adresse.y IS
'Coordonnée Y en projection Lambert-93 (EPSG:2154).';

COMMENT ON COLUMN silver.ban_adresse.lon IS
'Longitude WGS84 (EPSG:4326).';

COMMENT ON COLUMN silver.ban_adresse.lat IS
'Latitude WGS84 (EPSG:4326).';


-- ============================================================
-- 6. VERIFICATION DE L'INITIALISATION
-- ============================================================

GRANT USAGE, CREATE ON SCHEMA meta TO ban_app;
GRANT USAGE, CREATE ON SCHEMA silver TO ban_app;
GRANT USAGE, CREATE ON SCHEMA gold TO ban_app;

GRANT SELECT, INSERT, UPDATE, DELETE
ON ALL TABLES IN SCHEMA meta TO ban_app;

GRANT SELECT, INSERT, UPDATE, DELETE
ON ALL TABLES IN SCHEMA silver TO ban_app;

GRANT SELECT, INSERT, UPDATE, DELETE
ON ALL TABLES IN SCHEMA gold TO ban_app;

GRANT USAGE, SELECT, UPDATE
ON ALL SEQUENCES IN SCHEMA meta TO ban_app;

GRANT USAGE, SELECT, UPDATE
ON ALL SEQUENCES IN SCHEMA silver TO ban_app;

GRANT USAGE, SELECT, UPDATE
ON ALL SEQUENCES IN SCHEMA gold TO ban_app;

SELECT
    table_schema,
    table_name
FROM information_schema.tables
WHERE table_schema IN ('meta', 'silver', 'gold')
  AND table_type = 'BASE TABLE'
ORDER BY table_schema, table_name;



-- ============================================================
-- BAN GEOLOCALISATION
-- GOLD - Création du modèle relationnel
-- Fichier : sql/02_create_gold.sql
--
-- ATTENTION :
-- Les tables Gold existantes sont supprimées puis recréées.
-- Les données présentes dans ces tables seront perdues.
--
-- Dépendance :
--   meta.ingestion_execution(execution_id)
--
-- Aucune dépendance FK vers silver.ban_adresse :
-- le snapshot Silver est remplacé à chaque ingestion.
-- ============================================================

BEGIN;

-- ============================================================
-- 1. SUPPRESSION DES TABLES EXISTANTES
-- ============================================================

-- Supprimer d'abord les tables dépendantes.

DROP TABLE IF EXISTS gold.adresse_parcelle;
DROP TABLE IF EXISTS gold.adresse;
DROP TABLE IF EXISTS gold.toponyme;
DROP TABLE IF EXISTS gold.parcelle;
DROP TABLE IF EXISTS gold.commune;


-- ============================================================
-- 2. COMMUNE
-- ============================================================

CREATE TABLE gold.commune (
    commune_id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Identifiant métier
    code_insee VARCHAR(10) NOT NULL,

    -- Identifiant externe BAN
    id_ban_commune VARCHAR(36),

    nom_commune VARCHAR(255),

    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_gold_commune
        PRIMARY KEY (commune_id),

    CONSTRAINT uq_gold_commune_code_insee
        UNIQUE (code_insee)
);

-- Un identifiant BAN ne peut être associé qu'à une commune.
CREATE UNIQUE INDEX uq_gold_commune_id_ban
    ON gold.commune (id_ban_commune)
    WHERE id_ban_commune IS NOT NULL;

COMMENT ON TABLE gold.commune IS
    'Référentiel des communes issues de la Base Adresse Nationale.';

COMMENT ON COLUMN gold.commune.code_insee IS
    'Code INSEE de la commune, clé métier candidate.';

COMMENT ON COLUMN gold.commune.id_ban_commune IS
    'Identifiant externe de la commune dans la BAN.';


-- ============================================================
-- 3. TOPONYME
-- ============================================================

CREATE TABLE gold.toponyme (
    toponyme_id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Identifiant externe BAN
    id_ban_toponyme VARCHAR(36) NOT NULL,

    -- Référence historique
    id_fantoir VARCHAR(50),

    nom_voie VARCHAR(255),

    -- Commune de rattachement
    commune_id BIGINT,

    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_gold_toponyme
        PRIMARY KEY (toponyme_id),

    CONSTRAINT uq_gold_toponyme_id_ban
        UNIQUE (id_ban_toponyme),

    CONSTRAINT fk_gold_toponyme_commune
        FOREIGN KEY (commune_id)
        REFERENCES gold.commune (commune_id)
        ON DELETE RESTRICT
);

CREATE INDEX idx_gold_toponyme_commune
    ON gold.toponyme (commune_id);

CREATE INDEX idx_gold_toponyme_fantoir
    ON gold.toponyme (id_fantoir);

COMMENT ON TABLE gold.toponyme IS
    'Référentiel des toponymes identifiés dans la BAN.';

COMMENT ON COLUMN gold.toponyme.id_ban_toponyme IS
    'Identifiant externe BAN du toponyme.';

COMMENT ON COLUMN gold.toponyme.id_fantoir IS
    'Référence historique FANTOIR, conservée sans assimilation à un identifiant TOPO.';


-- ============================================================
-- 4. PARCELLE
-- ============================================================

CREATE TABLE gold.parcelle (
    parcelle_id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Référence cadastrale complète telle que fournie par la BAN
    reference_cadastrale VARCHAR(30) NOT NULL,

    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_gold_parcelle
        PRIMARY KEY (parcelle_id),

    CONSTRAINT uq_gold_parcelle_reference
        UNIQUE (reference_cadastrale)
);

COMMENT ON TABLE gold.parcelle IS
    'Référentiel des références cadastrales associées aux adresses BAN.';

COMMENT ON COLUMN gold.parcelle.reference_cadastrale IS
    'Référence cadastrale complète conservée telle que fournie par la BAN.';


-- ============================================================
-- 5. ADRESSE
-- ============================================================

CREATE TABLE gold.adresse (
    adresse_id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Identifiant externe BAN (non systématiquement renseigné)
    id_ban_adresse VARCHAR(36),

    -- Traçabilité de la ligne source
    source_execution_id UUID NOT NULL,
    source_row_number BIGINT NOT NULL,

    -- Rattachements aux référentiels Gold
    commune_id BIGINT,
    toponyme_id BIGINT,

    -- Informations d'adresse
    numero VARCHAR(20),
    rep VARCHAR(20),
    nom_voie VARCHAR(255),
    code_postal VARCHAR(10),

    -- Informations relatives à l'ancienne commune
    code_insee_ancienne_commune VARCHAR(10),
    nom_ancienne_commune VARCHAR(255),

    -- Informations complémentaires
    alias VARCHAR(255),
    nom_ld TEXT,
    libelle_acheminement VARCHAR(255),
    nom_afnor VARCHAR(255),

    -- Référence historique
    id_fantoir VARCHAR(50),

    -- Coordonnées géographiques WGS84
    lon NUMERIC(11,8),
    lat NUMERIC(11,8),

    -- Coordonnées projetées Lambert-93
    x NUMERIC(12,3),
    y NUMERIC(12,3),

    -- Qualification de la position
    type_position VARCHAR(50),
    source_position VARCHAR(50),
    source_nom_voie VARCHAR(50),
    certification_commune SMALLINT,

    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_gold_adresse
        PRIMARY KEY (adresse_id),

    CONSTRAINT fk_gold_adresse_execution
        FOREIGN KEY (source_execution_id)
        REFERENCES meta.ingestion_execution (execution_id)
        ON DELETE RESTRICT,

    CONSTRAINT fk_gold_adresse_commune
        FOREIGN KEY (commune_id)
        REFERENCES gold.commune (commune_id)
        ON DELETE RESTRICT,

    CONSTRAINT fk_gold_adresse_toponyme
        FOREIGN KEY (toponyme_id)
        REFERENCES gold.toponyme (toponyme_id)
        ON DELETE RESTRICT,

    CONSTRAINT uq_gold_adresse_source
        UNIQUE (source_execution_id, source_row_number),

    CONSTRAINT ck_gold_adresse_source_row
        CHECK (source_row_number > 0),

    CONSTRAINT ck_gold_adresse_certification
        CHECK (
            certification_commune IS NULL
            OR certification_commune IN (0, 1)
        )
);

-- Un identifiant BAN renseigné ne peut correspondre
-- qu'à une seule adresse Gold.
CREATE UNIQUE INDEX uq_gold_adresse_id_ban
    ON gold.adresse (id_ban_adresse)
    WHERE id_ban_adresse IS NOT NULL;

CREATE INDEX idx_gold_adresse_commune
    ON gold.adresse (commune_id);

CREATE INDEX idx_gold_adresse_toponyme
    ON gold.adresse (toponyme_id);

CREATE INDEX idx_gold_adresse_code_postal
    ON gold.adresse (code_postal);

CREATE INDEX idx_gold_adresse_fantoir
    ON gold.adresse (id_fantoir);

CREATE INDEX idx_gold_adresse_execution
    ON gold.adresse (source_execution_id);

CREATE INDEX idx_gold_adresse_code_ancienne_commune
    ON gold.adresse (code_insee_ancienne_commune);

COMMENT ON TABLE gold.adresse IS
    'Référentiel métier des adresses issues de la BAN.';

COMMENT ON COLUMN gold.adresse.id_ban_adresse IS
    'Identifiant externe BAN, nullable car absent de certaines lignes sources.';

COMMENT ON COLUMN gold.adresse.source_execution_id IS
    'Identifiant de l''exécution d''ingestion ayant produit la ligne source.';

COMMENT ON COLUMN gold.adresse.source_row_number IS
    'Numéro de ligne dans le fichier source de cette exécution.';

COMMENT ON COLUMN gold.adresse.nom_ld IS
    'Nom du lieu-dit, conservé sans troncature.';

COMMENT ON COLUMN gold.adresse.code_insee_ancienne_commune IS
    'Code INSEE de l''ancienne commune, conservé comme attribut de l''adresse.';


-- ============================================================
-- 6. ASSOCIATION ADRESSE - PARCELLE
-- ============================================================

CREATE TABLE gold.adresse_parcelle (
    adresse_id BIGINT NOT NULL,
    parcelle_id BIGINT NOT NULL,

    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_gold_adresse_parcelle
        PRIMARY KEY (adresse_id, parcelle_id),

    CONSTRAINT fk_gold_adresse_parcelle_adresse
        FOREIGN KEY (adresse_id)
        REFERENCES gold.adresse (adresse_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_gold_adresse_parcelle_parcelle
        FOREIGN KEY (parcelle_id)
        REFERENCES gold.parcelle (parcelle_id)
        ON DELETE CASCADE
);

CREATE INDEX idx_gold_adresse_parcelle_parcelle
    ON gold.adresse_parcelle (parcelle_id);

COMMENT ON TABLE gold.adresse_parcelle IS
    'Association plusieurs-à-plusieurs entre les adresses et les parcelles cadastrales.';


-- ============================================================
-- 7. FIN DE TRANSACTION
-- ============================================================

COMMIT;



ALTER TABLE meta.ingestion_execution
    ADD COLUMN acquisition_id UUID,
    ADD COLUMN department_code VARCHAR,
    ADD COLUMN layer_name VARCHAR;

ALTER TABLE meta.ingestion_execution
    ADD CONSTRAINT fk_ingestion_execution_acquisition_dataset
    FOREIGN KEY (
        acquisition_id,
        department_code,
        layer_name
    )
    REFERENCES meta.acquisition_dataset (
        acquisition_id,
        department_code,
        layer_name
    );

ALTER TABLE meta.ingestion_execution
    ADD CONSTRAINT chk_ingestion_execution_dataset_reference
    CHECK (
        (
            acquisition_id IS NULL
            AND department_code IS NULL
            AND layer_name IS NULL
        )
        OR
        (
            acquisition_id IS NOT NULL
            AND department_code IS NOT NULL
            AND layer_name IS NOT NULL
        )
    );
-- ============================================================
-- FIN DU SCRIPT
-- ============================================================

-- ============================================================
-- FIN DU SCRIPT
-- ============================================================
