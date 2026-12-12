-- ============================================================================
-- Verification generique BAN / Cadastre - lecture seule
-- A executer apres le DDL initial et apres chaque rafraichissement.
-- Plusieurs snapshots BAN et Cadastre sont attendus.
-- ============================================================================

-- 1. Configuration declaree.
SELECT *
FROM integration.integration_definition
WHERE integration_code = 'BAN_CADASTRE';

-- 2. Perimetres BAN actifs et expansion des departements.
SELECT
    s.ban_snapshot_id,
    s.scope_type,
    s.scope_key,
    d.department_code
FROM integration.v_ban_cadastre_active_ban_snapshots s
LEFT JOIN integration.v_ban_cadastre_active_ban_departments d
  ON d.ban_snapshot_id = s.ban_snapshot_id
ORDER BY s.scope_key, d.department_code;

-- 3. Snapshots Cadastre actifs, un par departement.
SELECT cadastre_snapshot_id, scope_key, department_code
FROM integration.v_ban_cadastre_active_cadastre_snapshots
ORDER BY department_code;

-- 4. Controle central de validite des scopes actifs.
SELECT integration.assert_ban_cadastre_configuration() AS configuration_validated;

-- 5. Coherence des snapshots materialises vs pointeurs actifs.
--    stale_row_count doit etre egal a zero apres rafraichissement.
WITH mv_rows AS (
    SELECT 'mv_ban_cadastre_commune'::TEXT AS object_name,
           ban_snapshot_id, cadastre_snapshot_id, cadastre_department_code
    FROM integration.mv_ban_cadastre_commune
    UNION ALL
    SELECT 'mv_ban_cadastre_parcelle',
           ban_snapshot_id, cadastre_snapshot_id, cadastre_department_code
    FROM integration.mv_ban_cadastre_parcelle
    UNION ALL
    SELECT 'mv_ban_cadastre_adresse_parcelle',
           ban_snapshot_id, cadastre_snapshot_id, cadastre_department_code
    FROM integration.mv_ban_cadastre_adresse_parcelle
    UNION ALL
    SELECT 'mv_ban_cadastre_adresse_spatiale',
           ban_snapshot_id, cadastre_snapshot_id, cadastre_department_code
    FROM integration.mv_ban_cadastre_adresse_spatiale
),
checks AS (
    SELECT
        m.*,
        EXISTS (
            SELECT 1
            FROM integration.v_ban_cadastre_active_ban_snapshots b
            WHERE b.ban_snapshot_id = m.ban_snapshot_id
        ) AS ban_snapshot_is_active,
        CASE
            WHEN m.cadastre_snapshot_id IS NULL THEN NOT EXISTS (
                SELECT 1
                FROM integration.v_ban_cadastre_active_cadastre_snapshots c
                WHERE c.department_code = m.cadastre_department_code
            )
            ELSE EXISTS (
                SELECT 1
                FROM integration.v_ban_cadastre_active_cadastre_snapshots c
                WHERE c.cadastre_snapshot_id = m.cadastre_snapshot_id
                  AND c.department_code = m.cadastre_department_code
            )
        END AS cadastre_snapshot_is_current
    FROM mv_rows m
)
SELECT
    object_name,
    COUNT(*) AS row_count,
    COUNT(DISTINCT ban_snapshot_id) AS ban_snapshot_count,
    COUNT(DISTINCT cadastre_snapshot_id) AS cadastre_snapshot_count,
    ARRAY_AGG(DISTINCT ban_snapshot_id ORDER BY ban_snapshot_id)
        FILTER (WHERE ban_snapshot_id IS NOT NULL) AS ban_snapshot_ids,
    ARRAY_AGG(DISTINCT cadastre_snapshot_id ORDER BY cadastre_snapshot_id)
        FILTER (WHERE cadastre_snapshot_id IS NOT NULL) AS cadastre_snapshot_ids,
    COUNT(*) FILTER (WHERE cadastre_snapshot_id IS NULL) AS rows_without_cadastre_snapshot,
    COUNT(*) FILTER (
        WHERE NOT ban_snapshot_is_active OR NOT cadastre_snapshot_is_current
    ) AS stale_row_count
FROM checks
GROUP BY object_name
ORDER BY object_name;

-- 6. Communes : couverture et correspondances par departement.
SELECT
    cadastre_department_code,
    match_status,
    COUNT(*) AS commune_count
FROM integration.mv_ban_cadastre_commune
GROUP BY cadastre_department_code, match_status
ORDER BY cadastre_department_code, match_status;

-- 7. Parcelles : statut des references BAN par departement.
SELECT
    cadastre_department_code,
    match_status,
    COUNT(*) AS parcel_count
FROM integration.mv_ban_cadastre_parcelle
GROUP BY cadastre_department_code, match_status
ORDER BY cadastre_department_code, match_status;

-- 8. Associations explicites adresse-parcelle BAN.
SELECT
    cadastre_department_code,
    parcel_match_status,
    COUNT(*) AS association_count
FROM integration.mv_ban_cadastre_adresse_parcelle
GROUP BY cadastre_department_code, parcel_match_status
ORDER BY cadastre_department_code, parcel_match_status;

-- 9. Diagnostic spatial detaille par departement, type et source de position.
SELECT
    cadastre_department_code,
    type_position,
    source_position,
    spatial_match_status,
    COUNT(DISTINCT ban_adresse_id) AS address_count
FROM integration.mv_ban_cadastre_adresse_spatiale
GROUP BY cadastre_department_code, type_position, source_position, spatial_match_status
ORDER BY cadastre_department_code, type_position, source_position, spatial_match_status;

-- 10. Candidats multiples, adresses sans candidat et couverture indisponible.
SELECT
    cadastre_department_code,
    coverage_status,
    spatial_match_status,
    COUNT(DISTINCT ban_adresse_id) AS address_count
FROM integration.mv_ban_cadastre_adresse_spatiale
GROUP BY cadastre_department_code, coverage_status, spatial_match_status
ORDER BY cadastre_department_code, coverage_status, spatial_match_status;

-- 11. Historique des validations et corrections manuelles.
SELECT 'decisions' AS object_name, COUNT(*) AS row_count
FROM integration.ban_cadastre_match_decision
UNION ALL
SELECT 'overrides', COUNT(*)
FROM integration.ban_cadastre_match_override;
