-- ============================================================================
-- BAN Geolocalisation - Integration BAN / Cadastre - v2 GENERIQUE
-- PostgreSQL 19 / PostGIS
--
-- Principes :
--   * aucune modification des donnees Gold BAN/Cadastre ni de leurs snapshots ;
--   * selection dynamique de TOUS les snapshots BAN actifs sur des perimetres
--     non chevauchants (department ou department_set) ;
--   * selection dynamique de TOUS les snapshots Cadastre actifs, un par
--     departement (scope_type=department) ;
--   * rapprochement de chaque commune/adresse/parcelle avec le snapshot
--     cadastral du departement correspondant ;
--   * conservation des identifiants de snapshots sur chaque ligne ;
--   * cadastre_snapshot_id reste NULL si aucun snapshot cadastral actif ne
--     couvre le departement concerne ;
--   * toutes les decisions manuelles restent rattachees aux snapshots exacts.
--
-- L'ajout d'un departement ne necessite pas de modifier ce script : il faut
-- publier le snapshot BAN correspondant et le snapshot Cadastre correspondant,
-- avec des scope_key conformes au registre meta.
--
-- Aucune commande DROP/TRUNCATE/UPDATE/DELETE n'est executee sur gold ou meta.
-- Installation initiale uniquement : le script s'arrete si un objet integration
-- cible existe deja. Ne pas le relancer aveuglement apres une erreur.
-- ============================================================================

BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ;

CREATE SCHEMA IF NOT EXISTS integration;

-- ----------------------------------------------------------------------------
-- 0. Protection contre une installation partielle ou une collision de noms
-- ----------------------------------------------------------------------------
DO $$
DECLARE
    v_name TEXT;
    v_targets TEXT[] := ARRAY[
        'integration_definition',
        'department_code_from_insee',
        'assert_ban_cadastre_configuration',
        'v_ban_cadastre_active_ban_snapshots',
        'v_ban_cadastre_active_ban_departments',
        'v_ban_cadastre_active_cadastre_snapshots',
        'mv_ban_cadastre_commune',
        'mv_ban_cadastre_parcelle',
        'mv_ban_cadastre_adresse_parcelle',
        'mv_ban_cadastre_adresse_spatiale',
        'ban_cadastre_match_decision',
        'ban_cadastre_match_override',
        'v_ban_cadastre_match_decision_latest',
        'v_ban_cadastre_match_override_latest',
        'v_ban_cadastre_parcelle_effective',
        'v_ban_cadastre_adresse_spatiale_effective'
    ];
BEGIN
    FOREACH v_name IN ARRAY v_targets LOOP
        IF to_regclass(format('integration.%I', v_name)) IS NOT NULL
           OR to_regprocedure(format('integration.%I(text)', v_name)) IS NOT NULL
           OR to_regprocedure(format('integration.%I()', v_name)) IS NOT NULL THEN
            RAISE EXCEPTION
                'Objet integration.% existe deja. Installation arretee sans remplacement.',
                v_name;
        END IF;
    END LOOP;

    IF to_regclass('meta.gold_snapshot_control') IS NULL
       OR to_regclass('meta.gold_snapshot') IS NULL THEN
        RAISE EXCEPTION 'Metadonnees Gold absentes : meta.gold_snapshot_control / meta.gold_snapshot.';
    END IF;

    IF to_regclass('gold.commune') IS NULL
       OR to_regclass('gold.adresse') IS NULL
       OR to_regclass('gold.parcelle') IS NULL
       OR to_regclass('gold.adresse_parcelle') IS NULL
       OR to_regclass('gold.cad_communes') IS NULL
       OR to_regclass('gold.cad_parcelle') IS NULL THEN
        RAISE EXCEPTION 'Une ou plusieurs tables Gold BAN/Cadastre sont absentes.';
    END IF;

    IF to_regtype('geometry') IS NULL
       OR to_regprocedure('st_covers(geometry,geometry)') IS NULL
       OR to_regprocedure('st_makepoint(double precision,double precision)') IS NULL
       OR to_regprocedure('st_setsrid(geometry,integer)') IS NULL THEN
        RAISE EXCEPTION 'PostGIS ou les fonctions geometriques requises sont absents.';
    END IF;
END;
$$;

-- ----------------------------------------------------------------------------
-- 1. Configuration declarative de l'integration
--    Les noms de domaines/publications ne sont pas disperses dans les requetes.
--    Les traitements restent specialises BAN/Cadastre, mais leur perimetre est
--    pilote par les metadonnees et non par des numeros de departement en dur.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS integration.integration_definition (
    integration_code VARCHAR(80) PRIMARY KEY,
    source_domain_name VARCHAR(80) NOT NULL,
    source_publication_name VARCHAR(120) NOT NULL,
    source_scope_types TEXT[] NOT NULL,
    target_domain_name VARCHAR(80) NOT NULL,
    target_publication_name VARCHAR(120) NOT NULL,
    target_scope_type VARCHAR(40) NOT NULL,
    is_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    definition_version INTEGER NOT NULL DEFAULT 2,
    definition_config JSONB NOT NULL DEFAULT '{}'::JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_int_definition_scope_types
        CHECK (CARDINALITY(source_scope_types) > 0),
    CONSTRAINT ck_int_definition_version
        CHECK (definition_version > 0)
);

INSERT INTO integration.integration_definition (
    integration_code,
    source_domain_name,
    source_publication_name,
    source_scope_types,
    target_domain_name,
    target_publication_name,
    target_scope_type,
    is_enabled,
    definition_version,
    definition_config
)
VALUES (
    'BAN_CADASTRE',
    'ban',
    'referentiel_adresses',
    ARRAY['department', 'department_set']::TEXT[],
    'cadastre',
    'referentiel_cadastral',
    'department',
    TRUE,
    2,
    '{}'::JSONB
);

-- ----------------------------------------------------------------------------
-- 2. Fonction commune de derivation du code departement depuis le code INSEE
--    01..95 -> 2 caracteres ; 2A/2B -> 2 ; 97x/98x -> 3.
--    Le rapprochement se base ensuite sur les scopes actifs, pas sur une liste
--    de departements codee dans les requetes.
-- ----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION integration.department_code_from_insee(p_code_insee TEXT)
RETURNS TEXT
LANGUAGE SQL
IMMUTABLE
STRICT
PARALLEL SAFE
AS $$
    SELECT CASE
        WHEN UPPER(BTRIM(p_code_insee)) ~ '^2[AB]' THEN LEFT(UPPER(BTRIM(p_code_insee)), 2)
        WHEN UPPER(BTRIM(p_code_insee)) ~ '^(97|98)[0-9]' THEN LEFT(UPPER(BTRIM(p_code_insee)), 3)
        WHEN UPPER(BTRIM(p_code_insee)) ~ '^[0-9]{2}' THEN LEFT(UPPER(BTRIM(p_code_insee)), 2)
        ELSE NULL
    END;
$$;

-- ----------------------------------------------------------------------------
-- 3. Vues de resolution dynamique des snapshots actifs
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW integration.v_ban_cadastre_active_ban_snapshots AS
SELECT
    c.active_snapshot_id AS ban_snapshot_id,
    c.scope_type,
    c.scope_key
