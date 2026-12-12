SELECT
    e.execution_id,
    e.status,
    e.records_read,
    e.records_loaded,
    COUNT(s.silver_id) AS actual_rows,
    MIN(s.source_row_number) AS first_source_row,
    MAX(s.source_row_number) AS last_source_row,
    e.started_at,
    e.completed_at
FROM meta.ingestion_execution e
LEFT JOIN silver.ban_adresse s
    ON s.execution_id = e.execution_id
WHERE e.execution_id = (
    SELECT execution_id
    FROM meta.ingestion_execution
    ORDER BY started_at DESC
    LIMIT 1
)
GROUP BY
    e.execution_id,
    e.status,
    e.records_read,
    e.records_loaded,
    e.started_at,
    e.completed_at;


SELECT
    snapshot_id,
    execution_id,
    status,
    records_commune,
    records_toponyme,
    records_adresse,
    records_parcelle,
    records_adresse_parcelle,
    started_at,
    completed_at,
    published_at,
    error_message
FROM meta.gold_snapshot
ORDER BY started_at DESC;


SELECT
    c.active_snapshot_id,
    s.status,
    s.published_at
FROM meta.gold_snapshot_control c
LEFT JOIN meta.gold_snapshot s
    ON s.snapshot_id = c.active_snapshot_id;

SELECT 'commune' AS objet, COUNT(*) AS total FROM gold.v_commune
UNION ALL SELECT 'toponyme', COUNT(*) FROM gold.v_toponyme
UNION ALL SELECT 'adresse', COUNT(*) FROM gold.v_adresse
UNION ALL SELECT 'parcelle', COUNT(*) FROM gold.v_parcelle
UNION ALL SELECT 'adresse_parcelle', COUNT(*) FROM gold.v_adresse_parcelle;

SELECT COUNT(*) AS adresses_sans_commune
FROM gold.v_adresse
WHERE commune_id IS NULL;

SELECT COUNT(*) AS adresses_sans_toponyme
FROM gold.v_adresse
WHERE toponyme_id IS NULL;

SELECT
    CASE
        WHEN NULLIF(BTRIM(s.id_ban_toponyme), '') IS NULL
            THEN 'ID_BAN_TOPONYME_ABSENT_SOURCE'

        WHEN a.toponyme_id IS NULL
            THEN 'ID_PRESENT_NON_RATTACHE_GOLD'

        ELSE 'TOPONYME_RATTACHE'
    END AS situation,
    COUNT(*) AS nombre
FROM gold.adresse a
JOIN meta.gold_snapshot_control c
    ON c.active_snapshot_id = a.snapshot_id
JOIN silver.ban_adresse s
    ON s.execution_id = a.source_execution_id
   AND s.source_row_number = a.source_row_number
GROUP BY 1
ORDER BY 1;

SELECT
    s.id_ban_toponyme,
    s.code_insee,
    s.nom_commune,
    s.nom_voie,
    COUNT(*) AS nombre_adresses
FROM gold.adresse a
JOIN meta.gold_snapshot_control c
    ON c.active_snapshot_id = a.snapshot_id
JOIN silver.ban_adresse s
    ON s.execution_id = a.source_execution_id
   AND s.source_row_number = a.source_row_number
WHERE a.toponyme_id IS NULL
  AND NULLIF(BTRIM(s.id_ban_toponyme), '') IS NOT NULL
GROUP BY
    s.id_ban_toponyme,
    s.code_insee,
    s.nom_commune,
    s.nom_voie
ORDER BY nombre_adresses DESC
LIMIT 30;

SELECT
    COUNT(DISTINCT code_insee) AS nb_codes_insee,
    COUNT(DISTINCT id_ban_commune) AS nb_ids_ban_commune,
    COUNT(*) FILTER (
        WHERE NULLIF(BTRIM(code_insee), '') IS NULL
    ) AS lignes_sans_code_insee
FROM silver.ban_adresse
WHERE execution_id = '343d7b05-b8ae-4d77-9475-2b731bea8049';

SELECT
    code_insee,
    COUNT(DISTINCT id_ban_commune) AS nb_ids_ban,
    COUNT(DISTINCT nom_commune) AS nb_noms,
    COUNT(*) AS nb_lignes
FROM silver.ban_adresse
WHERE execution_id = '343d7b05-b8ae-4d77-9475-2b731bea8049'
  AND NULLIF(BTRIM(code_insee), '') IS NOT NULL
GROUP BY code_insee
HAVING COUNT(DISTINCT id_ban_commune) > 1
    OR COUNT(DISTINCT nom_commune) > 1
ORDER BY code_insee;


SELECT
    code_insee,
    nom_commune,
    COUNT(*) AS nb_adresses
FROM silver.ban_adresse
WHERE execution_id = '343d7b05-b8ae-4d77-9475-2b731bea8049'
  AND NULLIF(BTRIM(id_ban_commune), '') IS NULL
GROUP BY code_insee, nom_commune
ORDER BY code_insee;