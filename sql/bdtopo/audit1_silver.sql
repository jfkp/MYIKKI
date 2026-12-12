DROP TABLE IF EXISTS tmp_audit_bdtopo_silver;

CREATE TEMP TABLE tmp_audit_bdtopo_silver (
    table_name TEXT PRIMARY KEY,
    nb_lignes BIGINT,
    geometries_nulles BIGINT,
    geometries_invalides BIGINT,
    geometries_2d BIGINT,
    geometries_3d BIGINT,
    geometries_4d BIGINT,
    srid_2154 BIGINT
);

DO $$
DECLARE
    t RECORD;
BEGIN
    FOR t IN
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'silver'
          AND table_type = 'BASE TABLE'
          AND table_name LIKE 'bdt\_%' ESCAPE '\'
        ORDER BY table_name
    LOOP
        EXECUTE format(
            'INSERT INTO tmp_audit_bdtopo_silver
             SELECT
                 %L,
                 COUNT(*),
                 COUNT(*) FILTER (WHERE geom IS NULL),
                 COUNT(*) FILTER (
                     WHERE geom IS NOT NULL AND NOT ST_IsValid(geom)
                 ),
                 COUNT(*) FILTER (
                     WHERE geom IS NOT NULL AND ST_NDims(geom) = 2
                 ),
                 COUNT(*) FILTER (
                     WHERE geom IS NOT NULL AND ST_NDims(geom) = 3
                 ),
                 COUNT(*) FILTER (
                     WHERE geom IS NOT NULL AND ST_NDims(geom) = 4
                 ),
                 COUNT(*) FILTER (
                     WHERE geom IS NOT NULL AND ST_SRID(geom) = 2154
                 )
             FROM silver.%I',
            t.table_name,
            t.table_name
        );
    END LOOP;
END $$;

SELECT *
FROM tmp_audit_bdtopo_silver
ORDER BY table_name;