FROM integration.integration_definition d
JOIN meta.gold_snapshot_control c
  ON c.domain_name = d.source_domain_name
 AND c.publication_name = d.source_publication_name
JOIN meta.gold_snapshot s
  ON s.snapshot_id = c.active_snapshot_id
 AND s.domain_name = d.source_domain_name
 AND s.status = 'ACTIVE'
WHERE d.integration_code = 'BAN_CADASTRE'
  AND d.is_enabled
  AND c.active_snapshot_id IS NOT NULL;

CREATE OR REPLACE VIEW integration.v_ban_cadastre_active_ban_departments AS
SELECT
    b.ban_snapshot_id,
    UPPER(BTRIM(x.department_code)) AS department_code
FROM integration.v_ban_cadastre_active_ban_snapshots b
CROSS JOIN LATERAL regexp_split_to_table(
    SUBSTRING(UPPER(BTRIM(b.scope_key)) FROM '^DEPARTMENTS:(.*)$'),
    ','
) AS x(department_code)
WHERE b.scope_type = 'department_set'
UNION ALL
SELECT
    b.ban_snapshot_id,
    SUBSTRING(UPPER(BTRIM(b.scope_key)) FROM '^DEPARTMENT:([A-Z0-9]{2,3})$')
        AS department_code
FROM integration.v_ban_cadastre_active_ban_snapshots b
WHERE b.scope_type = 'department';

CREATE OR REPLACE VIEW integration.v_ban_cadastre_active_cadastre_snapshots AS
SELECT
    c.active_snapshot_id AS cadastre_snapshot_id,
    UPPER(BTRIM(c.scope_key)) AS scope_key,
    SUBSTRING(UPPER(BTRIM(c.scope_key)) FROM '^DEPARTMENT:([A-Z0-9]{2,3})$')
        AS department_code
FROM integration.integration_definition d
JOIN meta.gold_snapshot_control c
  ON c.domain_name = d.target_domain_name
 AND c.publication_name = d.target_publication_name
 AND c.scope_type = d.target_scope_type
JOIN meta.gold_snapshot s
  ON s.snapshot_id = c.active_snapshot_id
 AND s.domain_name = d.target_domain_name
 AND s.status = 'ACTIVE'
WHERE d.integration_code = 'BAN_CADASTRE'
  AND d.is_enabled
  AND c.active_snapshot_id IS NOT NULL;

-- ----------------------------------------------------------------------------
-- 4. Controle central de validite des scopes actifs
--    Il autorise plusieurs snapshots BAN/Cadastre, mais refuse les chevauchements
--    qui pourraient produire des doubles rapprochements ambigus.
-- ----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION integration.assert_ban_cadastre_configuration()
RETURNS VOID
LANGUAGE plpgsql
AS $$
DECLARE
    v_definition integration.integration_definition%ROWTYPE;
    v_count BIGINT;
BEGIN
    SELECT *
      INTO v_definition
    FROM integration.integration_definition
    WHERE integration_code = 'BAN_CADASTRE'
      AND is_enabled;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Definition BAN_CADASTRE absente ou desactivee.';
    END IF;

    -- Tout pointeur non nul doit viser un snapshot du bon domaine en statut ACTIVE.
    SELECT COUNT(*)
      INTO v_count
    FROM meta.gold_snapshot_control c
    LEFT JOIN meta.gold_snapshot s
      ON s.snapshot_id = c.active_snapshot_id
    WHERE c.active_snapshot_id IS NOT NULL
      AND (
          (c.domain_name = v_definition.source_domain_name
           AND c.publication_name = v_definition.source_publication_name)
          OR
          (c.domain_name = v_definition.target_domain_name
           AND c.publication_name = v_definition.target_publication_name)
      )
      AND (
          s.snapshot_id IS NULL
          OR s.domain_name IS DISTINCT FROM c.domain_name
          OR s.status IS DISTINCT FROM 'ACTIVE'
      );

    IF v_count > 0 THEN
        RAISE EXCEPTION 'Pointeur(s) actif(s) Gold incoherent(s) : %.', v_count;
    END IF;

    SELECT COUNT(*) INTO v_count
    FROM integration.v_ban_cadastre_active_ban_snapshots;
    IF v_count = 0 THEN
        RAISE EXCEPTION 'Aucun snapshot BAN actif pour la publication configuree.';
    END IF;

    -- BAN accepte des scopes department ou department_set, sans cle invalide.
    SELECT COUNT(*) INTO v_count
    FROM meta.gold_snapshot_control c
    WHERE c.domain_name = v_definition.source_domain_name
      AND c.publication_name = v_definition.source_publication_name
      AND c.active_snapshot_id IS NOT NULL
      AND (c.scope_type IS NULL OR c.scope_key IS NULL OR NOT (
          (c.scope_type = ANY(v_definition.source_scope_types)
           AND c.scope_type = 'department'
           AND UPPER(BTRIM(c.scope_key)) ~ '^DEPARTMENT:[A-Z0-9]{2,3}$')
          OR
          (c.scope_type = ANY(v_definition.source_scope_types)
           AND c.scope_type = 'department_set'
           AND UPPER(BTRIM(c.scope_key)) ~ '^DEPARTMENTS:[A-Z0-9]{2,3}(,[A-Z0-9]{2,3})*$')
      ));
    IF v_count > 0 THEN
        RAISE EXCEPTION 'Scope BAN actif non supporte ou scope_key invalide : %.', v_count;
    END IF;

    -- Un departement ne doit appartenir qu'a un seul snapshot BAN actif.
    SELECT COUNT(*) INTO v_count
    FROM (
        SELECT department_code
        FROM integration.v_ban_cadastre_active_ban_departments
        GROUP BY department_code
        HAVING COUNT(*) > 1
    ) AS overlapping_departments;
    IF v_count > 0 THEN
        RAISE EXCEPTION 'Scopes BAN actifs chevauchants : % departement(s).', v_count;
    END IF;

    SELECT COUNT(*) INTO v_count
    FROM integration.v_ban_cadastre_active_cadastre_snapshots;
    IF v_count = 0 THEN
        RAISE EXCEPTION 'Aucun snapshot Cadastre actif pour la publication configuree.';
    END IF;

    -- La publication Cadastre est geree par departement dans ce modele.
    SELECT COUNT(*) INTO v_count
    FROM meta.gold_snapshot_control c
    WHERE c.domain_name = v_definition.target_domain_name
      AND c.publication_name = v_definition.target_publication_name
      AND c.active_snapshot_id IS NOT NULL
      AND (
          c.scope_type IS DISTINCT FROM v_definition.target_scope_type
          OR c.scope_key IS NULL
          OR UPPER(BTRIM(c.scope_key)) !~ '^DEPARTMENT:[A-Z0-9]{2,3}$'
      );
    IF v_count > 0 THEN
        RAISE EXCEPTION 'Scope Cadastre actif non supporte ou scope_key invalide : %.', v_count;
    END IF;

    -- Un snapshot ne doit pas etre reference par plusieurs controles BAN.
    SELECT COUNT(*) INTO v_count
    FROM (
        SELECT ban_snapshot_id
        FROM integration.v_ban_cadastre_active_ban_snapshots
        GROUP BY ban_snapshot_id
        HAVING COUNT(*) > 1
    ) duplicate_ban_snapshots;
    IF v_count > 0 THEN
        RAISE EXCEPTION 'Un meme snapshot BAN est reference par plusieurs controles actifs.';
    END IF;

    -- Un snapshot ne doit pas etre reference par plusieurs controles Cadastre.
    SELECT COUNT(*) INTO v_count
    FROM (
        SELECT cadastre_snapshot_id
        FROM integration.v_ban_cadastre_active_cadastre_snapshots
        GROUP BY cadastre_snapshot_id
        HAVING COUNT(*) > 1
    ) duplicate_cadastre_snapshots;
    IF v_count > 0 THEN
        RAISE EXCEPTION 'Un meme snapshot Cadastre est reference par plusieurs controles actifs.';
    END IF;

    -- Un seul snapshot actif par departement cadastral.
    SELECT COUNT(*) INTO v_count
    FROM (
        SELECT department_code
        FROM integration.v_ban_cadastre_active_cadastre_snapshots
        GROUP BY department_code
        HAVING COUNT(*) > 1
    ) duplicates;
    IF v_count > 0 THEN
        RAISE EXCEPTION 'Plusieurs snapshots Cadastre actifs pour un meme departement : %.', v_count;
    END IF;
