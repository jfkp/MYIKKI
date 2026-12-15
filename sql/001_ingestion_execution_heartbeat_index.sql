-- Ingestion V2 : accélération de la détection des exécutions RUNNING.
-- heartbeat_at est déjà présent dans la base actuelle : aucune colonne à ajouter.

CREATE INDEX IF NOT EXISTS idx_ingestion_execution_running_heartbeat
    ON meta.ingestion_execution (heartbeat_at)
    WHERE status = 'RUNNING';
