-- ============================================================================
-- BAN Geolocalisation - Evolution qualification des rapprochements parcellaires
-- Version : 1.0
-- PostgreSQL 19 / PostGIS
--
-- Objectifs :
--   1. Distinguer la couverture cadastrale de la coherence administrative ;
--   2. Extraire explicitement commune/departement de la reference cadastrale ;
--   3. Comparer ces codes avec les communes/departements des adresses BAN ;
--   4. Ne plus classer AMBIGUOUS_COMMUNE une parcelle lorsque la commune
--      extraite de sa reference est bien presente parmi les communes associees ;
--   5. Propager les diagnostics dans mv_ban_cadastre_adresse_parcelle.
--
-- Les tables Gold, les snapshots, les tables de decisions/overrides et les
-- historiques de controles ne sont ni modifies ni supprimes.
-- Les deux vues materialisees reconstruites sont rechargees WITH DATA.
-- Aucune instruction DROP ... CASCADE n'est utilisee.
-- Si un objet externe depend des vues reconstruites, PostgreSQL interrompra
-- la migration et la transaction sera annulee.
-- ============================================================================

BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ;

-- Meme verrou que le script de refresh : empeche un refresh concurrent.
SELECT pg_advisory_xact_lock(908202612);

-- 0. Pre-requis et validation de la configuration courante.
DO $$
BEGIN
    IF to_regclass('integration.mv_ban_cadastre_parcelle') IS NULL
       OR to_regclass('integration.mv_ban_cadastre_adresse_parcelle') IS NULL
       OR to_regclass('integration.v_ban_cadastre_parcelle_effective') IS NULL THEN
        RAISE EXCEPTION
            'Objets V2 attendus absents : migration de qualification impossible.';
    END IF;

    IF to_regclass('integration.v_ban_cadastre_active_ban_snapshots') IS NULL
       OR to_regclass('integration.v_ban_cadastre_active_cadastre_snapshots') IS NULL
       OR to_regprocedure('integration.assert_ban_cadastre_configuration()') IS NULL
       OR to_regprocedure('integration.department_code_from_insee(text)') IS NULL THEN
        RAISE EXCEPTION
            'Fonctions/vues de resolution dynamique absentes : migration arretee.';
    END IF;
END;
$$;

SELECT integration.assert_ban_cadastre_configuration();

-- 1. Retirer les objets dependants directs, sans CASCADE.
--    Si un objet non prevu en depend, DROP echoue et toute la transaction
--    est annulee : aucune dependance externe n'est supprimee silencieusement.
DROP VIEW integration.v_ban_cadastre_parcelle_effective;
DROP MATERIALIZED VIEW integration.mv_ban_cadastre_adresse_parcelle;
DROP MATERIALIZED VIEW integration.mv_ban_cadastre_parcelle;

