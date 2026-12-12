WITH silver_executions AS (
    SELECT DISTINCT execution_id
    FROM (
        SELECT execution_id FROM silver.bdt_adresse_ban
        UNION ALL SELECT execution_id FROM silver.bdt_aerodrome
        UNION ALL SELECT execution_id FROM silver.bdt_arrondissement
        UNION ALL SELECT execution_id FROM silver.bdt_bassin_versant_topographique
        UNION ALL SELECT execution_id FROM silver.bdt_batiment
        UNION ALL SELECT execution_id FROM silver.bdt_batiment_rnb_lien_bdtopo
        UNION ALL SELECT execution_id FROM silver.bdt_canalisation
        UNION ALL SELECT execution_id FROM silver.bdt_canton
        UNION ALL SELECT execution_id FROM silver.bdt_cimetiere
        UNION ALL SELECT execution_id FROM silver.bdt_collectivite_territoriale
        UNION ALL SELECT execution_id FROM silver.bdt_commune
        UNION ALL SELECT execution_id FROM silver.bdt_commune_associee_ou_deleguee
        UNION ALL SELECT execution_id FROM silver.bdt_construction_lineaire
        UNION ALL SELECT execution_id FROM silver.bdt_construction_ponctuelle
        UNION ALL SELECT execution_id FROM silver.bdt_construction_surfacique
        UNION ALL SELECT execution_id FROM silver.bdt_cours_d_eau
        UNION ALL SELECT execution_id FROM silver.bdt_departement
        UNION ALL SELECT execution_id FROM silver.bdt_detail_hydrographique
        UNION ALL SELECT execution_id FROM silver.bdt_detail_orographique
        UNION ALL SELECT execution_id FROM silver.bdt_epci
        UNION ALL SELECT execution_id FROM silver.bdt_equipement_de_transport
        UNION ALL SELECT execution_id FROM silver.bdt_erp
        UNION ALL SELECT execution_id FROM silver.bdt_foret_publique
        UNION ALL SELECT execution_id FROM silver.bdt_haie
        UNION ALL SELECT execution_id FROM silver.bdt_itineraire_autre
        UNION ALL SELECT execution_id FROM silver.bdt_lien_adresse_vers_bdtopo
        UNION ALL SELECT execution_id FROM silver.bdt_lieu_dit_non_habite
        UNION ALL SELECT execution_id FROM silver.bdt_ligne_electrique
        UNION ALL SELECT execution_id FROM silver.bdt_ligne_orographique
        UNION ALL SELECT execution_id FROM silver.bdt_limite_terre_mer
        UNION ALL SELECT execution_id FROM silver.bdt_noeud_hydrographique
        UNION ALL SELECT execution_id FROM silver.bdt_non_communication
        UNION ALL SELECT execution_id FROM silver.bdt_parc_ou_reserve
        UNION ALL SELECT execution_id FROM silver.bdt_piste_d_aerodrome
        UNION ALL SELECT execution_id FROM silver.bdt_plan_d_eau
        UNION ALL SELECT execution_id FROM silver.bdt_point_de_repere
        UNION ALL SELECT execution_id FROM silver.bdt_point_du_reseau
        UNION ALL SELECT execution_id FROM silver.bdt_poste_de_transformation
        UNION ALL SELECT execution_id FROM silver.bdt_pylone
        UNION ALL SELECT execution_id FROM silver.bdt_region
        UNION ALL SELECT execution_id FROM silver.bdt_reservoir
        UNION ALL SELECT execution_id FROM silver.bdt_route_numerotee_ou_nommee
        UNION ALL SELECT execution_id FROM silver.bdt_section_de_points_de_repere
        UNION ALL SELECT execution_id FROM silver.bdt_surface_hydrographique
        UNION ALL SELECT execution_id FROM silver.bdt_terrain_de_sport
        UNION ALL SELECT execution_id FROM silver.bdt_toponymie
        UNION ALL SELECT execution_id FROM silver.bdt_transport_par_cable
        UNION ALL SELECT execution_id FROM silver.bdt_troncon_de_route
        UNION ALL SELECT execution_id FROM silver.bdt_troncon_de_voie_ferree
        UNION ALL SELECT execution_id FROM silver.bdt_troncon_hydrographique
        UNION ALL SELECT execution_id FROM silver.bdt_voie_ferree_nommee
        UNION ALL SELECT execution_id FROM silver.bdt_voie_nommee
        UNION ALL SELECT execution_id FROM silver.bdt_zone_d_activite_ou_d_interet
        UNION ALL SELECT execution_id FROM silver.bdt_zone_d_estran
        UNION ALL SELECT execution_id FROM silver.bdt_zone_d_habitation
        UNION ALL SELECT execution_id FROM silver.bdt_zone_de_vegetation
    ) x
)
SELECT
    e.execution_id,
    e.acquisition_dataset_id,
    e.started_at,
    e.completed_at,
    e.records_read,
    e.records_loaded,
    e.status,
    e.error_message
FROM meta.ingestion_execution e
JOIN silver_executions s USING (execution_id)
ORDER BY e.started_at;