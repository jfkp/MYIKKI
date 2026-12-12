# contrôle des volumes et de la traçabilité des huit chargements Silver.

WITH expected AS (
    SELECT *
    FROM (VALUES
        ('cad_parcelles', '45d48e96-b620-4b04-9681-a40716b10ae6'::uuid, 1332715),
        ('cad_communes', '984b99b0-f48b-45ca-962e-59a25b1067ee'::uuid, 341),
        ('cad_sections', 'c6c8db44-d6e3-4fa4-aa59-f76e236182a7'::uuid, 5141),
        ('cad_prefixes_sections', '3631c1dc-8afa-4951-be3e-ed7303199b46'::uuid, 343),
        ('cad_feuilles', '5e456886-3881-4286-a89c-f76365307ba4'::uuid, 6375),
        ('cad_batiments', '11ef3289-4cfb-42ad-8d9d-a6ea2bf0c84b'::uuid, 934361),
        ('cad_lieux_dits', 'b5d1502a-9220-4f6d-8447-fa27b2ac598c'::uuid, 26168),
        ('cad_subdivisions_fiscales', '6805b9d2-82ee-4e6a-90c7-ce6b0acaf0f8'::uuid, 46529)
    ) AS t(table_name, execution_id, expected_rows)
),
actual AS (
    SELECT 'cad_parcelles' AS table_name,
           COUNT(*) AS total_rows,
           COUNT(*) FILTER (WHERE execution_id = '45d48e96-b620-4b04-9681-a40716b10ae6') AS execution_rows,
           COUNT(DISTINCT source_row_number) FILTER (WHERE execution_id = '45d48e96-b620-4b04-9681-a40716b10ae6') AS distinct_source_rows,
           COUNT(DISTINCT execution_id) AS execution_count
    FROM silver.cad_parcelles

    UNION ALL
    SELECT 'cad_communes', COUNT(*),
           COUNT(*) FILTER (WHERE execution_id = '984b99b0-f48b-45ca-962e-59a25b1067ee'),
           COUNT(DISTINCT source_row_number) FILTER (WHERE execution_id = '984b99b0-f48b-45ca-962e-59a25b1067ee'),
           COUNT(DISTINCT execution_id)
    FROM silver.cad_communes

    UNION ALL
    SELECT 'cad_sections', COUNT(*),
           COUNT(*) FILTER (WHERE execution_id = 'c6c8db44-d6e3-4fa4-aa59-f76e236182a7'),
           COUNT(DISTINCT source_row_number) FILTER (WHERE execution_id = 'c6c8db44-d6e3-4fa4-aa59-f76e236182a7'),
           COUNT(DISTINCT execution_id)
    FROM silver.cad_sections

    UNION ALL
    SELECT 'cad_prefixes_sections', COUNT(*),
           COUNT(*) FILTER (WHERE execution_id = '3631c1dc-8afa-4951-be3e-ed7303199b46'),
           COUNT(DISTINCT source_row_number) FILTER (WHERE execution_id = '3631c1dc-8afa-4951-be3e-ed7303199b46'),
           COUNT(DISTINCT execution_id)
    FROM silver.cad_prefixes_sections

    UNION ALL
    SELECT 'cad_feuilles', COUNT(*),
           COUNT(*) FILTER (WHERE execution_id = '5e456886-3881-4286-a89c-f76365307ba4'),
           COUNT(DISTINCT source_row_number) FILTER (WHERE execution_id = '5e456886-3881-4286-a89c-f76365307ba4'),
           COUNT(DISTINCT execution_id)
    FROM silver.cad_feuilles

    UNION ALL
    SELECT 'cad_batiments', COUNT(*),
           COUNT(*) FILTER (WHERE execution_id = '11ef3289-4cfb-42ad-8d9d-a6ea2bf0c84b'),
           COUNT(DISTINCT source_row_number) FILTER (WHERE execution_id = '11ef3289-4cfb-42ad-8d9d-a6ea2bf0c84b'),
           COUNT(DISTINCT execution_id)
    FROM silver.cad_batiments

    UNION ALL
    SELECT 'cad_lieux_dits', COUNT(*),
           COUNT(*) FILTER (WHERE execution_id = 'b5d1502a-9220-4f6d-8447-fa27b2ac598c'),
           COUNT(DISTINCT source_row_number) FILTER (WHERE execution_id = 'b5d1502a-9220-4f6d-8447-fa27b2ac598c'),
           COUNT(DISTINCT execution_id)
    FROM silver.cad_lieux_dits

    UNION ALL
    SELECT 'cad_subdivisions_fiscales', COUNT(*),
           COUNT(*) FILTER (WHERE execution_id = '6805b9d2-82ee-4e6a-90c7-ce6b0acaf0f8'),
           COUNT(DISTINCT source_row_number) FILTER (WHERE execution_id = '6805b9d2-82ee-4e6a-90c7-ce6b0acaf0f8'),
           COUNT(DISTINCT execution_id)
    FROM silver.cad_subdivisions_fiscales
)
SELECT
    e.table_name,
    e.expected_rows,
    a.total_rows,
    a.execution_rows,
    a.distinct_source_rows,
    a.execution_count,
    (a.execution_rows = e.expected_rows
     AND a.distinct_source_rows = e.expected_rows) AS reference_load_ok