END;
$$;

SELECT integration.assert_ban_cadastre_configuration();

-- Verifier les tables sources et fonctions apres resolution des snapshots.
DO $$
BEGIN
    IF to_regprocedure('integration.department_code_from_insee(text)') IS NULL
       OR to_regprocedure('integration.assert_ban_cadastre_configuration()') IS NULL THEN
        RAISE EXCEPTION 'Fonctions de support integration absentes.';
    END IF;
END;
$$;

-- ----------------------------------------------------------------------------
-- 5. COMMUNES : une ligne par commune BAN, avec le snapshot Cadastre du meme
--    departement. Une absence de snapshot cadastral est explicite et conservee.
-- ----------------------------------------------------------------------------
CREATE MATERIALIZED VIEW IF NOT EXISTS integration.mv_ban_cadastre_commune AS
WITH ban_communes AS (
    SELECT
        s.ban_snapshot_id,
        b.commune_id AS ban_commune_id,
        BTRIM(b.code_insee) AS code_insee,
        integration.department_code_from_insee(b.code_insee) AS department_code,
        b.id_ban_commune,
        b.nom_commune AS ban_nom_commune
    FROM integration.v_ban_cadastre_active_ban_snapshots s
    JOIN gold.commune b
      ON b.snapshot_id = s.ban_snapshot_id
)
SELECT
    b.ban_snapshot_id,
    c.cadastre_snapshot_id,
    b.department_code AS cadastre_department_code,
    b.ban_commune_id,
    b.code_insee,
    b.id_ban_commune,
    b.ban_nom_commune,
    cc.commune_id AS cadastre_commune_id,
    cc.nom_commune AS cadastre_nom_commune,
    cc.id_ban_commune AS cadastre_id_ban_commune,
    CASE
        WHEN b.department_code IS NULL THEN 'UNRESOLVED_DEPARTMENT_CODE'
        WHEN c.cadastre_snapshot_id IS NULL THEN 'CADASTRE_SNAPSHOT_NOT_AVAILABLE'
        WHEN cc.commune_id IS NULL THEN 'COMMUNE_NOT_FOUND_IN_CADASTRE'
        ELSE 'MATCHED_INSEE'
    END AS match_status,
    CURRENT_TIMESTAMP AS refreshed_at
FROM ban_communes b
LEFT JOIN integration.v_ban_cadastre_active_cadastre_snapshots c
  ON c.department_code = b.department_code
LEFT JOIN gold.cad_communes cc
  ON cc.snapshot_id = c.cadastre_snapshot_id
 AND BTRIM(cc.code_insee) = b.code_insee
WITH DATA;

CREATE UNIQUE INDEX IF NOT EXISTS ux_int_ban_cad_commune
    ON integration.mv_ban_cadastre_commune (ban_snapshot_id, ban_commune_id);
CREATE INDEX IF NOT EXISTS ix_int_ban_cad_commune_code
    ON integration.mv_ban_cadastre_commune (code_insee);
CREATE INDEX IF NOT EXISTS ix_int_ban_cad_commune_status
    ON integration.mv_ban_cadastre_commune (match_status);
CREATE INDEX IF NOT EXISTS ix_int_ban_cad_commune_department
    ON integration.mv_ban_cadastre_commune (cadastre_department_code);

