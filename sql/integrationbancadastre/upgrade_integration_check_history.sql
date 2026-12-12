-- ============================================================================
-- Evolution generique : historique des executions de controles d'integration
-- Compatible avec l'installation BAN/Cadastre V2 deja realisee.
-- Ne modifie aucune table Gold, aucune metadonnee Gold ni aucune vue metier.
-- A executer une seule fois (le script est rejouable / idempotent).
-- ============================================================================

BEGIN;

CREATE TABLE IF NOT EXISTS integration.integration_check_run (
    run_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    integration_code VARCHAR(80) NOT NULL,
    execution_type VARCHAR(30) NOT NULL DEFAULT 'VERIFICATION',
    definition_version INTEGER,
    execution_status VARCHAR(20) NOT NULL DEFAULT 'RUNNING',
    started_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    completed_at TIMESTAMPTZ,
    executed_by TEXT NOT NULL DEFAULT SESSION_USER,
    backend_pid INTEGER NOT NULL DEFAULT pg_backend_pid(),
    source_context JSONB NOT NULL DEFAULT '{}'::JSONB,
    summary JSONB NOT NULL DEFAULT '{}'::JSONB,
    error_message TEXT,
    CONSTRAINT ck_int_check_run_type
        CHECK (execution_type IN ('VERIFICATION')),
    CONSTRAINT ck_int_check_run_status
        CHECK (execution_status IN ('RUNNING', 'SUCCESS', 'WARNING', 'ERROR')),
    CONSTRAINT ck_int_check_run_version
        CHECK (definition_version IS NULL OR definition_version > 0)
);

CREATE TABLE IF NOT EXISTS integration.integration_check_step (
    step_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id UUID NOT NULL,
    step_order SMALLINT NOT NULL,
    step_code VARCHAR(80) NOT NULL,
    step_name VARCHAR(200) NOT NULL,
    step_status VARCHAR(20) NOT NULL,
    started_at TIMESTAMPTZ NOT NULL,
    completed_at TIMESTAMPTZ NOT NULL,
    duration_ms BIGINT NOT NULL,
    rows_checked BIGINT,
    issue_count BIGINT,
    result_metrics JSONB NOT NULL DEFAULT '{}'::JSONB,
    error_sqlstate VARCHAR(5),
    error_message TEXT,
    CONSTRAINT fk_int_check_step_run
        FOREIGN KEY (run_id)
        REFERENCES integration.integration_check_run (run_id)
        ON DELETE CASCADE,
    CONSTRAINT uq_int_check_step_run_code
        UNIQUE (run_id, step_code),
    CONSTRAINT ck_int_check_step_status
        CHECK (step_status IN ('SUCCESS', 'WARNING', 'ERROR', 'INFO', 'SKIPPED')),
    CONSTRAINT ck_int_check_step_order
        CHECK (step_order > 0),
    CONSTRAINT ck_int_check_step_duration
        CHECK (duration_ms >= 0),
    CONSTRAINT ck_int_check_step_rows
        CHECK (rows_checked IS NULL OR rows_checked >= 0),
    CONSTRAINT ck_int_check_step_issues
        CHECK (issue_count IS NULL OR issue_count >= 0)
);

CREATE INDEX IF NOT EXISTS ix_int_check_run_integration_started
    ON integration.integration_check_run (integration_code, started_at DESC);

CREATE INDEX IF NOT EXISTS ix_int_check_run_status_started
    ON integration.integration_check_run (execution_status, started_at DESC);

CREATE INDEX IF NOT EXISTS ix_int_check_step_run_order
    ON integration.integration_check_step (run_id, step_order);

CREATE INDEX IF NOT EXISTS ix_int_check_step_code_status
    ON integration.integration_check_step (step_code, step_status);

COMMENT ON TABLE integration.integration_check_run IS
    'Historique generique des executions de controle des integrations.';
COMMENT ON TABLE integration.integration_check_step IS
    'Detail historise des controles executes pour chaque run d integration.';
COMMENT ON COLUMN integration.integration_check_run.source_context IS
    'Contexte des snapshots sources/ cibles utilises pendant le controle.';
COMMENT ON COLUMN integration.integration_check_step.result_metrics IS
    'Mesures et ventilations du controle au format JSONB.';

