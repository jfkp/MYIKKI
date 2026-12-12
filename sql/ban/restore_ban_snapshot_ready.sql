-- Annule uniquement la publication automatique du snapshot BAN créée
-- par l'ancien loader, sans supprimer ni recharger les données Gold.
-- Le script s'arrête si le snapshot n'est plus ACTIVE ou si le pointeur
-- actif ne désigne plus exactement ce snapshot.

BEGIN;

DO $$
DECLARE
    v_snapshot_id CONSTANT uuid := '70a1a7cd-7a17-4772-b31a-031f7e74f666';
    v_domain_name text;
    v_publication_name text;
    v_scope_type text;
    v_scope_key text;
    v_status text;
    v_active_snapshot_id uuid;
    v_rows integer;
BEGIN
    SELECT
        domain_name,
        publication_name,
        scope_type,
        scope_key,
        status
    INTO
        v_domain_name,
        v_publication_name,
        v_scope_type,
        v_scope_key,
        v_status
    FROM meta.gold_snapshot
    WHERE snapshot_id = v_snapshot_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Snapshot BAN introuvable : %', v_snapshot_id;
    END IF;

    IF v_domain_name <> 'ban'
       OR v_publication_name <> 'referentiel_adresses'
       OR v_scope_type <> 'department_set'
       OR v_scope_key <> 'departments:13,30,34' THEN
        RAISE EXCEPTION 'Identité inattendue pour le snapshot % : %/%/%/%',
            v_snapshot_id,
            v_domain_name,
            v_publication_name,
            v_scope_type,
            v_scope_key;
    END IF;

    IF v_status <> 'ACTIVE' THEN
        RAISE EXCEPTION 'Le snapshot % doit être ACTIVE ; statut actuel : %',
            v_snapshot_id,
            v_status;
    END IF;

    SELECT active_snapshot_id
    INTO v_active_snapshot_id
    FROM meta.gold_snapshot_control
    WHERE domain_name = v_domain_name
      AND publication_name = v_publication_name
      AND scope_type = v_scope_type
      AND scope_key = v_scope_key
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Ligne de contrôle absente pour le snapshot %', v_snapshot_id;
    END IF;

    IF v_active_snapshot_id IS DISTINCT FROM v_snapshot_id THEN
        RAISE EXCEPTION
            'Le pointeur actif (%) ne désigne pas le snapshot cible (%). Aucune modification effectuée.',
            v_active_snapshot_id,
            v_snapshot_id;
    END IF;

    -- Aucun snapshot antérieur n'était actif selon le journal du chargement
    -- (ancien snapshot=None) : on remet donc le pointeur à NULL.
    UPDATE meta.gold_snapshot_control
    SET active_snapshot_id = NULL,
        updated_at = clock_timestamp()
    WHERE domain_name = v_domain_name
      AND publication_name = v_publication_name
      AND scope_type = v_scope_type
      AND scope_key = v_scope_key
      AND active_snapshot_id = v_snapshot_id;

    GET DIAGNOSTICS v_rows = ROW_COUNT;
    IF v_rows <> 1 THEN
        RAISE EXCEPTION 'Réinitialisation du pointeur impossible pour %', v_snapshot_id;
    END IF;

    -- READY signifie construit et contrôlé, mais pas publié.
    -- Les horodatages sont recalés sur les événements du journal fourni.
    UPDATE meta.gold_snapshot
    SET status = 'READY',
        started_at = TIMESTAMPTZ '2026-12-08 19:12:05.086652+01:00',
        completed_at = TIMESTAMPTZ '2026-12-08 19:22:12.465+01:00',
        published_at = NULL,
        error_message = NULL
    WHERE snapshot_id = v_snapshot_id
      AND status = 'ACTIVE';

    GET DIAGNOSTICS v_rows = ROW_COUNT;
    IF v_rows <> 1 THEN
        RAISE EXCEPTION 'Retour du snapshot à READY impossible pour %', v_snapshot_id;
    END IF;
END;
$$;

COMMIT;

-- Contrôle post-correction : attendu READY, published_at NULL,
-- pointeur actif NULL pour cette identité BAN.
SELECT
    s.snapshot_id,
    s.status,
    s.started_at,
    s.completed_at,
    s.published_at,
    c.active_snapshot_id
FROM meta.gold_snapshot AS s
JOIN meta.gold_snapshot_control AS c
  ON c.domain_name = s.domain_name
 AND c.publication_name = s.publication_name
 AND c.scope_type = s.scope_type
 AND c.scope_key = s.scope_key
WHERE s.snapshot_id = '70a1a7cd-7a17-4772-b31a-031f7e74f666';