-- ----------------------------------------------------------------------------
-- 6. PARCELLES : reference cadastrale exacte, coherence communale et resolution
--    du snapshot Cadastre par departement derive des communes associees.
--    Une parcelle reliee a plusieurs departements produit une ligne par scope.
-- ----------------------------------------------------------------------------
CREATE MATERIALIZED VIEW IF NOT EXISTS integration.mv_ban_cadastre_parcelle AS
WITH ban_parcelles_base AS (
    SELECT
        p.snapshot_id AS ban_snapshot_id,
        p.parcelle_id AS ban_parcelle_id,
        p.reference_cadastrale,
        COUNT(DISTINCT NULLIF(BTRIM(c.code_insee), ''))::INTEGER AS ban_commune_count,
        COALESCE(
            ARRAY_AGG(DISTINCT BTRIM(c.code_insee) ORDER BY BTRIM(c.code_insee))
                FILTER (WHERE c.code_insee IS NOT NULL AND BTRIM(c.code_insee) <> ''),
            ARRAY[]::TEXT[]
        ) AS ban_commune_codes
    FROM integration.v_ban_cadastre_active_ban_snapshots s
    JOIN gold.parcelle p
      ON p.snapshot_id = s.ban_snapshot_id
    LEFT JOIN gold.adresse_parcelle ap
      ON ap.snapshot_id = p.snapshot_id
     AND ap.parcelle_id = p.parcelle_id
    LEFT JOIN gold.adresse a
      ON a.snapshot_id = ap.snapshot_id
     AND a.adresse_id = ap.adresse_id
    LEFT JOIN gold.commune c
      ON c.snapshot_id = a.snapshot_id
     AND c.commune_id = a.commune_id
    GROUP BY p.snapshot_id, p.parcelle_id, p.reference_cadastrale
),
parcel_departments AS (
    SELECT
        b.*,
        d.department_code AS cadastre_department_code,
        cs.cadastre_snapshot_id
    FROM ban_parcelles_base b
    LEFT JOIN LATERAL (
        SELECT COALESCE(
            integration.department_code_from_insee(
                SUBSTRING(BTRIM(b.reference_cadastrale) FROM 1 FOR 5)
            ),
            CASE
                WHEN COUNT(DISTINCT integration.department_code_from_insee(x.code_insee)) = 1
                    THEN MIN(integration.department_code_from_insee(x.code_insee))
                ELSE NULL
            END
        ) AS department_code
        FROM UNNEST(b.ban_commune_codes) AS x(code_insee)
    ) d ON TRUE
    LEFT JOIN integration.v_ban_cadastre_active_cadastre_snapshots cs
      ON cs.department_code = d.department_code
),
cadastre_matches AS (
    SELECT
        b.*,
        COALESCE(m.cadastre_id_match_count, 0)::INTEGER AS cadastre_id_match_count,
        COALESCE(m.cadastre_commune_codes, ARRAY[]::TEXT[]) AS cadastre_commune_codes,
        m.matched_cadastre_parcelle_id
    FROM parcel_departments b
    LEFT JOIN LATERAL (
        SELECT
            COUNT(*)::INTEGER AS cadastre_id_match_count,
            MIN(cp.id) AS matched_cadastre_parcelle_id,
            COALESCE(
                ARRAY_AGG(DISTINCT BTRIM(cp.commune) ORDER BY BTRIM(cp.commune))
                    FILTER (WHERE cp.commune IS NOT NULL),
                ARRAY[]::TEXT[]
            ) AS cadastre_commune_codes
        FROM gold.cad_parcelle cp
        WHERE cp.snapshot_id = b.cadastre_snapshot_id
          AND cp.id = b.reference_cadastrale
    ) m ON TRUE
)
SELECT
    b.ban_snapshot_id,
    b.cadastre_snapshot_id,
    b.cadastre_department_code,
    b.ban_parcelle_id,
    b.reference_cadastrale,
    b.ban_commune_count,
    b.ban_commune_codes,
    CASE WHEN b.ban_commune_count = 1 THEN b.ban_commune_codes[1] ELSE NULL END
        AS ban_commune_code,
    b.cadastre_id_match_count,
    b.cadastre_commune_codes,
    b.matched_cadastre_parcelle_id AS cadastre_parcelle_id,
    CASE
        WHEN b.ban_commune_count <> 1 OR b.cadastre_id_match_count = 0 THEN NULL
        WHEN b.ban_commune_codes[1] = ANY(b.cadastre_commune_codes) THEN TRUE
        ELSE FALSE
    END AS commune_consistent,
    CASE
        WHEN b.ban_commune_count > 1 THEN 'AMBIGUOUS_COMMUNE'
        WHEN b.cadastre_department_code IS NULL
             AND COALESCE(BTRIM(b.reference_cadastrale), '') = ''
             AND b.ban_commune_count = 0 THEN 'NO_REFERENCE_OR_COMMUNE'
        WHEN b.cadastre_department_code IS NULL THEN 'UNRESOLVED_DEPARTMENT_CODE'
        WHEN b.cadastre_snapshot_id IS NULL THEN 'CADASTRE_SNAPSHOT_NOT_AVAILABLE'
        WHEN b.ban_commune_count = 0 THEN 'NO_COMMUNE_ASSOCIATION'
        WHEN COALESCE(BTRIM(b.reference_cadastrale), '') = '' THEN 'NO_REFERENCE_CADASTRALE'
        WHEN b.cadastre_id_match_count = 0 THEN 'NOT_FOUND_IN_CADASTRE'
        WHEN b.cadastre_id_match_count > 1 THEN 'MULTIPLE_CADASTRE_ID_MATCHES'
        WHEN b.ban_commune_codes[1] = ANY(b.cadastre_commune_codes) THEN 'MATCHED_EXACT'
        ELSE 'MATCHED_WRONG_COMMUNE'
    END AS match_status,
    CURRENT_TIMESTAMP AS refreshed_at
FROM cadastre_matches b
WITH DATA;
CREATE UNIQUE INDEX IF NOT EXISTS ux_int_ban_cad_parcelle
    ON integration.mv_ban_cadastre_parcelle
       (ban_snapshot_id, cadastre_department_code, ban_parcelle_id) NULLS NOT DISTINCT;
CREATE INDEX IF NOT EXISTS ix_int_ban_cad_parcelle_reference
    ON integration.mv_ban_cadastre_parcelle (reference_cadastrale);
CREATE INDEX IF NOT EXISTS ix_int_ban_cad_parcelle_commune
    ON integration.mv_ban_cadastre_parcelle (ban_commune_code);
CREATE INDEX IF NOT EXISTS ix_int_ban_cad_parcelle_status
    ON integration.mv_ban_cadastre_parcelle (match_status);
CREATE INDEX IF NOT EXISTS ix_int_ban_cad_parcelle_department
    ON integration.mv_ban_cadastre_parcelle (cadastre_department_code);

-- ----------------------------------------------------------------------------
-- 7. ASSOCIATIONS ADRESSE-PARCELLE BAN enrichies par le resultat parcellaire.
-- ----------------------------------------------------------------------------
CREATE MATERIALIZED VIEW IF NOT EXISTS integration.mv_ban_cadastre_adresse_parcelle AS
SELECT
    ap.snapshot_id AS ban_snapshot_id,
    mp.cadastre_snapshot_id,
    mp.cadastre_department_code,
    ap.adresse_id AS ban_adresse_id,
    ap.parcelle_id AS ban_parcelle_id,
    a.id_ban_adresse,
    a.numero AS adresse_numero,
    a.rep AS adresse_rep,
    a.nom_voie,
    COALESCE(NULLIF(BTRIM(c.code_insee), ''),
             NULLIF(BTRIM(a.code_insee_ancienne_commune), '')) AS ban_code_insee,
    p.reference_cadastrale,
    mp.cadastre_parcelle_id,
    mp.cadastre_commune_codes,
    mp.commune_consistent,
    mp.match_status AS parcel_match_status,
    CURRENT_TIMESTAMP AS refreshed_at
FROM integration.v_ban_cadastre_active_ban_snapshots s
JOIN gold.adresse_parcelle ap
  ON ap.snapshot_id = s.ban_snapshot_id
JOIN gold.adresse a
  ON a.snapshot_id = ap.snapshot_id
 AND a.adresse_id = ap.adresse_id
JOIN gold.parcelle p
  ON p.snapshot_id = ap.snapshot_id
 AND p.parcelle_id = ap.parcelle_id
LEFT JOIN gold.commune c
  ON c.snapshot_id = a.snapshot_id
 AND c.commune_id = a.commune_id
JOIN integration.mv_ban_cadastre_parcelle mp
  ON mp.ban_snapshot_id = ap.snapshot_id
 AND mp.ban_parcelle_id = ap.parcelle_id
WITH DATA;

CREATE UNIQUE INDEX IF NOT EXISTS ux_int_ban_cad_adresse_parcelle
    ON integration.mv_ban_cadastre_adresse_parcelle
       (ban_snapshot_id, cadastre_department_code, ban_adresse_id, ban_parcelle_id)
       NULLS NOT DISTINCT;
CREATE INDEX IF NOT EXISTS ix_int_ban_cad_adresse_parcelle_address
    ON integration.mv_ban_cadastre_adresse_parcelle (ban_adresse_id);
CREATE INDEX IF NOT EXISTS ix_int_ban_cad_adresse_parcelle_reference
    ON integration.mv_ban_cadastre_adresse_parcelle (reference_cadastrale);
CREATE INDEX IF NOT EXISTS ix_int_ban_cad_adresse_parcelle_status
    ON integration.mv_ban_cadastre_adresse_parcelle (parcel_match_status);

