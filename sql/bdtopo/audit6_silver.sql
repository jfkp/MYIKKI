SELECT
    status,
    COUNT(*) AS nb_executions,
    SUM(records_read) AS total_lus,
    SUM(records_loaded) AS total_charges,
    COUNT(*) FILTER (
        WHERE error_message IS NOT NULL
    ) AS executions_avec_message_erreur
FROM meta.ingestion_execution
GROUP BY status
ORDER BY status;