-- 2. Recalcul du rapprochement parcellaire avec qualification explicite.
CREATE MATERIALIZED VIEW integration.mv_ban_cadastre_parcelle AS
WITH ban_parcelles_base AS (
    SELECT
        p.snapshot_id AS ban_snapshot_id,
        p.parcelle_id AS ban_parcelle_id,
        p.reference_cadastrale,
        COUNT(DISTINCT NULLIF(BTRIM(c.code_insee), ''))::INTEGER
            AS ban_commune_count,
        COALESCE(
            ARRAY_AGG(
                DISTINCT BTRIM(c.code_insee)
                ORDER BY BTRIM(c.code_insee)
            ) FILTER (
                WHERE c.code_insee IS NOT NULL
                  AND BTRIM(c.code_insee) <> ''
            ),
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
parcel_codes AS (
    SELECT
        b.*,
        CASE
            WHEN BTRIM(COALESCE(b.reference_cadastrale, ''))
                 ~ '^(2[AB][0-9]{3}|[0-9]{5})'
            THEN LEFT(BTRIM(b.reference_cadastrale), 5)
            ELSE NULL
        END AS reference_commune_code,
        ARRAY(
            SELECT DISTINCT integration.department_code_from_insee(x.code_insee)
            FROM UNNEST(b.ban_commune_codes) AS x(code_insee)
            WHERE integration.department_code_from_insee(x.code_insee) IS NOT NULL
            ORDER BY integration.department_code_from_insee(x.code_insee)
        ) AS ban_department_codes
    FROM ban_parcelles_base b
),
parcel_flags AS (
    SELECT
        p.*,
        integration.department_code_from_insee(p.reference_commune_code)
            AS reference_department_code,
        CARDINALITY(p.ban_department_codes)::INTEGER AS ban_department_count,
        CASE
            WHEN p.reference_commune_code IS NULL OR p.ban_commune_count = 0
                THEN NULL
            ELSE p.reference_commune_code = ANY(p.ban_commune_codes)
        END AS reference_commune_associated,
        CASE
            WHEN integration.department_code_from_insee(p.reference_commune_code) IS NULL
                 OR CARDINALITY(p.ban_department_codes) = 0
                THEN NULL
            ELSE integration.department_code_from_insee(p.reference_commune_code)
                 = ANY(p.ban_department_codes)
        END AS reference_department_consistent
    FROM parcel_codes p
),
parcel_resolution AS (
    SELECT
        p.*,
        CASE
            WHEN p.reference_commune_code IS NOT NULL
                THEN p.reference_commune_code
            WHEN p.ban_commune_count = 1
                THEN p.ban_commune_codes[1]
            ELSE NULL
        END AS expected_commune_code,
        COALESCE(
            p.reference_department_code,
            CASE WHEN p.ban_department_count = 1
                 THEN p.ban_department_codes[1]
                 ELSE NULL
            END
        ) AS cadastre_department_code,
        CASE
            WHEN p.reference_department_code IS NOT NULL
                 AND p.ban_department_count = 0
                THEN 'REFERENCE_DEPARTMENT_ONLY'
            WHEN p.reference_department_code IS NOT NULL
                 AND p.reference_department_consistent IS TRUE
                THEN 'REFERENCE_AND_BAN_DEPARTMENTS_CONSISTENT'
            WHEN p.reference_department_code IS NOT NULL
                 AND p.reference_department_consistent IS FALSE
                THEN 'REFERENCE_BAN_DEPARTMENT_CONFLICT'
            WHEN p.ban_department_count = 1
                THEN 'BAN_DEPARTMENT_FALLBACK'
            WHEN p.ban_department_count > 1
                THEN 'AMBIGUOUS_BAN_DEPARTMENTS'
            ELSE 'UNRESOLVED_DEPARTMENT'
        END AS department_resolution_status
    FROM parcel_flags p
),
parcel_departments AS (
    SELECT
        p.*,
        cs.cadastre_snapshot_id,
        CASE
            WHEN p.cadastre_department_code IS NULL
                THEN 'NO_COMMUNE_OR_DEPARTMENT'
            WHEN cs.cadastre_snapshot_id IS NULL
                THEN 'CADASTRE_SNAPSHOT_NOT_AVAILABLE'
            ELSE 'IN_CADASTRE_COVERAGE'
        END AS coverage_status
    FROM parcel_resolution p
    LEFT JOIN integration.v_ban_cadastre_active_cadastre_snapshots cs
      ON cs.department_code = p.cadastre_department_code
),
cadastre_matches AS (
    SELECT
        b.*,
        COALESCE(m.cadastre_id_match_count, 0)::INTEGER
            AS cadastre_id_match_count,
        COALESCE(m.cadastre_commune_codes, ARRAY[]::TEXT[])
            AS cadastre_commune_codes,
        m.matched_cadastre_parcelle_id
    FROM parcel_departments b
    LEFT JOIN LATERAL (
        SELECT
            COUNT(*)::INTEGER AS cadastre_id_match_count,
            MIN(cp.id) AS matched_cadastre_parcelle_id,
            COALESCE(
                ARRAY_AGG(
                    DISTINCT BTRIM(cp.commune)
                    ORDER BY BTRIM(cp.commune)
                ) FILTER (WHERE cp.commune IS NOT NULL),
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
    CASE WHEN b.ban_commune_count = 1
         THEN b.ban_commune_codes[1]
         ELSE NULL
    END AS ban_commune_code,
    b.reference_commune_code,
    b.reference_department_code,
    b.expected_commune_code,
    b.ban_department_codes,
    b.ban_department_count,
    b.reference_commune_associated,
    b.reference_department_consistent,
    b.department_resolution_status,
    b.coverage_status,
    b.cadastre_id_match_count,
    b.cadastre_commune_codes,
    b.matched_cadastre_parcelle_id AS cadastre_parcelle_id,
    CASE
        WHEN b.expected_commune_code IS NULL OR b.cadastre_id_match_count = 0
            THEN NULL
        WHEN b.expected_commune_code = ANY(b.cadastre_commune_codes)
            THEN TRUE
        ELSE FALSE
    END AS commune_consistent,
    CASE
        WHEN b.ban_commune_count = 0
             AND COALESCE(BTRIM(b.reference_cadastrale), '') = ''
            THEN 'NO_REFERENCE_OR_COMMUNE'
        WHEN b.cadastre_department_code IS NULL
            THEN 'UNRESOLVED_DEPARTMENT_CODE'
        WHEN b.ban_commune_count = 0
            THEN 'NO_COMMUNE_ASSOCIATION'
        WHEN COALESCE(BTRIM(b.reference_cadastrale), '') = ''
            THEN 'NO_REFERENCE_CADASTRALE'
        WHEN b.reference_department_consistent IS FALSE
            THEN 'REFERENCE_DEPARTMENT_CONFLICT'
        WHEN b.reference_commune_associated IS FALSE
            THEN 'REFERENCE_COMMUNE_NOT_ASSOCIATED'
        WHEN b.reference_commune_code IS NULL AND b.ban_commune_count > 1
            THEN 'AMBIGUOUS_COMMUNE'
        WHEN b.cadastre_snapshot_id IS NULL
            THEN 'CADASTRE_SNAPSHOT_NOT_AVAILABLE'
        WHEN b.cadastre_id_match_count = 0
            THEN 'NOT_FOUND_IN_CADASTRE'
        WHEN b.cadastre_id_match_count > 1
            THEN 'MULTIPLE_CADASTRE_ID_MATCHES'
        WHEN b.expected_commune_code = ANY(b.cadastre_commune_codes)
            THEN 'MATCHED_EXACT'
        ELSE 'MATCHED_WRONG_COMMUNE'
    END AS match_status,
    CURRENT_TIMESTAMP AS refreshed_at
FROM cadastre_matches b
WITH DATA;

-- Indexes historiques conserves + index de diagnostic.
CREATE UNIQUE INDEX ux_int_ban_cad_parcelle
    ON integration.mv_ban_cadastre_parcelle
       (ban_snapshot_id, cadastre_department_code, ban_parcelle_id)
       NULLS NOT DISTINCT;
CREATE INDEX ix_int_ban_cad_parcelle_reference
    ON integration.mv_ban_cadastre_parcelle (reference_cadastrale);
CREATE INDEX ix_int_ban_cad_parcelle_commune
    ON integration.mv_ban_cadastre_parcelle (ban_commune_code);
CREATE INDEX ix_int_ban_cad_parcelle_status
    ON integration.mv_ban_cadastre_parcelle (match_status);
CREATE INDEX ix_int_ban_cad_parcelle_department
    ON integration.mv_ban_cadastre_parcelle (cadastre_department_code);
CREATE INDEX ix_int_ban_cad_parcelle_reference_commune
    ON integration.mv_ban_cadastre_parcelle (reference_commune_code);
CREATE INDEX ix_int_ban_cad_parcelle_department_resolution
    ON integration.mv_ban_cadastre_parcelle (department_resolution_status);

COMMENT ON COLUMN integration.mv_ban_cadastre_parcelle.reference_commune_code IS
    'Code commune extrait des cinq premiers caracteres de la reference cadastrale.';
COMMENT ON COLUMN integration.mv_ban_cadastre_parcelle.reference_department_code IS
    'Code departement derive du code commune extrait de la reference cadastrale.';
COMMENT ON COLUMN integration.mv_ban_cadastre_parcelle.expected_commune_code IS
    'Commune de controle : commune de la reference si disponible, sinon commune BAN unique.';
COMMENT ON COLUMN integration.mv_ban_cadastre_parcelle.reference_commune_associated IS
    'Indique si la commune extraite de la reference figure parmi les communes des adresses BAN associees.';
COMMENT ON COLUMN integration.mv_ban_cadastre_parcelle.reference_department_consistent IS
    'Indique si le departement de la reference appartient aux departements des communes BAN associees.';
COMMENT ON COLUMN integration.mv_ban_cadastre_parcelle.coverage_status IS
    'Disponibilite du snapshot cadastral, independamment de la coherence administrative.';

-- 3. Reconstruction de la vue materialisee des associations explicites BAN.
--    Les nouvelles dimensions de qualification sont exposees aux consommateurs.
CREATE MATERIALIZED VIEW integration.mv_ban_cadastre_adresse_parcelle AS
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
    mp.reference_commune_code,
    mp.reference_department_code,
    mp.expected_commune_code,
    mp.ban_department_codes,
    mp.ban_department_count,
    mp.reference_commune_associated,
    mp.reference_department_consistent,
    mp.department_resolution_status,
    mp.coverage_status,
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

CREATE UNIQUE INDEX ux_int_ban_cad_adresse_parcelle
    ON integration.mv_ban_cadastre_adresse_parcelle
       (ban_snapshot_id, cadastre_department_code, ban_adresse_id, ban_parcelle_id)
       NULLS NOT DISTINCT;
CREATE INDEX ix_int_ban_cad_adresse_parcelle_address
    ON integration.mv_ban_cadastre_adresse_parcelle (ban_adresse_id);
CREATE INDEX ix_int_ban_cad_adresse_parcelle_reference
    ON integration.mv_ban_cadastre_adresse_parcelle (reference_cadastrale);
CREATE INDEX ix_int_ban_cad_adresse_parcelle_status
    ON integration.mv_ban_cadastre_adresse_parcelle (parcel_match_status);
CREATE INDEX ix_int_ban_cad_adresse_parcelle_department_resolution
    ON integration.mv_ban_cadastre_adresse_parcelle (department_resolution_status);

-- 4. Reconstitution de la vue effective dependante.
--    Sa logique de priorite override > decision > automatique est inchangee.
CREATE VIEW integration.v_ban_cadastre_parcelle_effective AS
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

COMMENT ON VIEW integration.v_ban_cadastre_parcelle_effective IS
    'Rapprochement parcellaire effectif : override, decision, puis statut automatique.';

COMMIT;

-- 5. Restitution unique du resultat de migration.
WITH parcel_status AS (
    SELECT match_status, COUNT(*) AS row_count
    FROM integration.mv_ban_cadastre_parcelle
    GROUP BY match_status
),
parcel_qualification AS (
    SELECT department_resolution_status, COUNT(*) AS row_count
    FROM integration.mv_ban_cadastre_parcelle
    GROUP BY department_resolution_status
)
SELECT
    (SELECT COUNT(*) FROM integration.mv_ban_cadastre_parcelle)
        AS parcel_row_count,
    (SELECT COUNT(*) FROM integration.mv_ban_cadastre_adresse_parcelle)
        AS address_parcel_row_count,
    (SELECT COUNT(*) FROM integration.mv_ban_cadastre_parcelle
      WHERE match_status = 'REFERENCE_DEPARTMENT_CONFLICT')
        AS reference_department_conflict_count,
    (SELECT COUNT(*) FROM integration.mv_ban_cadastre_parcelle
      WHERE match_status = 'REFERENCE_COMMUNE_NOT_ASSOCIATED')
        AS reference_commune_not_associated_count,
    (SELECT COUNT(*) FROM integration.mv_ban_cadastre_parcelle
      WHERE match_status = 'AMBIGUOUS_COMMUNE')
        AS unresolved_ambiguous_commune_count,
    (SELECT COUNT(*) FROM integration.mv_ban_cadastre_parcelle
      WHERE ban_commune_count > 1
        AND reference_commune_associated IS TRUE)
        AS multi_commune_reference_confirmed_count,
    (SELECT jsonb_object_agg(match_status, row_count) FROM parcel_status)
        AS match_status_distribution,
    (SELECT jsonb_object_agg(department_resolution_status, row_count)
       FROM parcel_qualification)
        AS department_resolution_distribution;