-- ----------------------------------------------------------------------------
-- 8. ADRESSES SPATIALES : un point BAN est teste contre le snapshot Cadastre
--    actif du departement de l'adresse. ST_Covers uniquement en V2 ; aucun
--    rattachement automatique au plus proche hors polygone.
-- ----------------------------------------------------------------------------
CREATE MATERIALIZED VIEW IF NOT EXISTS integration.mv_ban_cadastre_adresse_spatiale AS
WITH ban_references AS (
    SELECT
        ap.snapshot_id AS ban_snapshot_id,
        ap.adresse_id AS ban_adresse_id,
        ARRAY_AGG(DISTINCT p.reference_cadastrale::TEXT
                  ORDER BY p.reference_cadastrale::TEXT)
            FILTER (WHERE p.reference_cadastrale IS NOT NULL) AS ban_reference_ids
    FROM gold.adresse_parcelle ap
    JOIN gold.parcelle p
      ON p.snapshot_id = ap.snapshot_id
     AND p.parcelle_id = ap.parcelle_id
    JOIN integration.v_ban_cadastre_active_ban_snapshots s
      ON s.ban_snapshot_id = ap.snapshot_id
    GROUP BY ap.snapshot_id, ap.adresse_id
),
address_base AS (
    SELECT
        s.ban_snapshot_id,
        cs.cadastre_snapshot_id,
        integration.department_code_from_insee(
            COALESCE(NULLIF(BTRIM(c.code_insee), ''),
                     NULLIF(BTRIM(a.code_insee_ancienne_commune), ''))
        ) AS cadastre_department_code,
        a.adresse_id AS ban_adresse_id,
        a.id_ban_adresse,
        a.commune_id AS ban_commune_id,
        COALESCE(NULLIF(BTRIM(c.code_insee), ''),
                 NULLIF(BTRIM(a.code_insee_ancienne_commune), '')) AS code_insee_reference,
        a.numero,
        a.rep,
        a.nom_voie,
        a.code_postal,
        a.lon,
        a.lat,
        a.x,
        a.y,
        a.type_position,
        a.source_position,
        a.source_nom_voie,
        COALESCE(r.ban_reference_ids, ARRAY[]::TEXT[]) AS ban_reference_ids,
        CASE
            WHEN a.lon BETWEEN -180 AND 180 AND a.lat BETWEEN -90 AND 90
                THEN ST_SetSRID(
                    ST_MakePoint(a.lon::DOUBLE PRECISION, a.lat::DOUBLE PRECISION),
                    4326
                )
            ELSE NULL::geometry
        END AS point_geom
    FROM integration.v_ban_cadastre_active_ban_snapshots s
    JOIN gold.adresse a
      ON a.snapshot_id = s.ban_snapshot_id
    LEFT JOIN gold.commune c
      ON c.snapshot_id = a.snapshot_id
     AND c.commune_id = a.commune_id
    LEFT JOIN ban_references r
      ON r.ban_snapshot_id = a.snapshot_id
     AND r.ban_adresse_id = a.adresse_id
    LEFT JOIN integration.v_ban_cadastre_active_cadastre_snapshots cs
      ON cs.department_code = integration.department_code_from_insee(
          COALESCE(NULLIF(BTRIM(c.code_insee), ''),
                   NULLIF(BTRIM(a.code_insee_ancienne_commune), ''))
      )
),
spatial_candidates AS (
    SELECT
        a.*,
        cp.cadastre_parcelle_id,
        cp.cadastre_commune,
        cp.cadastre_prefixe,
        cp.cadastre_section,
        cp.cadastre_numero,
        cp.cadastre_contenance,
        cp.geometry_was_repaired,
        cp.cadastre_source_silver_id,
        cp.cadastre_source_row_number,
        COALESCE(cp.candidate_count, 0)::INTEGER AS spatial_candidate_count,
        COALESCE(cp.candidate_rank, 0)::INTEGER AS candidate_ordinal,
        COALESCE(cp.cadastre_parcelle_id::TEXT = ANY(a.ban_reference_ids), FALSE)
            AS candidate_matches_ban_reference,
        COALESCE(
            BOOL_OR(
                COALESCE(cp.cadastre_parcelle_id::TEXT = ANY(a.ban_reference_ids), FALSE)
            ) OVER (PARTITION BY a.ban_snapshot_id, a.ban_adresse_id),
            FALSE
        ) AS ban_reference_in_spatial_candidates
    FROM address_base a
    LEFT JOIN LATERAL (
        SELECT
            cp.id AS cadastre_parcelle_id,
            cp.commune AS cadastre_commune,
            cp.prefixe AS cadastre_prefixe,
            cp.section AS cadastre_section,
            cp.numero AS cadastre_numero,
            cp.contenance AS cadastre_contenance,
            cp.geometry_was_repaired,
            cp.source_silver_id AS cadastre_source_silver_id,
            cp.source_row_number AS cadastre_source_row_number,
            COUNT(*) OVER ()::INTEGER AS candidate_count,
            ROW_NUMBER() OVER (ORDER BY cp.id, cp.source_row_number)::INTEGER AS candidate_rank
        FROM gold.cad_parcelle cp
        WHERE cp.snapshot_id = a.cadastre_snapshot_id
          AND cp.commune = a.code_insee_reference
          AND cp.geom && a.point_geom
          AND a.point_geom IS NOT NULL
          AND ST_Covers(cp.geom, a.point_geom)
    ) cp ON TRUE
),
qualified AS (
    SELECT s.*, CARDINALITY(s.ban_reference_ids)::INTEGER AS ban_reference_count
    FROM spatial_candidates s
)
SELECT
    q.ban_snapshot_id,
    q.cadastre_snapshot_id,
    q.cadastre_department_code,
    q.ban_adresse_id,
    q.candidate_ordinal,
    q.id_ban_adresse,
    q.ban_commune_id,
    q.code_insee_reference,
    CASE
        WHEN q.cadastre_department_code IS NULL THEN 'NO_COMMUNE_OR_DEPARTMENT'
        WHEN q.cadastre_snapshot_id IS NULL THEN 'CADASTRE_SNAPSHOT_NOT_AVAILABLE'
        ELSE 'IN_CADASTRE_COVERAGE'
    END AS coverage_status,
    q.numero,
    q.rep,
    q.nom_voie,
    q.code_postal,
    q.lon,
    q.lat,
    q.x,
    q.y,
    q.type_position,
    q.source_position,
    q.source_nom_voie,
    q.ban_reference_ids,
    q.ban_reference_count,
    q.cadastre_parcelle_id,
    q.cadastre_commune,
    q.cadastre_prefixe,
    q.cadastre_section,
    q.cadastre_numero,
    q.cadastre_contenance,
    q.geometry_was_repaired AS cadastre_geometry_was_repaired,
    q.cadastre_source_silver_id,
    q.cadastre_source_row_number,
    q.spatial_candidate_count,
    q.candidate_matches_ban_reference,
    q.ban_reference_in_spatial_candidates,
    (q.cadastre_parcelle_id IS NOT NULL) AS point_dans_parcelle,
    CASE WHEN q.cadastre_parcelle_id IS NOT NULL THEN 0::NUMERIC ELSE NULL END AS distance_metres,
    CASE WHEN q.cadastre_parcelle_id IS NOT NULL THEN 'ST_COVERS' ELSE NULL END AS spatial_method,
    CASE
        WHEN q.cadastre_department_code IS NULL THEN 'NO_COMMUNE_OR_DEPARTMENT'
        WHEN q.cadastre_snapshot_id IS NULL THEN 'CADASTRE_SNAPSHOT_NOT_AVAILABLE'
        WHEN q.point_geom IS NULL THEN 'NO_COORDINATES'
        WHEN q.spatial_candidate_count = 0 AND q.ban_reference_count = 0
            THEN 'NO_BAN_REFERENCE_AND_NO_SPATIAL_CANDIDATE'
        WHEN q.spatial_candidate_count > 0 AND q.ban_reference_count = 0
            THEN 'NO_BAN_REFERENCE_WITH_SPATIAL_CANDIDATE'
        WHEN q.spatial_candidate_count = 0 THEN 'BAN_REFERENCE_NO_SPATIAL_CANDIDATE'
        WHEN q.ban_reference_in_spatial_candidates AND q.spatial_candidate_count = 1
            THEN 'SINGLE_MATCH_SAME_REFERENCE'
        WHEN q.ban_reference_in_spatial_candidates AND q.spatial_candidate_count > 1
            THEN 'MULTIPLE_MATCHES_INCLUDING_REFERENCE'
        WHEN q.spatial_candidate_count = 1 THEN 'SINGLE_MATCH_DIFFERENT_REFERENCE'
        ELSE 'MULTIPLE_MATCHES_DIFFERENT_REFERENCE'
    END AS spatial_match_status,
    CASE
        WHEN q.cadastre_parcelle_id IS NULL THEN NULL
        WHEN q.candidate_matches_ban_reference THEN 'SAME_REFERENCE'
        ELSE 'DIFFERENT_REFERENCE'
    END AS candidate_reference_status,
    CURRENT_TIMESTAMP AS refreshed_at
