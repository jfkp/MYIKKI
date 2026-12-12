-- ============================================================================
-- Rafraichissement generique BAN / Cadastre - PostgreSQL 19
--
-- Le script :
--   * valide les scopes BAN actifs et l'unicite des snapshots Cadastre/dept ;
--   * prend un verrou transactionnel pour serialiser les rafraichissements ;
--   * recalcule les quatre vues dans l'ordre de dependance ;
--   * controle les volumes, les snapshots et les statuts apres rafraichissement.
--
-- L'ajout d'un departement ne requiert aucune modification de ce script.
-- Le snapshot doit simplement etre publie dans meta.gold_snapshot_control.
-- ============================================================================

BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ;

SELECT pg_advisory_xact_lock(908202612);

SELECT integration.assert_ban_cadastre_configuration();

DO $$
DECLARE
    v_name TEXT;
    v_objects TEXT[] := ARRAY[
        'mv_ban_cadastre_commune',
        'mv_ban_cadastre_parcelle',
        'mv_ban_cadastre_adresse_parcelle',
        'mv_ban_cadastre_adresse_spatiale'
    ];
BEGIN
    FOREACH v_name IN ARRAY v_objects LOOP
        IF to_regclass(format('integration.%I', v_name)) IS NULL THEN
            RAISE EXCEPTION 'Vue materialisee integration.% absente.', v_name;
        END IF;
    END LOOP;
END;
$$;

-- Ordre de dependance : les associations adresse-parcelle utilisent la vue
-- parcellaire ; la vue spatiale est independante des trois autres.
REFRESH MATERIALIZED VIEW CONCURRENTLY
    integration.mv_ban_cadastre_commune;

REFRESH MATERIALIZED VIEW CONCURRENTLY
    integration.mv_ban_cadastre_parcelle;

REFRESH MATERIALIZED VIEW CONCURRENTLY
    integration.mv_ban_cadastre_adresse_parcelle;

REFRESH MATERIALIZED VIEW CONCURRENTLY
    integration.mv_ban_cadastre_adresse_spatiale;

COMMIT;

-- 1. Synthese par vue : plusieurs snapshots BAN/Cadastre sont attendus.
SELECT
    'mv_ban_cadastre_commune' AS object_name,
    COUNT(*) AS row_count,
    COUNT(DISTINCT ban_snapshot_id) AS ban_snapshot_count,
    COUNT(DISTINCT cadastre_snapshot_id) AS cadastre_snapshot_count,
    (ARRAY_AGG(DISTINCT ban_snapshot_id ORDER BY ban_snapshot_id)
        FILTER (WHERE ban_snapshot_id IS NOT NULL)) AS ban_snapshot_ids,
    (ARRAY_AGG(DISTINCT cadastre_snapshot_id ORDER BY cadastre_snapshot_id)
        FILTER (WHERE cadastre_snapshot_id IS NOT NULL)) AS cadastre_snapshot_ids,
    COUNT(*) FILTER (WHERE cadastre_snapshot_id IS NULL) AS rows_without_cadastre_snapshot
FROM integration.mv_ban_cadastre_commune
UNION ALL
SELECT
    'mv_ban_cadastre_parcelle', COUNT(*),
    COUNT(DISTINCT ban_snapshot_id), COUNT(DISTINCT cadastre_snapshot_id),
    (ARRAY_AGG(DISTINCT ban_snapshot_id ORDER BY ban_snapshot_id)
        FILTER (WHERE ban_snapshot_id IS NOT NULL)),
    (ARRAY_AGG(DISTINCT cadastre_snapshot_id ORDER BY cadastre_snapshot_id)
        FILTER (WHERE cadastre_snapshot_id IS NOT NULL)),
    COUNT(*) FILTER (WHERE cadastre_snapshot_id IS NULL)
FROM integration.mv_ban_cadastre_parcelle
UNION ALL
SELECT
    'mv_ban_cadastre_adresse_parcelle', COUNT(*),
    COUNT(DISTINCT ban_snapshot_id), COUNT(DISTINCT cadastre_snapshot_id),
    (ARRAY_AGG(DISTINCT ban_snapshot_id ORDER BY ban_snapshot_id)
        FILTER (WHERE ban_snapshot_id IS NOT NULL)),
    (ARRAY_AGG(DISTINCT cadastre_snapshot_id ORDER BY cadastre_snapshot_id)
        FILTER (WHERE cadastre_snapshot_id IS NOT NULL)),
    COUNT(*) FILTER (WHERE cadastre_snapshot_id IS NULL)
FROM integration.mv_ban_cadastre_adresse_parcelle
UNION ALL
SELECT
    'mv_ban_cadastre_adresse_spatiale', COUNT(*),
    COUNT(DISTINCT ban_snapshot_id), COUNT(DISTINCT cadastre_snapshot_id),
    (ARRAY_AGG(DISTINCT ban_snapshot_id ORDER BY ban_snapshot_id)
        FILTER (WHERE ban_snapshot_id IS NOT NULL)),
    (ARRAY_AGG(DISTINCT cadastre_snapshot_id ORDER BY cadastre_snapshot_id)
        FILTER (WHERE cadastre_snapshot_id IS NOT NULL)),
    COUNT(*) FILTER (WHERE cadastre_snapshot_id IS NULL)
FROM integration.mv_ban_cadastre_adresse_spatiale;

-- 2. Couverture des departements actifs : scope attendu vs snapshot cadastral.
SELECT
    d.department_code,
    COUNT(DISTINCT d.ban_snapshot_id) AS ban_snapshot_count,
    MAX(c.cadastre_snapshot_id::TEXT)::UUID AS cadastre_snapshot_id,
    CASE WHEN MAX(c.cadastre_snapshot_id::TEXT) IS NULL
         THEN 'CADASTRE_SNAPSHOT_NOT_AVAILABLE'
         ELSE 'CADASTRE_SNAPSHOT_ACTIVE'
    END AS cadastre_scope_status
FROM integration.v_ban_cadastre_active_ban_departments d
LEFT JOIN integration.v_ban_cadastre_active_cadastre_snapshots c
  ON c.department_code = d.department_code
GROUP BY d.department_code
ORDER BY d.department_code;

-- 3. Principaux statuts de rapprochement.
SELECT cadastre_department_code, match_status, COUNT(*) AS row_count
FROM integration.mv_ban_cadastre_commune
GROUP BY cadastre_department_code, match_status
ORDER BY cadastre_department_code, match_status;

SELECT cadastre_department_code, match_status, COUNT(*) AS row_count
FROM integration.mv_ban_cadastre_parcelle
GROUP BY cadastre_department_code, match_status
ORDER BY cadastre_department_code, match_status;

SELECT cadastre_department_code, spatial_match_status,
       COUNT(DISTINCT ban_adresse_id) AS address_count
FROM integration.mv_ban_cadastre_adresse_spatiale
GROUP BY cadastre_department_code, spatial_match_status
ORDER BY cadastre_department_code, spatial_match_status;
