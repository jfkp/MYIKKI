SELECT
    execution_id,
    acquisition_dataset_id,
    source_filename,
    started_at,
    completed_at,
    status,
    records_read,
    records_loaded,
    error_message
FROM meta.ingestion_execution
WHERE status = 'FAILED'
ORDER BY started_at;