FROM qualified q
WITH DATA;

CREATE UNIQUE INDEX IF NOT EXISTS ux_int_ban_cad_adresse_spatiale
    ON integration.mv_ban_cadastre_adresse_spatiale
       (ban_snapshot_id, ban_adresse_id, cadastre_department_code, candidate_ordinal)
       NULLS NOT DISTINCT;
CREATE INDEX IF NOT EXISTS ix_int_ban_cad_adresse_spatiale_code
    ON integration.mv_ban_cadastre_adresse_spatiale (code_insee_reference);
CREATE INDEX IF NOT EXISTS ix_int_ban_cad_adresse_spatiale_status
    ON integration.mv_ban_cadastre_adresse_spatiale (spatial_match_status);
CREATE INDEX IF NOT EXISTS ix_int_ban_cad_adresse_spatiale_source_type
    ON integration.mv_ban_cadastre_adresse_spatiale (source_position, type_position);
CREATE INDEX IF NOT EXISTS ix_int_ban_cad_adresse_spatiale_cad_id
    ON integration.mv_ban_cadastre_adresse_spatiale (cadastre_parcelle_id);
CREATE INDEX IF NOT EXISTS ix_int_ban_cad_adresse_spatiale_department
    ON integration.mv_ban_cadastre_adresse_spatiale (cadastre_department_code);
CREATE INDEX IF NOT EXISTS ix_int_ban_cad_adresse_spatiale_refs_gin
    ON integration.mv_ban_cadastre_adresse_spatiale USING GIN (ban_reference_ids);