CREATE OR REPLACE VIEW integration.v_integration_check_run_summary AS
SELECT
    r.run_id,
    r.integration_code,
    r.execution_type,
    r.definition_version,
    r.execution_status,
    r.started_at,
    r.completed_at,
    CASE
        WHEN r.completed_at IS NULL THEN NULL
        ELSE GREATEST(
            0,
            FLOOR(EXTRACT(EPOCH FROM (r.completed_at - r.started_at)) * 1000)::BIGINT
        )
    END AS duration_ms,
    r.executed_by,
    r.backend_pid,
    COUNT(s.step_id)::INTEGER AS control_count,
    COUNT(*) FILTER (WHERE s.step_status = 'SUCCESS')::INTEGER AS success_count,
    COUNT(*) FILTER (WHERE s.step_status = 'WARNING')::INTEGER AS warning_count,
    COUNT(*) FILTER (WHERE s.step_status = 'ERROR')::INTEGER AS error_count,
    COUNT(*) FILTER (WHERE s.step_status = 'INFO')::INTEGER AS info_count,
    COUNT(*) FILTER (WHERE s.step_status = 'SKIPPED')::INTEGER AS skipped_count,
    r.source_context,
    r.summary,
    r.error_message
FROM integration.integration_check_run r
LEFT JOIN integration.integration_check_step s
  ON s.run_id = r.run_id
GROUP BY r.run_id;

CREATE OR REPLACE VIEW integration.v_integration_check_step_detail AS
SELECT
    s.run_id,
    r.integration_code,
    r.execution_status AS run_status,
    s.step_order,
    s.step_code,
    s.step_name,
    s.step_status,
    s.started_at,
    s.completed_at,
    s.duration_ms,
    s.rows_checked,
    s.issue_count,
    s.result_metrics,
    s.error_sqlstate,
    s.error_message
FROM integration.integration_check_step s
JOIN integration.integration_check_run r
  ON r.run_id = s.run_id;

-- Enregistrement commun d'une etape : un seul modele de stockage pour toutes
-- les futures integrations.
CREATE OR REPLACE FUNCTION integration.log_check_step(
    p_run_id UUID,
    p_step_order SMALLINT,
    p_step_code TEXT,
    p_step_name TEXT,
    p_step_status TEXT,
    p_started_at TIMESTAMPTZ,
    p_rows_checked BIGINT,
    p_issue_count BIGINT,
    p_result_metrics JSONB,
    p_error_sqlstate TEXT DEFAULT NULL,
    p_error_message TEXT DEFAULT NULL
)
RETURNS VOID
LANGUAGE SQL
AS $$
    INSERT INTO integration.integration_check_step (
        run_id,
        step_order,
        step_code,
        step_name,
        step_status,
        started_at,
        completed_at,
        duration_ms,
        rows_checked,
        issue_count,
        result_metrics,
        error_sqlstate,
        error_message
    )
    VALUES (
        p_run_id,
        p_step_order,
        p_step_code,
        p_step_name,
        p_step_status,
        p_started_at,
        clock_timestamp(),
        GREATEST(0, FLOOR(EXTRACT(EPOCH FROM (clock_timestamp() - p_started_at)) * 1000)::BIGINT),
        p_rows_checked,
        p_issue_count,
        COALESCE(p_result_metrics, '{}'::JSONB),
        p_error_sqlstate,
        p_error_message
    );
$$;

-- ============================================================================
-- Correctif de compatibilite : signature INTEGER de log_check_step
-- Cause : run_ban_cadastre_verification() transmet les numeros 1..11 comme
-- INTEGER, alors que la premiere version du logger attendait SMALLINT.
-- Ce correctif ajoute une surcharge INTEGER sans supprimer la fonction
-- SMALLINT existante, afin de conserver la compatibilite ascendante.
-- ============================================================================

BEGIN;

CREATE OR REPLACE FUNCTION integration.log_check_step(
    p_run_id UUID,
    p_step_order INTEGER,
    p_step_code TEXT,
    p_step_name TEXT,
    p_step_status TEXT,
    p_started_at TIMESTAMPTZ,
    p_rows_checked BIGINT,
    p_issue_count BIGINT,
    p_result_metrics JSONB,
    p_error_sqlstate TEXT DEFAULT NULL,
    p_error_message TEXT DEFAULT NULL
)
RETURNS VOID
LANGUAGE plpgsql
AS $$
BEGIN
    PERFORM integration.log_check_step(
        p_run_id,
        p_step_order::SMALLINT,
        p_step_code,
        p_step_name,
        p_step_status,
        p_started_at,
        p_rows_checked,
        p_issue_count,
        p_result_metrics,
        p_error_sqlstate,
        p_error_message
    );
