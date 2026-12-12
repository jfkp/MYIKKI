DROP TABLE IF EXISTS tmp_audit_trace_bdtopo;

CREATE TEMP TABLE tmp_audit_trace_bdtopo (
    table_name TEXT,
    nb_lignes BIGINT,
    nb_executions BIGINT,
    nb_source_fid_distincts BIGINT,
    nb_source_row_distincts BIGINT,
    nb_fid_nulls BIGINT,
    nb_row_number_nulls BIGINT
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
            'INSERT INTO tmp_audit_trace_bdtopo
             SELECT
                 %L,
                 COUNT(*),
                 COUNT(DISTINCT execution_id),
                 COUNT(DISTINCT source_fid),
                 COUNT(DISTINCT source_row_number),
                 COUNT(*) FILTER (WHERE source_fid IS NULL),
                 COUNT(*) FILTER (WHERE source_row_number IS NULL)
             FROM silver.%I',
            t.table_name,
            t.table_name
        );
    END LOOP;
END $$;

SELECT *
FROM tmp_audit_trace_bdtopo
ORDER BY table_name;