-- ----------------------------------------------------------------------------
-- 9. Tables applicatives : decisions et corrections manuelles historisees.
--    Elles restent liees aux snapshots exacts pour conserver la provenance.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS integration.ban_cadastre_match_decision (
    decision_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    match_type VARCHAR(30) NOT NULL,
    ban_snapshot_id UUID NOT NULL,
    cadastre_snapshot_id UUID NOT NULL,
    ban_parcelle_id BIGINT,
    ban_adresse_id BIGINT,
    cadastre_parcelle_id VARCHAR(30),
    decision_status VARCHAR(20) NOT NULL,
    decision_reason TEXT,
    decided_by VARCHAR(255) NOT NULL,
    decided_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT ck_int_match_decision_type
        CHECK (match_type IN ('PARCELLE_REFERENCE', 'ADRESSE_SPATIALE')),
    CONSTRAINT ck_int_match_decision_status
        CHECK (decision_status IN ('VALIDATED', 'REJECTED')),
    CONSTRAINT ck_int_match_decision_source_object
        CHECK (
            (match_type = 'PARCELLE_REFERENCE'
             AND ban_parcelle_id IS NOT NULL
             AND ban_adresse_id IS NULL)
            OR
            (match_type = 'ADRESSE_SPATIALE'
             AND ban_adresse_id IS NOT NULL
             AND ban_parcelle_id IS NULL)
        ),
    CONSTRAINT ck_int_match_decision_validated_target
        CHECK (decision_status <> 'VALIDATED' OR cadastre_parcelle_id IS NOT NULL),
    CONSTRAINT ck_int_match_decision_actor
        CHECK (BTRIM(decided_by) <> ''),
    CONSTRAINT fk_int_match_decision_ban_snapshot
        FOREIGN KEY (ban_snapshot_id)
        REFERENCES meta.gold_snapshot (snapshot_id) ON DELETE RESTRICT,
    CONSTRAINT fk_int_match_decision_cad_snapshot
        FOREIGN KEY (cadastre_snapshot_id)
        REFERENCES meta.gold_snapshot (snapshot_id) ON DELETE RESTRICT,
    CONSTRAINT fk_int_match_decision_cad_parcelle
        FOREIGN KEY (cadastre_snapshot_id, cadastre_parcelle_id)
        REFERENCES gold.cad_parcelle (snapshot_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_int_match_decision_ban_parcelle
        FOREIGN KEY (ban_snapshot_id, ban_parcelle_id)
        REFERENCES gold.parcelle (snapshot_id, parcelle_id) ON DELETE RESTRICT,
    CONSTRAINT fk_int_match_decision_ban_adresse
        FOREIGN KEY (ban_snapshot_id, ban_adresse_id)
        REFERENCES gold.adresse (snapshot_id, adresse_id) ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS ix_int_match_decision_latest
    ON integration.ban_cadastre_match_decision
       (match_type, ban_snapshot_id, cadastre_snapshot_id,
        ban_parcelle_id, ban_adresse_id, cadastre_parcelle_id,
        decided_at DESC, decision_id DESC);

CREATE TABLE IF NOT EXISTS integration.ban_cadastre_match_override (
    override_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    match_type VARCHAR(30) NOT NULL,
    ban_snapshot_id UUID NOT NULL,
    cadastre_snapshot_id UUID NOT NULL,
    ban_parcelle_id BIGINT,
    ban_adresse_id BIGINT,
    cadastre_parcelle_id VARCHAR(30) NOT NULL,
    override_action VARCHAR(20) NOT NULL,
    override_reason TEXT,
    overridden_by VARCHAR(255) NOT NULL,
    overridden_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT ck_int_match_override_type
        CHECK (match_type IN ('PARCELLE_REFERENCE', 'ADRESSE_SPATIALE')),
    CONSTRAINT ck_int_match_override_action
        CHECK (override_action IN ('FORCE_MATCH', 'SUPPRESS_MATCH')),
    CONSTRAINT ck_int_match_override_source_object
        CHECK (
            (match_type = 'PARCELLE_REFERENCE'
             AND ban_parcelle_id IS NOT NULL
             AND ban_adresse_id IS NULL)
            OR
            (match_type = 'ADRESSE_SPATIALE'
             AND ban_adresse_id IS NOT NULL
             AND ban_parcelle_id IS NULL)
        ),
    CONSTRAINT ck_int_match_override_actor
        CHECK (BTRIM(overridden_by) <> ''),
    CONSTRAINT fk_int_match_override_ban_snapshot
        FOREIGN KEY (ban_snapshot_id)
        REFERENCES meta.gold_snapshot (snapshot_id) ON DELETE RESTRICT,
    CONSTRAINT fk_int_match_override_cad_snapshot
        FOREIGN KEY (cadastre_snapshot_id)
        REFERENCES meta.gold_snapshot (snapshot_id) ON DELETE RESTRICT,
    CONSTRAINT fk_int_match_override_cad_parcelle
        FOREIGN KEY (cadastre_snapshot_id, cadastre_parcelle_id)
        REFERENCES gold.cad_parcelle (snapshot_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_int_match_override_ban_parcelle
        FOREIGN KEY (ban_snapshot_id, ban_parcelle_id)
        REFERENCES gold.parcelle (snapshot_id, parcelle_id) ON DELETE RESTRICT,
    CONSTRAINT fk_int_match_override_ban_adresse
        FOREIGN KEY (ban_snapshot_id, ban_adresse_id)
        REFERENCES gold.adresse (snapshot_id, adresse_id) ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS ix_int_match_override_latest
    ON integration.ban_cadastre_match_override
       (match_type, ban_snapshot_id, cadastre_snapshot_id,
        ban_parcelle_id, ban_adresse_id, cadastre_parcelle_id,
        overridden_at DESC, override_id DESC);

COMMENT ON TABLE integration.ban_cadastre_match_decision IS
    'Historique append-only des decisions humaines sur une paire BAN-Cadastre.';
COMMENT ON TABLE integration.ban_cadastre_match_override IS
    'Historique append-only des associations forcees ou supprimees manuellement.';
COMMENT ON COLUMN integration.ban_cadastre_match_decision.cadastre_parcelle_id IS
    'Identifiant metier gold.cad_parcelle.id ; peut etre NULL pour rejeter une absence de correspondance.';
COMMENT ON COLUMN integration.ban_cadastre_match_override.cadastre_parcelle_id IS
    'Identifiant metier gold.cad_parcelle.id de la paire manuellement forcee ou supprimee.';

-- ----------------------------------------------------------------------------
-- 6. Vues de derniere decision / dernier override par paire
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW integration.v_ban_cadastre_match_decision_latest AS
SELECT DISTINCT ON (
    match_type, ban_snapshot_id, cadastre_snapshot_id,
    ban_parcelle_id, ban_adresse_id, cadastre_parcelle_id
)
    decision_id,
    match_type,
    ban_snapshot_id,
    cadastre_snapshot_id,
    ban_parcelle_id,
    ban_adresse_id,
    cadastre_parcelle_id,
    decision_status,
    decision_reason,
    decided_by,
    decided_at
FROM integration.ban_cadastre_match_decision
ORDER BY
    match_type, ban_snapshot_id, cadastre_snapshot_id,
    ban_parcelle_id, ban_adresse_id, cadastre_parcelle_id,
    decided_at DESC, decision_id DESC;

CREATE OR REPLACE VIEW integration.v_ban_cadastre_match_override_latest AS
SELECT DISTINCT ON (
    match_type, ban_snapshot_id, cadastre_snapshot_id,
    ban_parcelle_id, ban_adresse_id, cadastre_parcelle_id
)
    override_id,
    match_type,
    ban_snapshot_id,
    cadastre_snapshot_id,
    ban_parcelle_id,
    ban_adresse_id,
    cadastre_parcelle_id,
    override_action,
    override_reason,
    overridden_by,
    overridden_at
FROM integration.ban_cadastre_match_override
ORDER BY
    match_type, ban_snapshot_id, cadastre_snapshot_id,
    ban_parcelle_id, ban_adresse_id, cadastre_parcelle_id,
    overridden_at DESC, override_id DESC;

-- Restitution du rapprochement direct des parcelles, enrichie des decisions
-- et overrides. Une association forcee hors resultat automatique est exposee
-- comme une ligne supplementaire (is_manual_only=TRUE).
CREATE OR REPLACE VIEW integration.v_ban_cadastre_parcelle_effective AS
WITH automatic_pairs AS (
    SELECT
        p.ban_snapshot_id,
        p.cadastre_snapshot_id,
        p.ban_parcelle_id,
        p.reference_cadastrale,
        p.cadastre_parcelle_id,
        p.match_status AS automatic_match_status,
        d.decision_status,
        o.override_action,
        CASE
            WHEN o.override_action = 'SUPPRESS_MATCH' THEN 'SUPPRESSED_BY_OVERRIDE'
            WHEN o.override_action = 'FORCE_MATCH' THEN 'FORCED_BY_OVERRIDE'
            WHEN d.decision_status = 'VALIDATED' THEN 'VALIDATED_BY_USER'
            WHEN d.decision_status = 'REJECTED' THEN 'REJECTED_BY_USER'
            ELSE p.match_status
        END AS effective_match_status,
        FALSE AS is_manual_only
    FROM integration.mv_ban_cadastre_parcelle p
    LEFT JOIN integration.v_ban_cadastre_match_decision_latest d
      ON d.match_type = 'PARCELLE_REFERENCE'
     AND d.ban_snapshot_id = p.ban_snapshot_id
     AND d.cadastre_snapshot_id = p.cadastre_snapshot_id
     AND d.ban_parcelle_id = p.ban_parcelle_id
     AND d.cadastre_parcelle_id IS NOT DISTINCT FROM p.cadastre_parcelle_id
    LEFT JOIN integration.v_ban_cadastre_match_override_latest o
      ON o.match_type = 'PARCELLE_REFERENCE'
     AND o.ban_snapshot_id = p.ban_snapshot_id
     AND o.cadastre_snapshot_id = p.cadastre_snapshot_id
     AND o.ban_parcelle_id = p.ban_parcelle_id
     AND o.cadastre_parcelle_id = p.cadastre_parcelle_id
),
manual_only_pairs AS (
    SELECT
        o.ban_snapshot_id,
        o.cadastre_snapshot_id,
        o.ban_parcelle_id,
        p.reference_cadastrale,
        o.cadastre_parcelle_id,
        NULL::VARCHAR AS automatic_match_status,
        d.decision_status,
        o.override_action,
        'FORCED_BY_OVERRIDE'::VARCHAR AS effective_match_status,
        TRUE AS is_manual_only
    FROM integration.v_ban_cadastre_match_override_latest o
    JOIN integration.v_ban_cadastre_active_ban_snapshots active_ban
      ON active_ban.ban_snapshot_id = o.ban_snapshot_id
    JOIN integration.v_ban_cadastre_active_cadastre_snapshots active_cadastre
      ON active_cadastre.cadastre_snapshot_id = o.cadastre_snapshot_id
    JOIN gold.parcelle p
      ON p.snapshot_id = o.ban_snapshot_id
     AND p.parcelle_id = o.ban_parcelle_id
    LEFT JOIN integration.v_ban_cadastre_match_decision_latest d
      ON d.match_type = 'PARCELLE_REFERENCE'
     AND d.ban_snapshot_id = o.ban_snapshot_id
     AND d.cadastre_snapshot_id = o.cadastre_snapshot_id
     AND d.ban_parcelle_id = o.ban_parcelle_id
     AND d.cadastre_parcelle_id = o.cadastre_parcelle_id
    WHERE o.match_type = 'PARCELLE_REFERENCE'
      AND o.override_action = 'FORCE_MATCH'
      AND NOT EXISTS (
          SELECT 1
          FROM integration.mv_ban_cadastre_parcelle p_auto
          WHERE p_auto.ban_snapshot_id = o.ban_snapshot_id
            AND p_auto.cadastre_snapshot_id = o.cadastre_snapshot_id
            AND p_auto.ban_parcelle_id = o.ban_parcelle_id
            AND p_auto.cadastre_parcelle_id = o.cadastre_parcelle_id
      )
)
SELECT * FROM automatic_pairs
UNION ALL
SELECT * FROM manual_only_pairs;

-- Vue de restitution des candidats spatiaux et de leur decision effective.
-- Les associations FORCE_MATCH absentes des candidats automatiques sont
-- egalement exposees avec is_manual_only=TRUE.
CREATE OR REPLACE VIEW integration.v_ban_cadastre_adresse_spatiale_effective AS
WITH automatic_pairs AS (
    SELECT
        s.ban_snapshot_id,
        s.cadastre_snapshot_id,
        s.ban_adresse_id,
        s.cadastre_parcelle_id,
        s.spatial_match_status AS automatic_match_status,
        d.decision_status,
        o.override_action,
        CASE
            WHEN o.override_action = 'SUPPRESS_MATCH' THEN 'SUPPRESSED_BY_OVERRIDE'
            WHEN o.override_action = 'FORCE_MATCH' THEN 'FORCED_BY_OVERRIDE'
            WHEN d.decision_status = 'VALIDATED' THEN 'VALIDATED_BY_USER'
            WHEN d.decision_status = 'REJECTED' THEN 'REJECTED_BY_USER'
            ELSE s.spatial_match_status
        END AS effective_match_status,
        FALSE AS is_manual_only
    FROM integration.mv_ban_cadastre_adresse_spatiale s
    LEFT JOIN integration.v_ban_cadastre_match_decision_latest d
      ON d.match_type = 'ADRESSE_SPATIALE'
     AND d.ban_snapshot_id = s.ban_snapshot_id
     AND d.cadastre_snapshot_id = s.cadastre_snapshot_id
     AND d.ban_adresse_id = s.ban_adresse_id
     AND d.cadastre_parcelle_id IS NOT DISTINCT FROM s.cadastre_parcelle_id
    LEFT JOIN integration.v_ban_cadastre_match_override_latest o
      ON o.match_type = 'ADRESSE_SPATIALE'
     AND o.ban_snapshot_id = s.ban_snapshot_id
     AND o.cadastre_snapshot_id = s.cadastre_snapshot_id
     AND o.ban_adresse_id = s.ban_adresse_id
     AND o.cadastre_parcelle_id = s.cadastre_parcelle_id
),
manual_only_pairs AS (
    SELECT
        o.ban_snapshot_id,
        o.cadastre_snapshot_id,
        o.ban_adresse_id,
        o.cadastre_parcelle_id,
        NULL::VARCHAR AS automatic_match_status,
        d.decision_status,
        o.override_action,
        'FORCED_BY_OVERRIDE'::VARCHAR AS effective_match_status,
        TRUE AS is_manual_only
    FROM integration.v_ban_cadastre_match_override_latest o
    JOIN integration.v_ban_cadastre_active_ban_snapshots active_ban
      ON active_ban.ban_snapshot_id = o.ban_snapshot_id
    JOIN integration.v_ban_cadastre_active_cadastre_snapshots active_cadastre
      ON active_cadastre.cadastre_snapshot_id = o.cadastre_snapshot_id
    LEFT JOIN integration.v_ban_cadastre_match_decision_latest d
      ON d.match_type = 'ADRESSE_SPATIALE'
     AND d.ban_snapshot_id = o.ban_snapshot_id
     AND d.cadastre_snapshot_id = o.cadastre_snapshot_id
     AND d.ban_adresse_id = o.ban_adresse_id
     AND d.cadastre_parcelle_id = o.cadastre_parcelle_id
    WHERE o.match_type = 'ADRESSE_SPATIALE'
      AND o.override_action = 'FORCE_MATCH'
      AND NOT EXISTS (
          SELECT 1
          FROM integration.mv_ban_cadastre_adresse_spatiale s
          WHERE s.ban_snapshot_id = o.ban_snapshot_id
            AND s.cadastre_snapshot_id = o.cadastre_snapshot_id
            AND s.ban_adresse_id = o.ban_adresse_id
            AND s.cadastre_parcelle_id = o.cadastre_parcelle_id
      )
)
SELECT * FROM automatic_pairs
UNION ALL
SELECT * FROM manual_only_pairs;

-- ----------------------------------------------------------------------------
-- 7. Droits applicatifs : volontairement non accordes ici.
--    Accorder ensuite SELECT sur les vues et INSERT sur les tables a un role
--    applicatif dedie. Ne pas donner UPDATE/DELETE si l'historique doit rester
--    append-only. Le role ban_app est celui du loader, pas necessairement celui
--    des applications consommatrices.
-- ----------------------------------------------------------------------------


COMMIT;

-- Verification rapide post-installation (lecture seule).
SELECT 'mv_ban_cadastre_commune' AS object_name, COUNT(*) AS row_count,
       COUNT(DISTINCT ban_snapshot_id) AS ban_snapshot_count,
       COUNT(DISTINCT cadastre_snapshot_id) AS cadastre_snapshot_count,
       COUNT(*) FILTER (WHERE cadastre_snapshot_id IS NULL) AS rows_without_cadastre_snapshot
FROM integration.mv_ban_cadastre_commune
UNION ALL
SELECT 'mv_ban_cadastre_parcelle', COUNT(*), COUNT(DISTINCT ban_snapshot_id),
       COUNT(DISTINCT cadastre_snapshot_id), COUNT(*) FILTER (WHERE cadastre_snapshot_id IS NULL)
FROM integration.mv_ban_cadastre_parcelle
UNION ALL
SELECT 'mv_ban_cadastre_adresse_parcelle', COUNT(*), COUNT(DISTINCT ban_snapshot_id),
       COUNT(DISTINCT cadastre_snapshot_id), COUNT(*) FILTER (WHERE cadastre_snapshot_id IS NULL)
FROM integration.mv_ban_cadastre_adresse_parcelle
UNION ALL
SELECT 'mv_ban_cadastre_adresse_spatiale', COUNT(*), COUNT(DISTINCT ban_snapshot_id),
       COUNT(DISTINCT cadastre_snapshot_id), COUNT(*) FILTER (WHERE cadastre_snapshot_id IS NULL)
FROM integration.mv_ban_cadastre_adresse_spatiale;