FROM expected e
JOIN actual a USING (table_name)
ORDER BY e.table_name;


# Contraintes et index

SELECT
    t.tablename,
    i.indexname,
    i.indexdef
FROM pg_indexes i
JOIN pg_tables t
    ON t.schemaname = i.schemaname
   AND t.tablename = i.tablename
WHERE t.schemaname = 'silver'
  AND t.tablename IN (
      'cad_parcelles',
      'cad_communes',
      'cad_sections',
      'cad_prefixes_sections',
      'cad_feuilles',
      'cad_batiments',
      'cad_lieux_dits',
      'cad_subdivisions_fiscales'
  )
ORDER BY t.tablename, i.indexname;

# les rattachements des sections aux communes.

SELECT
    COUNT(*) AS total_sections,
    COUNT(c.id) AS sections_with_commune,
    COUNT(*) FILTER (WHERE c.id IS NULL) AS orphan_sections,
    COUNT(DISTINCT s.commune) AS distinct_communes
FROM silver.cad_sections s
LEFT JOIN silver.cad_communes c
    ON c.id = s.commune;

# Préfixes de sections → Communes

SELECT
    COUNT(*) AS total_prefixes,
    COUNT(c.id) AS prefixes_with_commune,
    COUNT(*) FILTER (WHERE c.id IS NULL) AS orphan_prefixes,
    COUNT(DISTINCT p.commune) AS distinct_communes
FROM silver.cad_prefixes_sections p
LEFT JOIN silver.cad_communes c
    ON c.id = p.commune;

# Feuilles → Communes

SELECT
    COUNT(*) AS total_feuilles,
    COUNT(c.id) AS feuilles_with_commune,
    COUNT(*) FILTER (WHERE c.id IS NULL) AS orphan_feuilles,
    COUNT(DISTINCT f.commune) AS distinct_communes
FROM silver.cad_feuilles f
LEFT JOIN silver.cad_communes c
    ON c.id = f.commune;
# Bâtiments → Communes

SELECT
    COUNT(*) AS total_batiments,
    COUNT(c.id) AS batiments_with_commune,
    COUNT(*) FILTER (WHERE c.id IS NULL) AS orphan_batiments,
    COUNT(DISTINCT b.commune) AS distinct_communes
FROM silver.cad_batiments b
LEFT JOIN silver.cad_communes c
    ON c.id = b.commune;
# Lieux-dits → Communes
SELECT
    COUNT(*) AS total_lieux_dits,
    COUNT(c.id) AS lieux_dits_with_commune,
    COUNT(*) FILTER (WHERE c.id IS NULL) AS orphan_lieux_dits,
    COUNT(DISTINCT l.commune) AS distinct_communes
FROM silver.cad_lieux_dits l
LEFT JOIN silver.cad_communes c
    ON c.id = l.commune;
# Parcelles → Sections
SELECT
    COUNT(*) AS total_parcelles,

    COUNT(*) FILTER (
        WHERE EXISTS (
            SELECT 1
            FROM silver.cad_sections s
            WHERE s.commune = p.commune
              AND s.prefixe = p.prefixe
              AND s.code = p.section
        )
    ) AS parcelles_with_section,

    COUNT(*) FILTER (
        WHERE NOT EXISTS (
            SELECT 1
            FROM silver.cad_sections s
            WHERE s.commune = p.commune
              AND s.prefixe = p.prefixe
              AND s.code = p.section
        )
    ) AS orphan_parcelles,

    COUNT(DISTINCT (
        p.commune,
        p.prefixe,
        p.section
    )) AS distinct_section_keys

FROM silver.cad_parcelles p;

# Parcelles → Feuilles

SELECT
    COUNT(*) AS total_parcelles,
    COUNT(*) FILTER (
        WHERE EXISTS (
            SELECT 1
            FROM silver.cad_feuilles f
            WHERE f.commune = p.commune
              AND f.prefixe = p.prefixe
              AND f.section = p.section
        )
    ) AS parcelles_with_feuille,
    COUNT(*) FILTER (
        WHERE NOT EXISTS (
            SELECT 1
            FROM silver.cad_feuilles f
            WHERE f.commune = p.commune
              AND f.prefixe = p.prefixe
              AND f.section = p.section
        )
    ) AS orphan_parcelles,
    COUNT(DISTINCT (
        p.commune,
        p.prefixe,
        p.section
    )) AS distinct_section_keys
FROM silver.cad_parcelles p;

# Unicité de la correspondance des feuilles

SELECT
    COUNT(*) AS total_keys,
    COUNT(*) FILTER (WHERE feuille_count = 1) AS keys_with_one_feuille,
    COUNT(*) FILTER (WHERE feuille_count > 1) AS keys_with_multiple_feuilles,
    MAX(feuille_count) AS max_feuilles_per_key
FROM (
    SELECT
        commune,
        prefixe,
        section,
        COUNT(*) AS feuille_count
    FROM silver.cad_feuilles
    GROUP BY commune, prefixe, section
) f;