END;
$$;

COMMENT ON FUNCTION integration.log_check_step(
    UUID, INTEGER, TEXT, TEXT, TEXT, TIMESTAMPTZ, BIGINT, BIGINT, JSONB, TEXT, TEXT
) IS
'Adaptateur INTEGER pour les numeros de controle ; delegue au logger SMALLINT historique.';

COMMIT;


-- Orchestrateur de verification BAN/Cadastre.
-- Les tables et vues d'historique restent generiques ; les 11 controles ci-dessous
-- sont l'adaptateur de controle specifique a l'integration BAN_CADASTRE.
CREATE OR REPLACE FUNCTION integration.run_ban_cadastre_verification()
RETURNS TABLE (
    run_id UUID,
    execution_status TEXT,
    step_order SMALLINT,
    step_code TEXT,
    step_name TEXT,
    step_status TEXT,
    rows_checked BIGINT,
    issue_count BIGINT,
    duration_ms BIGINT,
    result_metrics JSONB,
    error_sqlstate TEXT,
    error_message TEXT
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_run_id UUID;
    v_started_at TIMESTAMPTZ;
    v_rows BIGINT;
    v_issues BIGINT;
    v_metrics JSONB;
    v_status TEXT;
    v_sqlstate TEXT;
    v_error TEXT;
    v_definition_version INTEGER;
    v_success_count INTEGER;
    v_warning_count INTEGER;
    v_error_count INTEGER;
    v_info_count INTEGER;
    v_skipped_count INTEGER;
BEGIN
    SELECT d.definition_version
      INTO v_definition_version
    FROM integration.integration_definition d
    WHERE d.integration_code = 'BAN_CADASTRE';

    INSERT INTO integration.integration_check_run (
        integration_code,
        execution_type,
        definition_version,
        execution_status,
        executed_by,
        backend_pid
    )
    VALUES (
        'BAN_CADASTRE',
        'VERIFICATION',
        v_definition_version,
        'RUNNING',
        SESSION_USER,
        pg_backend_pid()
    )
    RETURNING integration_check_run.run_id INTO v_run_id;

    -- --------------------------------------------------------------------
    -- 1. Configuration declaree
    -- --------------------------------------------------------------------
    v_started_at := clock_timestamp();
    v_rows := 0; v_issues := 0; v_metrics := '{}'::JSONB;
    v_status := 'SUCCESS'; v_sqlstate := NULL; v_error := NULL;
    BEGIN
        SELECT
            COUNT(*)::BIGINT,
            COALESCE(
                jsonb_agg(
                    jsonb_build_object(
                        'integration_code', d.integration_code,
                        'source_domain_name', d.source_domain_name,
                        'source_publication_name', d.source_publication_name,
                        'source_scope_types', d.source_scope_types,
                        'target_domain_name', d.target_domain_name,
                        'target_publication_name', d.target_publication_name,
                        'target_scope_type', d.target_scope_type,
                        'is_enabled', d.is_enabled,
                        'definition_version', d.definition_version,
                        'definition_config', d.definition_config
                    )
                    ORDER BY d.integration_code
                ), '[]'::JSONB
            )
        INTO v_rows, v_metrics
        FROM integration.integration_definition d
        WHERE d.integration_code = 'BAN_CADASTRE';

        IF v_rows <> 1 OR COALESCE((v_metrics -> 0 ->> 'is_enabled')::BOOLEAN, FALSE) IS NOT TRUE THEN
            v_status := 'ERROR';
            v_issues := 1;
            v_error := 'La definition BAN_CADASTRE est absente, dupliquee ou desactivee.';
        END IF;
    EXCEPTION WHEN OTHERS THEN
        GET STACKED DIAGNOSTICS v_sqlstate = RETURNED_SQLSTATE, v_error = MESSAGE_TEXT;
        v_status := 'ERROR'; v_issues := 1; v_rows := 0;
    END;
    PERFORM integration.log_check_step(v_run_id, 1, 'CONFIGURATION', 'Configuration declaree', v_status, v_started_at, v_rows, v_issues, v_metrics, v_sqlstate, v_error);

    -- --------------------------------------------------------------------
    -- 2. Snapshots BAN actifs et departements couverts
    -- --------------------------------------------------------------------
    v_started_at := clock_timestamp();
    v_rows := 0; v_issues := 0; v_metrics := '{}'::JSONB;
    v_status := 'SUCCESS'; v_sqlstate := NULL; v_error := NULL;
    BEGIN
        SELECT
            COUNT(*)::BIGINT,
            COALESCE(
                jsonb_agg(
                    jsonb_build_object(
                        'ban_snapshot_id', x.ban_snapshot_id,
                        'scope_type', x.scope_type,
                        'scope_key', x.scope_key,
                        'department_codes', x.department_codes
                    ) ORDER BY x.scope_key, x.ban_snapshot_id
                ), '[]'::JSONB
            )
        INTO v_rows, v_metrics
        FROM (
            SELECT
                b.ban_snapshot_id,
                b.scope_type,
                b.scope_key,
                COALESCE(
                    (SELECT jsonb_agg(d.department_code ORDER BY d.department_code)
                     FROM integration.v_ban_cadastre_active_ban_departments d
                     WHERE d.ban_snapshot_id = b.ban_snapshot_id),
                    '[]'::JSONB
                ) AS department_codes
            FROM integration.v_ban_cadastre_active_ban_snapshots b
        ) x;

        IF v_rows = 0 THEN
            v_status := 'ERROR'; v_issues := 1;
            v_error := 'Aucun snapshot BAN actif pour cette integration.';
        END IF;
    EXCEPTION WHEN OTHERS THEN
        GET STACKED DIAGNOSTICS v_sqlstate = RETURNED_SQLSTATE, v_error = MESSAGE_TEXT;
        v_status := 'ERROR'; v_issues := 1; v_rows := 0;
    END;
    PERFORM integration.log_check_step(v_run_id, 2, 'ACTIVE_BAN_SNAPSHOTS', 'Snapshots BAN actifs', v_status, v_started_at, v_rows, v_issues, v_metrics, v_sqlstate, v_error);

    -- --------------------------------------------------------------------
    -- 3. Snapshots Cadastre actifs
    -- --------------------------------------------------------------------
    v_started_at := clock_timestamp();
    v_rows := 0; v_issues := 0; v_metrics := '{}'::JSONB;
    v_status := 'SUCCESS'; v_sqlstate := NULL; v_error := NULL;
    BEGIN
        SELECT
            COUNT(*)::BIGINT,
            COALESCE(
                jsonb_agg(
                    jsonb_build_object(
                        'cadastre_snapshot_id', c.cadastre_snapshot_id,
                        'scope_key', c.scope_key,
                        'department_code', c.department_code
                    ) ORDER BY c.department_code, c.cadastre_snapshot_id
                ), '[]'::JSONB
            )
        INTO v_rows, v_metrics
        FROM integration.v_ban_cadastre_active_cadastre_snapshots c;

        IF v_rows = 0 THEN
            v_status := 'ERROR'; v_issues := 1;
            v_error := 'Aucun snapshot Cadastre actif pour cette integration.';
        END IF;
    EXCEPTION WHEN OTHERS THEN
        GET STACKED DIAGNOSTICS v_sqlstate = RETURNED_SQLSTATE, v_error = MESSAGE_TEXT;
        v_status := 'ERROR'; v_issues := 1; v_rows := 0;
    END;
    PERFORM integration.log_check_step(v_run_id, 3, 'ACTIVE_CADASTRE_SNAPSHOTS', 'Snapshots Cadastre actifs', v_status, v_started_at, v_rows, v_issues, v_metrics, v_sqlstate, v_error);

    -- --------------------------------------------------------------------
    -- 4. Controle central de validite des scopes actifs
    -- --------------------------------------------------------------------
    v_started_at := clock_timestamp();
    v_rows := 0; v_issues := 0; v_metrics := '{}'::JSONB;
    v_status := 'SUCCESS'; v_sqlstate := NULL; v_error := NULL;
    BEGIN
        PERFORM integration.assert_ban_cadastre_configuration();
        v_rows := 1;
        v_metrics := jsonb_build_object('configuration_validated', TRUE);
    EXCEPTION WHEN OTHERS THEN
        GET STACKED DIAGNOSTICS v_sqlstate = RETURNED_SQLSTATE, v_error = MESSAGE_TEXT;
        v_status := 'ERROR'; v_issues := 1;
        v_metrics := jsonb_build_object('configuration_validated', FALSE);
    END;
    PERFORM integration.log_check_step(v_run_id, 4, 'ACTIVE_SCOPE_VALIDATION', 'Validite des perimetres actifs', v_status, v_started_at, v_rows, v_issues, v_metrics, v_sqlstate, v_error);

    -- --------------------------------------------------------------------
    -- 5. Coherence des snapshots presents dans les vues materialisees
    -- --------------------------------------------------------------------
    v_started_at := clock_timestamp();
    v_rows := 0; v_issues := 0; v_metrics := '{}'::JSONB;
    v_status := 'SUCCESS'; v_sqlstate := NULL; v_error := NULL;
    BEGIN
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
        ), checks AS (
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
        ), by_view AS (
            SELECT
                object_name,
                COUNT(*)::BIGINT AS row_count,
                COUNT(DISTINCT ban_snapshot_id)::BIGINT AS ban_snapshot_count,
                COUNT(DISTINCT cadastre_snapshot_id)::BIGINT AS cadastre_snapshot_count,
                ARRAY_AGG(DISTINCT ban_snapshot_id ORDER BY ban_snapshot_id)
                    FILTER (WHERE ban_snapshot_id IS NOT NULL) AS ban_snapshot_ids,
                ARRAY_AGG(DISTINCT cadastre_snapshot_id ORDER BY cadastre_snapshot_id)
                    FILTER (WHERE cadastre_snapshot_id IS NOT NULL) AS cadastre_snapshot_ids,
                COUNT(*) FILTER (WHERE cadastre_snapshot_id IS NULL)::BIGINT
                    AS rows_without_cadastre_snapshot,
                COUNT(*) FILTER (
                    WHERE NOT ban_snapshot_is_active OR NOT cadastre_snapshot_is_current
                )::BIGINT AS stale_row_count
            FROM checks
            GROUP BY object_name
        )
        SELECT
            COALESCE(SUM(b.row_count), 0)::BIGINT,
            COALESCE(SUM(b.stale_row_count), 0)::BIGINT,
            COALESCE(
                jsonb_agg(
                    jsonb_build_object(
                        'object_name', b.object_name,
                        'row_count', b.row_count,
                        'ban_snapshot_count', b.ban_snapshot_count,
                        'cadastre_snapshot_count', b.cadastre_snapshot_count,
                        'ban_snapshot_ids', to_jsonb(b.ban_snapshot_ids),
                        'cadastre_snapshot_ids', to_jsonb(b.cadastre_snapshot_ids),
                        'rows_without_cadastre_snapshot', b.rows_without_cadastre_snapshot,
                        'stale_row_count', b.stale_row_count
                    ) ORDER BY b.object_name
                ), '[]'::JSONB
            )
        INTO v_rows, v_issues, v_metrics
        FROM by_view b;

        IF v_issues > 0 THEN
            v_status := 'WARNING';
            v_error := 'Au moins une ligne reference un snapshot inactif ou incoherent.';
        END IF;
    EXCEPTION WHEN OTHERS THEN
        GET STACKED DIAGNOSTICS v_sqlstate = RETURNED_SQLSTATE, v_error = MESSAGE_TEXT;
        v_status := 'ERROR'; v_issues := 1; v_rows := 0;
    END;
    PERFORM integration.log_check_step(v_run_id, 5, 'MATERIALIZED_SNAPSHOT_COHERENCE', 'Coherence des snapshots materialises', v_status, v_started_at, v_rows, v_issues, v_metrics, v_sqlstate, v_error);

    -- --------------------------------------------------------------------
    -- 6. Communes : couverture et correspondances par departement
    -- --------------------------------------------------------------------
    v_started_at := clock_timestamp();
    v_rows := 0; v_issues := 0; v_metrics := '{}'::JSONB;
    v_status := 'INFO'; v_sqlstate := NULL; v_error := NULL;
    BEGIN
        SELECT
            COALESCE(SUM(x.row_count), 0)::BIGINT,
            COALESCE(jsonb_agg(
                jsonb_build_object(
                    'cadastre_department_code', x.cadastre_department_code,
                    'match_status', x.match_status,
                    'commune_count', x.row_count
                ) ORDER BY x.cadastre_department_code, x.match_status
            ), '[]'::JSONB)
        INTO v_rows, v_metrics
        FROM (
            SELECT cadastre_department_code, match_status, COUNT(*)::BIGINT AS row_count
            FROM integration.mv_ban_cadastre_commune
            GROUP BY cadastre_department_code, match_status
        ) x;
    EXCEPTION WHEN OTHERS THEN
        GET STACKED DIAGNOSTICS v_sqlstate = RETURNED_SQLSTATE, v_error = MESSAGE_TEXT;
        v_status := 'ERROR'; v_issues := 1; v_rows := 0;
    END;
    PERFORM integration.log_check_step(v_run_id, 6, 'COMMUNE_MATCH_DISTRIBUTION', 'Statuts de rapprochement des communes', v_status, v_started_at, v_rows, v_issues, v_metrics, v_sqlstate, v_error);

    -- --------------------------------------------------------------------
    -- 7. Parcelles : statut des references BAN par departement
    -- --------------------------------------------------------------------
    v_started_at := clock_timestamp();
    v_rows := 0; v_issues := 0; v_metrics := '{}'::JSONB;
    v_status := 'INFO'; v_sqlstate := NULL; v_error := NULL;
    BEGIN
        SELECT
            COALESCE(SUM(x.row_count), 0)::BIGINT,
            COALESCE(jsonb_agg(
                jsonb_build_object(
                    'cadastre_department_code', x.cadastre_department_code,
                    'match_status', x.match_status,
                    'parcel_count', x.row_count
                ) ORDER BY x.cadastre_department_code, x.match_status
            ), '[]'::JSONB)
        INTO v_rows, v_metrics
        FROM (
            SELECT cadastre_department_code, match_status, COUNT(*)::BIGINT AS row_count
            FROM integration.mv_ban_cadastre_parcelle
            GROUP BY cadastre_department_code, match_status
        ) x;
    EXCEPTION WHEN OTHERS THEN
        GET STACKED DIAGNOSTICS v_sqlstate = RETURNED_SQLSTATE, v_error = MESSAGE_TEXT;
        v_status := 'ERROR'; v_issues := 1; v_rows := 0;
    END;
    PERFORM integration.log_check_step(v_run_id, 7, 'PARCEL_MATCH_DISTRIBUTION', 'Statuts de rapprochement des parcelles', v_status, v_started_at, v_rows, v_issues, v_metrics, v_sqlstate, v_error);

    -- --------------------------------------------------------------------
    -- 8. Associations explicites adresse-parcelle BAN
    -- --------------------------------------------------------------------
    v_started_at := clock_timestamp();
    v_rows := 0; v_issues := 0; v_metrics := '{}'::JSONB;
    v_status := 'INFO'; v_sqlstate := NULL; v_error := NULL;
    BEGIN
        SELECT
            COALESCE(SUM(x.row_count), 0)::BIGINT,
            COALESCE(jsonb_agg(
                jsonb_build_object(
                    'cadastre_department_code', x.cadastre_department_code,
                    'parcel_match_status', x.parcel_match_status,
                    'association_count', x.row_count
                ) ORDER BY x.cadastre_department_code, x.parcel_match_status
            ), '[]'::JSONB)
        INTO v_rows, v_metrics
        FROM (
            SELECT cadastre_department_code, parcel_match_status, COUNT(*)::BIGINT AS row_count
            FROM integration.mv_ban_cadastre_adresse_parcelle
            GROUP BY cadastre_department_code, parcel_match_status
        ) x;
    EXCEPTION WHEN OTHERS THEN
        GET STACKED DIAGNOSTICS v_sqlstate = RETURNED_SQLSTATE, v_error = MESSAGE_TEXT;
        v_status := 'ERROR'; v_issues := 1; v_rows := 0;
    END;
    PERFORM integration.log_check_step(v_run_id, 8, 'ADDRESS_PARCEL_DISTRIBUTION', 'Statuts des associations adresse-parcelle', v_status, v_started_at, v_rows, v_issues, v_metrics, v_sqlstate, v_error);

    -- --------------------------------------------------------------------
    -- 9. Diagnostic spatial detaille
    -- --------------------------------------------------------------------
    v_started_at := clock_timestamp();
    v_rows := 0; v_issues := 0; v_metrics := '{}'::JSONB;
    v_status := 'INFO'; v_sqlstate := NULL; v_error := NULL;
    BEGIN
        SELECT
            COALESCE(SUM(x.address_count), 0)::BIGINT,
            COALESCE(jsonb_agg(
                jsonb_build_object(
                    'cadastre_department_code', x.cadastre_department_code,
                    'type_position', x.type_position,
                    'source_position', x.source_position,
                    'spatial_match_status', x.spatial_match_status,
                    'address_count', x.address_count
                ) ORDER BY x.cadastre_department_code, x.type_position,
                         x.source_position, x.spatial_match_status
            ), '[]'::JSONB)
        INTO v_rows, v_metrics
        FROM (
            SELECT
                cadastre_department_code,
                type_position,
                source_position,
                spatial_match_status,
                COUNT(DISTINCT ban_adresse_id)::BIGINT AS address_count
            FROM integration.mv_ban_cadastre_adresse_spatiale
            GROUP BY cadastre_department_code, type_position, source_position, spatial_match_status
        ) x;
    EXCEPTION WHEN OTHERS THEN
        GET STACKED DIAGNOSTICS v_sqlstate = RETURNED_SQLSTATE, v_error = MESSAGE_TEXT;
        v_status := 'ERROR'; v_issues := 1; v_rows := 0;
    END;
    PERFORM integration.log_check_step(v_run_id, 9, 'SPATIAL_MATCH_DISTRIBUTION', 'Diagnostic des rapprochements spatiaux', v_status, v_started_at, v_rows, v_issues, v_metrics, v_sqlstate, v_error);

    -- --------------------------------------------------------------------
    -- 10. Candidats multiples, sans candidat et couverture indisponible
    -- --------------------------------------------------------------------
    v_started_at := clock_timestamp();
    v_rows := 0; v_issues := 0; v_metrics := '{}'::JSONB;
    v_status := 'INFO'; v_sqlstate := NULL; v_error := NULL;
    BEGIN
        SELECT
            COALESCE(SUM(x.address_count), 0)::BIGINT,
            COALESCE(jsonb_agg(
                jsonb_build_object(
                    'cadastre_department_code', x.cadastre_department_code,
                    'coverage_status', x.coverage_status,
                    'spatial_match_status', x.spatial_match_status,
                    'address_count', x.address_count
                ) ORDER BY x.cadastre_department_code, x.coverage_status, x.spatial_match_status
            ), '[]'::JSONB)
        INTO v_rows, v_metrics
        FROM (
            SELECT
                cadastre_department_code,
                coverage_status,
                spatial_match_status,
                COUNT(DISTINCT ban_adresse_id)::BIGINT AS address_count
            FROM integration.mv_ban_cadastre_adresse_spatiale
            GROUP BY cadastre_department_code, coverage_status, spatial_match_status
        ) x;
    EXCEPTION WHEN OTHERS THEN
        GET STACKED DIAGNOSTICS v_sqlstate = RETURNED_SQLSTATE, v_error = MESSAGE_TEXT;
        v_status := 'ERROR'; v_issues := 1; v_rows := 0;
    END;
    PERFORM integration.log_check_step(v_run_id, 10, 'SPATIAL_COVERAGE_DISTRIBUTION', 'Couverture et multiplicite des candidats spatiaux', v_status, v_started_at, v_rows, v_issues, v_metrics, v_sqlstate, v_error);

    -- --------------------------------------------------------------------
    -- 11. Historique des validations et corrections manuelles
    -- --------------------------------------------------------------------
    v_started_at := clock_timestamp();
    v_rows := 0; v_issues := 0; v_metrics := '{}'::JSONB;
    v_status := 'INFO'; v_sqlstate := NULL; v_error := NULL;
    BEGIN
        SELECT
            (SELECT COUNT(*) FROM integration.ban_cadastre_match_decision)
              + (SELECT COUNT(*) FROM integration.ban_cadastre_match_override),
            jsonb_build_object(
                'decision_count', (SELECT COUNT(*) FROM integration.ban_cadastre_match_decision),
                'decisions_by_type_status', COALESCE((
                    SELECT jsonb_agg(jsonb_build_object(
                        'match_type', x.match_type,
                        'decision_status', x.decision_status,
                        'row_count', x.row_count
                    ) ORDER BY x.match_type, x.decision_status)
                    FROM (
                        SELECT match_type, decision_status, COUNT(*)::BIGINT AS row_count
                        FROM integration.ban_cadastre_match_decision
                        GROUP BY match_type, decision_status
                    ) x
                ), '[]'::JSONB),
                'override_count', (SELECT COUNT(*) FROM integration.ban_cadastre_match_override),
                'overrides_by_type_action', COALESCE((
                    SELECT jsonb_agg(jsonb_build_object(
                        'match_type', x.match_type,
                        'override_action', x.override_action,
                        'row_count', x.row_count
                    ) ORDER BY x.match_type, x.override_action)
                    FROM (
                        SELECT match_type, override_action, COUNT(*)::BIGINT AS row_count
                        FROM integration.ban_cadastre_match_override
                        GROUP BY match_type, override_action
                    ) x
                ), '[]'::JSONB)
            )
        INTO v_rows, v_metrics;
    EXCEPTION WHEN OTHERS THEN
        GET STACKED DIAGNOSTICS v_sqlstate = RETURNED_SQLSTATE, v_error = MESSAGE_TEXT;
        v_status := 'ERROR'; v_issues := 1; v_rows := 0;
    END;
    PERFORM integration.log_check_step(v_run_id, 11, 'MANUAL_DECISIONS_OVERRIDES', 'Historique des decisions et overrides', v_status, v_started_at, v_rows, v_issues, v_metrics, v_sqlstate, v_error);

    -- Synthese d'execution et conservation du contexte des snapshots.
    SELECT
        COUNT(*) FILTER (WHERE s.step_status = 'SUCCESS')::INTEGER,
        COUNT(*) FILTER (WHERE s.step_status = 'WARNING')::INTEGER,
        COUNT(*) FILTER (WHERE s.step_status = 'ERROR')::INTEGER,
        COUNT(*) FILTER (WHERE s.step_status = 'INFO')::INTEGER,
        COUNT(*) FILTER (WHERE s.step_status = 'SKIPPED')::INTEGER
    INTO v_success_count, v_warning_count, v_error_count, v_info_count, v_skipped_count
    FROM integration.integration_check_step s
    WHERE s.run_id = v_run_id;

    UPDATE integration.integration_check_run r
    SET
        execution_status = CASE
            WHEN v_error_count > 0 THEN 'ERROR'
            WHEN v_warning_count > 0 THEN 'WARNING'
            ELSE 'SUCCESS'
        END,
        completed_at = clock_timestamp(),
        source_context = jsonb_build_object(
            'ban_snapshots', COALESCE((
                SELECT s.result_metrics
                FROM integration.integration_check_step s
                WHERE s.run_id = v_run_id AND s.step_code = 'ACTIVE_BAN_SNAPSHOTS'
            ), '[]'::JSONB),
            'cadastre_snapshots', COALESCE((
                SELECT s.result_metrics
                FROM integration.integration_check_step s
                WHERE s.run_id = v_run_id AND s.step_code = 'ACTIVE_CADASTRE_SNAPSHOTS'
            ), '[]'::JSONB)
        ),
        summary = jsonb_build_object(
            'control_count', v_success_count + v_warning_count + v_error_count + v_info_count + v_skipped_count,
            'success_count', v_success_count,
            'warning_count', v_warning_count,
            'error_count', v_error_count,
            'info_count', v_info_count,
            'skipped_count', v_skipped_count
        )
    WHERE r.run_id = v_run_id;

    RETURN QUERY
    SELECT
        r.run_id,
        r.execution_status::TEXT,
        s.step_order,
        s.step_code::TEXT,
        s.step_name::TEXT,
        s.step_status::TEXT,
        s.rows_checked,
        s.issue_count,
        s.duration_ms,
        s.result_metrics,
        s.error_sqlstate::TEXT,
        s.error_message::TEXT
    FROM integration.integration_check_run r
    JOIN integration.integration_check_step s
      ON s.run_id = r.run_id
    WHERE r.run_id = v_run_id
    ORDER BY s.step_order;
END;
$$;

COMMENT ON FUNCTION integration.run_ban_cadastre_verification() IS
    'Execute et historise les 11 controles de l integration BAN_CADASTRE.';

COMMIT;
