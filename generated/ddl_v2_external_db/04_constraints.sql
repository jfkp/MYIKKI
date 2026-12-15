-- Contraintes PRIMARY KEY / UNIQUE / CHECK — ajout non destructif
-- Généré automatiquement. Revue requise avant exécution.
-- Le script doit être exécuté sur la base cible configurée.

BEGIN;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_adresse_ban_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_adresse_ban')
    ) THEN
        ALTER TABLE "gold"."bdt_adresse_ban" ADD CONSTRAINT "bdt_adresse_ban_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_aerodrome_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_aerodrome')
    ) THEN
        ALTER TABLE "gold"."bdt_aerodrome" ADD CONSTRAINT "bdt_aerodrome_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_arrondissement_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_arrondissement')
    ) THEN
        ALTER TABLE "gold"."bdt_arrondissement" ADD CONSTRAINT "bdt_arrondissement_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_bassin_versant_topographique_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_bassin_versant_topographique')
    ) THEN
        ALTER TABLE "gold"."bdt_bassin_versant_topographique" ADD CONSTRAINT "bdt_bassin_versant_topographique_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_batiment_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_batiment')
    ) THEN
        ALTER TABLE "gold"."bdt_batiment" ADD CONSTRAINT "bdt_batiment_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_batiment_rnb_lien_bdtopo_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_batiment_rnb_lien_bdtopo')
    ) THEN
        ALTER TABLE "gold"."bdt_batiment_rnb_lien_bdtopo" ADD CONSTRAINT "bdt_batiment_rnb_lien_bdtopo_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_canalisation_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_canalisation')
    ) THEN
        ALTER TABLE "gold"."bdt_canalisation" ADD CONSTRAINT "bdt_canalisation_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_canton_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_canton')
    ) THEN
        ALTER TABLE "gold"."bdt_canton" ADD CONSTRAINT "bdt_canton_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_cimetiere_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_cimetiere')
    ) THEN
        ALTER TABLE "gold"."bdt_cimetiere" ADD CONSTRAINT "bdt_cimetiere_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_collectivite_territoriale_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_collectivite_territoriale')
    ) THEN
        ALTER TABLE "gold"."bdt_collectivite_territoriale" ADD CONSTRAINT "bdt_collectivite_territoriale_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_commune_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_commune')
    ) THEN
        ALTER TABLE "gold"."bdt_commune" ADD CONSTRAINT "bdt_commune_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_commune_associee_ou_deleguee_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_commune_associee_ou_deleguee')
    ) THEN
        ALTER TABLE "gold"."bdt_commune_associee_ou_deleguee" ADD CONSTRAINT "bdt_commune_associee_ou_deleguee_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_construction_lineaire_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_construction_lineaire')
    ) THEN
        ALTER TABLE "gold"."bdt_construction_lineaire" ADD CONSTRAINT "bdt_construction_lineaire_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_construction_ponctuelle_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_construction_ponctuelle')
    ) THEN
        ALTER TABLE "gold"."bdt_construction_ponctuelle" ADD CONSTRAINT "bdt_construction_ponctuelle_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_construction_surfacique_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_construction_surfacique')
    ) THEN
        ALTER TABLE "gold"."bdt_construction_surfacique" ADD CONSTRAINT "bdt_construction_surfacique_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_cours_d_eau_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_cours_d_eau')
    ) THEN
        ALTER TABLE "gold"."bdt_cours_d_eau" ADD CONSTRAINT "bdt_cours_d_eau_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_departement_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_departement')
    ) THEN
        ALTER TABLE "gold"."bdt_departement" ADD CONSTRAINT "bdt_departement_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_detail_hydrographique_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_detail_hydrographique')
    ) THEN
        ALTER TABLE "gold"."bdt_detail_hydrographique" ADD CONSTRAINT "bdt_detail_hydrographique_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_detail_orographique_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_detail_orographique')
    ) THEN
        ALTER TABLE "gold"."bdt_detail_orographique" ADD CONSTRAINT "bdt_detail_orographique_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_epci_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_epci')
    ) THEN
        ALTER TABLE "gold"."bdt_epci" ADD CONSTRAINT "bdt_epci_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_equipement_de_transport_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_equipement_de_transport')
    ) THEN
        ALTER TABLE "gold"."bdt_equipement_de_transport" ADD CONSTRAINT "bdt_equipement_de_transport_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_erp_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_erp')
    ) THEN
        ALTER TABLE "gold"."bdt_erp" ADD CONSTRAINT "bdt_erp_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_foret_publique_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_foret_publique')
    ) THEN
        ALTER TABLE "gold"."bdt_foret_publique" ADD CONSTRAINT "bdt_foret_publique_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_haie_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_haie')
    ) THEN
        ALTER TABLE "gold"."bdt_haie" ADD CONSTRAINT "bdt_haie_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_itineraire_autre_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_itineraire_autre')
    ) THEN
        ALTER TABLE "gold"."bdt_itineraire_autre" ADD CONSTRAINT "bdt_itineraire_autre_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_lien_adresse_vers_bdtopo_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_lien_adresse_vers_bdtopo')
    ) THEN
        ALTER TABLE "gold"."bdt_lien_adresse_vers_bdtopo" ADD CONSTRAINT "bdt_lien_adresse_vers_bdtopo_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_lieu_dit_non_habite_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_lieu_dit_non_habite')
    ) THEN
        ALTER TABLE "gold"."bdt_lieu_dit_non_habite" ADD CONSTRAINT "bdt_lieu_dit_non_habite_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_ligne_electrique_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_ligne_electrique')
    ) THEN
        ALTER TABLE "gold"."bdt_ligne_electrique" ADD CONSTRAINT "bdt_ligne_electrique_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_ligne_orographique_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_ligne_orographique')
    ) THEN
        ALTER TABLE "gold"."bdt_ligne_orographique" ADD CONSTRAINT "bdt_ligne_orographique_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_limite_terre_mer_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_limite_terre_mer')
    ) THEN
        ALTER TABLE "gold"."bdt_limite_terre_mer" ADD CONSTRAINT "bdt_limite_terre_mer_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_noeud_hydrographique_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_noeud_hydrographique')
    ) THEN
        ALTER TABLE "gold"."bdt_noeud_hydrographique" ADD CONSTRAINT "bdt_noeud_hydrographique_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_non_communication_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_non_communication')
    ) THEN
        ALTER TABLE "gold"."bdt_non_communication" ADD CONSTRAINT "bdt_non_communication_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_parc_ou_reserve_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_parc_ou_reserve')
    ) THEN
        ALTER TABLE "gold"."bdt_parc_ou_reserve" ADD CONSTRAINT "bdt_parc_ou_reserve_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_piste_d_aerodrome_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_piste_d_aerodrome')
    ) THEN
        ALTER TABLE "gold"."bdt_piste_d_aerodrome" ADD CONSTRAINT "bdt_piste_d_aerodrome_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_plan_d_eau_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_plan_d_eau')
    ) THEN
        ALTER TABLE "gold"."bdt_plan_d_eau" ADD CONSTRAINT "bdt_plan_d_eau_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_point_de_repere_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_point_de_repere')
    ) THEN
        ALTER TABLE "gold"."bdt_point_de_repere" ADD CONSTRAINT "bdt_point_de_repere_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_point_du_reseau_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_point_du_reseau')
    ) THEN
        ALTER TABLE "gold"."bdt_point_du_reseau" ADD CONSTRAINT "bdt_point_du_reseau_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_poste_de_transformation_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_poste_de_transformation')
    ) THEN
        ALTER TABLE "gold"."bdt_poste_de_transformation" ADD CONSTRAINT "bdt_poste_de_transformation_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_pylone_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_pylone')
    ) THEN
        ALTER TABLE "gold"."bdt_pylone" ADD CONSTRAINT "bdt_pylone_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_region_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_region')
    ) THEN
        ALTER TABLE "gold"."bdt_region" ADD CONSTRAINT "bdt_region_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_reservoir_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_reservoir')
    ) THEN
        ALTER TABLE "gold"."bdt_reservoir" ADD CONSTRAINT "bdt_reservoir_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_route_numerotee_ou_nommee_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_route_numerotee_ou_nommee')
    ) THEN
        ALTER TABLE "gold"."bdt_route_numerotee_ou_nommee" ADD CONSTRAINT "bdt_route_numerotee_ou_nommee_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_section_de_points_de_repere_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_section_de_points_de_repere')
    ) THEN
        ALTER TABLE "gold"."bdt_section_de_points_de_repere" ADD CONSTRAINT "bdt_section_de_points_de_repere_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_surface_hydrographique_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_surface_hydrographique')
    ) THEN
        ALTER TABLE "gold"."bdt_surface_hydrographique" ADD CONSTRAINT "bdt_surface_hydrographique_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_terrain_de_sport_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_terrain_de_sport')
    ) THEN
        ALTER TABLE "gold"."bdt_terrain_de_sport" ADD CONSTRAINT "bdt_terrain_de_sport_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_toponymie_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_toponymie')
    ) THEN
        ALTER TABLE "gold"."bdt_toponymie" ADD CONSTRAINT "bdt_toponymie_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_transport_par_cable_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_transport_par_cable')
    ) THEN
        ALTER TABLE "gold"."bdt_transport_par_cable" ADD CONSTRAINT "bdt_transport_par_cable_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_troncon_de_route_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_troncon_de_route')
    ) THEN
        ALTER TABLE "gold"."bdt_troncon_de_route" ADD CONSTRAINT "bdt_troncon_de_route_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_troncon_de_voie_ferree_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_troncon_de_voie_ferree')
    ) THEN
        ALTER TABLE "gold"."bdt_troncon_de_voie_ferree" ADD CONSTRAINT "bdt_troncon_de_voie_ferree_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_troncon_hydrographique_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_troncon_hydrographique')
    ) THEN
        ALTER TABLE "gold"."bdt_troncon_hydrographique" ADD CONSTRAINT "bdt_troncon_hydrographique_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_voie_ferree_nommee_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_voie_ferree_nommee')
    ) THEN
        ALTER TABLE "gold"."bdt_voie_ferree_nommee" ADD CONSTRAINT "bdt_voie_ferree_nommee_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_voie_nommee_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_voie_nommee')
    ) THEN
        ALTER TABLE "gold"."bdt_voie_nommee" ADD CONSTRAINT "bdt_voie_nommee_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_zone_d_activite_ou_d_interet_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_zone_d_activite_ou_d_interet')
    ) THEN
        ALTER TABLE "gold"."bdt_zone_d_activite_ou_d_interet" ADD CONSTRAINT "bdt_zone_d_activite_ou_d_interet_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_zone_d_estran_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_zone_d_estran')
    ) THEN
        ALTER TABLE "gold"."bdt_zone_d_estran" ADD CONSTRAINT "bdt_zone_d_estran_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_zone_d_habitation_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_zone_d_habitation')
    ) THEN
        ALTER TABLE "gold"."bdt_zone_d_habitation" ADD CONSTRAINT "bdt_zone_d_habitation_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_zone_de_vegetation_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_zone_de_vegetation')
    ) THEN
        ALTER TABLE "gold"."bdt_zone_de_vegetation" ADD CONSTRAINT "bdt_zone_de_vegetation_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_batiment_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.cad_batiment')
    ) THEN
        ALTER TABLE "gold"."cad_batiment" ADD CONSTRAINT "cad_batiment_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_cad_batiment_geom_valid'
          AND conrelid = pg_catalog.to_regclass('gold.cad_batiment')
    ) THEN
        ALTER TABLE "gold"."cad_batiment" ADD CONSTRAINT "ck_cad_batiment_geom_valid" CHECK (ST_IsValid(geom) AND NOT ST_IsEmpty(geom));
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_cad_batiment_source_silver_id'
          AND conrelid = pg_catalog.to_regclass('gold.cad_batiment')
    ) THEN
        ALTER TABLE "gold"."cad_batiment" ADD CONSTRAINT "ck_cad_batiment_source_silver_id" CHECK (source_silver_id > 0);
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_cad_batiment_source_row_number'
          AND conrelid = pg_catalog.to_regclass('gold.cad_batiment')
    ) THEN
        ALTER TABLE "gold"."cad_batiment" ADD CONSTRAINT "ck_cad_batiment_source_row_number" CHECK (source_row_number > 0);
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_communes_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.cad_communes')
    ) THEN
        ALTER TABLE "gold"."cad_communes" ADD CONSTRAINT "cad_communes_pkey" PRIMARY KEY ("commune_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_communes_snapshot_id_code_insee_key'
          AND conrelid = pg_catalog.to_regclass('gold.cad_communes')
    ) THEN
        ALTER TABLE "gold"."cad_communes" ADD CONSTRAINT "cad_communes_snapshot_id_code_insee_key" UNIQUE ("snapshot_id", "code_insee");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_feuille_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.cad_feuille')
    ) THEN
        ALTER TABLE "gold"."cad_feuille" ADD CONSTRAINT "cad_feuille_pkey" PRIMARY KEY ("snapshot_id", "id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_feuille_snapshot_id_source_silver_id_key'
          AND conrelid = pg_catalog.to_regclass('gold.cad_feuille')
    ) THEN
        ALTER TABLE "gold"."cad_feuille" ADD CONSTRAINT "cad_feuille_snapshot_id_source_silver_id_key" UNIQUE ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_cad_feuille_geom_valid'
          AND conrelid = pg_catalog.to_regclass('gold.cad_feuille')
    ) THEN
        ALTER TABLE "gold"."cad_feuille" ADD CONSTRAINT "ck_cad_feuille_geom_valid" CHECK (ST_IsValid(geom) AND NOT ST_IsEmpty(geom));
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_cad_feuille_source_silver_id'
          AND conrelid = pg_catalog.to_regclass('gold.cad_feuille')
    ) THEN
        ALTER TABLE "gold"."cad_feuille" ADD CONSTRAINT "ck_cad_feuille_source_silver_id" CHECK (source_silver_id > 0);
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_cad_feuille_source_row_number'
          AND conrelid = pg_catalog.to_regclass('gold.cad_feuille')
    ) THEN
        ALTER TABLE "gold"."cad_feuille" ADD CONSTRAINT "ck_cad_feuille_source_row_number" CHECK (source_row_number > 0);
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_lieu_dit_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.cad_lieu_dit')
    ) THEN
        ALTER TABLE "gold"."cad_lieu_dit" ADD CONSTRAINT "cad_lieu_dit_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_cad_lieu_dit_geom_valid'
          AND conrelid = pg_catalog.to_regclass('gold.cad_lieu_dit')
    ) THEN
        ALTER TABLE "gold"."cad_lieu_dit" ADD CONSTRAINT "ck_cad_lieu_dit_geom_valid" CHECK (ST_IsValid(geom) AND NOT ST_IsEmpty(geom));
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_cad_lieu_dit_source_silver_id'
          AND conrelid = pg_catalog.to_regclass('gold.cad_lieu_dit')
    ) THEN
        ALTER TABLE "gold"."cad_lieu_dit" ADD CONSTRAINT "ck_cad_lieu_dit_source_silver_id" CHECK (source_silver_id > 0);
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_cad_lieu_dit_source_row_number'
          AND conrelid = pg_catalog.to_regclass('gold.cad_lieu_dit')
    ) THEN
        ALTER TABLE "gold"."cad_lieu_dit" ADD CONSTRAINT "ck_cad_lieu_dit_source_row_number" CHECK (source_row_number > 0);
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_parcelle_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.cad_parcelle')
    ) THEN
        ALTER TABLE "gold"."cad_parcelle" ADD CONSTRAINT "cad_parcelle_pkey" PRIMARY KEY ("snapshot_id", "id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_cad_parcelle_geom_valid'
          AND conrelid = pg_catalog.to_regclass('gold.cad_parcelle')
    ) THEN
        ALTER TABLE "gold"."cad_parcelle" ADD CONSTRAINT "ck_cad_parcelle_geom_valid" CHECK (ST_IsValid(geom) AND NOT ST_IsEmpty(geom));
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_cad_parcelle_contenance'
          AND conrelid = pg_catalog.to_regclass('gold.cad_parcelle')
    ) THEN
        ALTER TABLE "gold"."cad_parcelle" ADD CONSTRAINT "ck_cad_parcelle_contenance" CHECK (contenance IS NULL OR contenance >= 0);
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_cad_parcelle_source_silver_id'
          AND conrelid = pg_catalog.to_regclass('gold.cad_parcelle')
    ) THEN
        ALTER TABLE "gold"."cad_parcelle" ADD CONSTRAINT "ck_cad_parcelle_source_silver_id" CHECK (source_silver_id > 0);
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_cad_parcelle_source_row_number'
          AND conrelid = pg_catalog.to_regclass('gold.cad_parcelle')
    ) THEN
        ALTER TABLE "gold"."cad_parcelle" ADD CONSTRAINT "ck_cad_parcelle_source_row_number" CHECK (source_row_number > 0);
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_prefixe_section_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.cad_prefixe_section')
    ) THEN
        ALTER TABLE "gold"."cad_prefixe_section" ADD CONSTRAINT "cad_prefixe_section_pkey" PRIMARY KEY ("snapshot_id", "id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_cad_prefixe_section_geom_valid'
          AND conrelid = pg_catalog.to_regclass('gold.cad_prefixe_section')
    ) THEN
        ALTER TABLE "gold"."cad_prefixe_section" ADD CONSTRAINT "ck_cad_prefixe_section_geom_valid" CHECK (ST_IsValid(geom) AND NOT ST_IsEmpty(geom));
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_cad_prefixe_section_source_silver_id'
          AND conrelid = pg_catalog.to_regclass('gold.cad_prefixe_section')
    ) THEN
        ALTER TABLE "gold"."cad_prefixe_section" ADD CONSTRAINT "ck_cad_prefixe_section_source_silver_id" CHECK (source_silver_id > 0);
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_cad_prefixe_section_source_row_number'
          AND conrelid = pg_catalog.to_regclass('gold.cad_prefixe_section')
    ) THEN
        ALTER TABLE "gold"."cad_prefixe_section" ADD CONSTRAINT "ck_cad_prefixe_section_source_row_number" CHECK (source_row_number > 0);
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_section_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.cad_section')
    ) THEN
        ALTER TABLE "gold"."cad_section" ADD CONSTRAINT "cad_section_pkey" PRIMARY KEY ("snapshot_id", "id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_cad_section_geom_valid'
          AND conrelid = pg_catalog.to_regclass('gold.cad_section')
    ) THEN
        ALTER TABLE "gold"."cad_section" ADD CONSTRAINT "ck_cad_section_geom_valid" CHECK (ST_IsValid(geom) AND NOT ST_IsEmpty(geom));
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_cad_section_source_silver_id'
          AND conrelid = pg_catalog.to_regclass('gold.cad_section')
    ) THEN
        ALTER TABLE "gold"."cad_section" ADD CONSTRAINT "ck_cad_section_source_silver_id" CHECK (source_silver_id > 0);
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_cad_section_source_row_number'
          AND conrelid = pg_catalog.to_regclass('gold.cad_section')
    ) THEN
        ALTER TABLE "gold"."cad_section" ADD CONSTRAINT "ck_cad_section_source_row_number" CHECK (source_row_number > 0);
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_subdivision_fiscale_pkey'
          AND conrelid = pg_catalog.to_regclass('gold.cad_subdivision_fiscale')
    ) THEN
        ALTER TABLE "gold"."cad_subdivision_fiscale" ADD CONSTRAINT "cad_subdivision_fiscale_pkey" PRIMARY KEY ("snapshot_id", "source_silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_cad_subdivision_fiscale_geom_valid'
          AND conrelid = pg_catalog.to_regclass('gold.cad_subdivision_fiscale')
    ) THEN
        ALTER TABLE "gold"."cad_subdivision_fiscale" ADD CONSTRAINT "ck_cad_subdivision_fiscale_geom_valid" CHECK (ST_IsValid(geom) AND NOT ST_IsEmpty(geom));
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_cad_subdivision_fiscale_source_silver_id'
          AND conrelid = pg_catalog.to_regclass('gold.cad_subdivision_fiscale')
    ) THEN
        ALTER TABLE "gold"."cad_subdivision_fiscale" ADD CONSTRAINT "ck_cad_subdivision_fiscale_source_silver_id" CHECK (source_silver_id > 0);
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_cad_subdivision_fiscale_source_row_number'
          AND conrelid = pg_catalog.to_regclass('gold.cad_subdivision_fiscale')
    ) THEN
        ALTER TABLE "gold"."cad_subdivision_fiscale" ADD CONSTRAINT "ck_cad_subdivision_fiscale_source_row_number" CHECK (source_row_number > 0);
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'acquisition_pkey'
          AND conrelid = pg_catalog.to_regclass('meta.acquisition')
    ) THEN
        ALTER TABLE "meta"."acquisition" ADD CONSTRAINT "acquisition_pkey" PRIMARY KEY ("acquisition_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_acquisition_status'
          AND conrelid = pg_catalog.to_regclass('meta.acquisition')
    ) THEN
        ALTER TABLE "meta"."acquisition" ADD CONSTRAINT "ck_acquisition_status" CHECK (acquisition_status IN ('RUNNING', 'SUCCESS', 'PARTIAL', 'FAILED'));
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'acquisition_dataset_pkey'
          AND conrelid = pg_catalog.to_regclass('meta.acquisition_dataset')
    ) THEN
        ALTER TABLE "meta"."acquisition_dataset" ADD CONSTRAINT "acquisition_dataset_pkey" PRIMARY KEY ("acquisition_dataset_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'uq_acquisition_dataset_scope'
          AND conrelid = pg_catalog.to_regclass('meta.acquisition_dataset')
    ) THEN
        ALTER TABLE "meta"."acquisition_dataset" ADD CONSTRAINT "uq_acquisition_dataset_scope" UNIQUE ("acquisition_id", "resource_name", "country_code", "scope_type", "scope_code");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_acquisition_dataset_attempts'
          AND conrelid = pg_catalog.to_regclass('meta.acquisition_dataset')
    ) THEN
        ALTER TABLE "meta"."acquisition_dataset" ADD CONSTRAINT "ck_acquisition_dataset_attempts" CHECK (attempts >= 0);
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_acquisition_dataset_file_size'
          AND conrelid = pg_catalog.to_regclass('meta.acquisition_dataset')
    ) THEN
        ALTER TABLE "meta"."acquisition_dataset" ADD CONSTRAINT "ck_acquisition_dataset_file_size" CHECK (file_size_bytes IS NULL OR file_size_bytes >= 0);
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_acquisition_dataset_status'
          AND conrelid = pg_catalog.to_regclass('meta.acquisition_dataset')
    ) THEN
        ALTER TABLE "meta"."acquisition_dataset" ADD CONSTRAINT "ck_acquisition_dataset_status" CHECK (acquisition_status IN ('PENDING', 'RUNNING', 'SUCCESS', 'FAILED'));
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'content_object_pkey'
          AND conrelid = pg_catalog.to_regclass('meta.content_object')
    ) THEN
        ALTER TABLE "meta"."content_object" ADD CONSTRAINT "content_object_pkey" PRIMARY KEY ("sha256");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'uq_content_object_storage_path'
          AND conrelid = pg_catalog.to_regclass('meta.content_object')
    ) THEN
        ALTER TABLE "meta"."content_object" ADD CONSTRAINT "uq_content_object_storage_path" UNIQUE ("storage_path");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_content_object_file_size'
          AND conrelid = pg_catalog.to_regclass('meta.content_object')
    ) THEN
        ALTER TABLE "meta"."content_object" ADD CONSTRAINT "ck_content_object_file_size" CHECK (file_size_bytes >= 0);
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_content_object_sha256'
          AND conrelid = pg_catalog.to_regclass('meta.content_object')
    ) THEN
        ALTER TABLE "meta"."content_object" ADD CONSTRAINT "ck_content_object_sha256" CHECK (sha256 ~ '^[0-9a-f]{64}$');
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'dataset_version_pkey'
          AND conrelid = pg_catalog.to_regclass('meta.dataset_version')
    ) THEN
        ALTER TABLE "meta"."dataset_version" ADD CONSTRAINT "dataset_version_pkey" PRIMARY KEY ("dataset_version_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'uq_dataset_logical_version'
          AND conrelid = pg_catalog.to_regclass('meta.dataset_version')
    ) THEN
        ALTER TABLE "meta"."dataset_version" ADD CONSTRAINT "uq_dataset_logical_version" UNIQUE ("source_name", "resource_name", "country_code", "scope_type", "scope_code", "vintage", "file_format", "content_hash");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_dataset_version_file_size'
          AND conrelid = pg_catalog.to_regclass('meta.dataset_version')
    ) THEN
        ALTER TABLE "meta"."dataset_version" ADD CONSTRAINT "ck_dataset_version_file_size" CHECK (file_size_bytes >= 0);
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'gold_snapshot_pkey'
          AND conrelid = pg_catalog.to_regclass('meta.gold_snapshot')
    ) THEN
        ALTER TABLE "meta"."gold_snapshot" ADD CONSTRAINT "gold_snapshot_pkey" PRIMARY KEY ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'uq_gold_snapshot_identity'
          AND conrelid = pg_catalog.to_regclass('meta.gold_snapshot')
    ) THEN
        ALTER TABLE "meta"."gold_snapshot" ADD CONSTRAINT "uq_gold_snapshot_identity" UNIQUE ("snapshot_id", "domain_name", "publication_name", "scope_type", "scope_key");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_gold_snapshot_dates'
          AND conrelid = pg_catalog.to_regclass('meta.gold_snapshot')
    ) THEN
        ALTER TABLE "meta"."gold_snapshot" ADD CONSTRAINT "ck_gold_snapshot_dates" CHECK (completed_at IS NULL OR completed_at >= started_at);
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_gold_snapshot_published_completed'
          AND conrelid = pg_catalog.to_regclass('meta.gold_snapshot')
    ) THEN
        ALTER TABLE "meta"."gold_snapshot" ADD CONSTRAINT "ck_gold_snapshot_published_completed" CHECK (published_at IS NULL OR completed_at IS NOT NULL);
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_gold_snapshot_identity_nonblank'
          AND conrelid = pg_catalog.to_regclass('meta.gold_snapshot')
    ) THEN
        ALTER TABLE "meta"."gold_snapshot" ADD CONSTRAINT "ck_gold_snapshot_identity_nonblank" CHECK (btrim(domain_name) <> '' AND btrim(publication_name) <> '' AND btrim(scope_type) <> '' AND btrim(scope_key) <> '');
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_gold_snapshot_status'
          AND conrelid = pg_catalog.to_regclass('meta.gold_snapshot')
    ) THEN
        ALTER TABLE "meta"."gold_snapshot" ADD CONSTRAINT "ck_gold_snapshot_status" CHECK (status IN ('BUILDING', 'READY', 'ACTIVE', 'RETIRED', 'FAILED'));
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'gold_snapshot_control_pkey'
          AND conrelid = pg_catalog.to_regclass('meta.gold_snapshot_control')
    ) THEN
        ALTER TABLE "meta"."gold_snapshot_control" ADD CONSTRAINT "gold_snapshot_control_pkey" PRIMARY KEY ("domain_name", "publication_name", "scope_type", "scope_key");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'gold_snapshot_object_pkey'
          AND conrelid = pg_catalog.to_regclass('meta.gold_snapshot_object')
    ) THEN
        ALTER TABLE "meta"."gold_snapshot_object" ADD CONSTRAINT "gold_snapshot_object_pkey" PRIMARY KEY ("snapshot_id", "object_name");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_gold_snapshot_object_written'
          AND conrelid = pg_catalog.to_regclass('meta.gold_snapshot_object')
    ) THEN
        ALTER TABLE "meta"."gold_snapshot_object" ADD CONSTRAINT "ck_gold_snapshot_object_written" CHECK (records_written >= 0);
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_gold_snapshot_object_rejected'
          AND conrelid = pg_catalog.to_regclass('meta.gold_snapshot_object')
    ) THEN
        ALTER TABLE "meta"."gold_snapshot_object" ADD CONSTRAINT "ck_gold_snapshot_object_rejected" CHECK (records_rejected >= 0);
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_gold_snapshot_object_repaired'
          AND conrelid = pg_catalog.to_regclass('meta.gold_snapshot_object')
    ) THEN
        ALTER TABLE "meta"."gold_snapshot_object" ADD CONSTRAINT "ck_gold_snapshot_object_repaired" CHECK (records_repaired >= 0);
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'gold_snapshot_source_pkey'
          AND conrelid = pg_catalog.to_regclass('meta.gold_snapshot_source')
    ) THEN
        ALTER TABLE "meta"."gold_snapshot_source" ADD CONSTRAINT "gold_snapshot_source_pkey" PRIMARY KEY ("snapshot_id", "resource_name");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_gold_snapshot_source_records_read'
          AND conrelid = pg_catalog.to_regclass('meta.gold_snapshot_source')
    ) THEN
        ALTER TABLE "meta"."gold_snapshot_source" ADD CONSTRAINT "ck_gold_snapshot_source_records_read" CHECK (records_read >= 0);
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_gold_snapshot_source_records_loaded'
          AND conrelid = pg_catalog.to_regclass('meta.gold_snapshot_source')
    ) THEN
        ALTER TABLE "meta"."gold_snapshot_source" ADD CONSTRAINT "ck_gold_snapshot_source_records_loaded" CHECK (records_loaded >= 0);
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_gold_snapshot_source_content_hash'
          AND conrelid = pg_catalog.to_regclass('meta.gold_snapshot_source')
    ) THEN
        ALTER TABLE "meta"."gold_snapshot_source" ADD CONSTRAINT "ck_gold_snapshot_source_content_hash" CHECK (content_hash ~ '^[0-9a-f]{64}$');
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ingestion_execution_pkey'
          AND conrelid = pg_catalog.to_regclass('meta.ingestion_execution')
    ) THEN
        ALTER TABLE "meta"."ingestion_execution" ADD CONSTRAINT "ingestion_execution_pkey" PRIMARY KEY ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_ingestion_execution_dates'
          AND conrelid = pg_catalog.to_regclass('meta.ingestion_execution')
    ) THEN
        ALTER TABLE "meta"."ingestion_execution" ADD CONSTRAINT "ck_ingestion_execution_dates" CHECK (completed_at IS NULL OR completed_at >= started_at);
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_ingestion_execution_file_size'
          AND conrelid = pg_catalog.to_regclass('meta.ingestion_execution')
    ) THEN
        ALTER TABLE "meta"."ingestion_execution" ADD CONSTRAINT "ck_ingestion_execution_file_size" CHECK (file_size_bytes >= 0);
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_ingestion_execution_records_loaded'
          AND conrelid = pg_catalog.to_regclass('meta.ingestion_execution')
    ) THEN
        ALTER TABLE "meta"."ingestion_execution" ADD CONSTRAINT "ck_ingestion_execution_records_loaded" CHECK (records_loaded >= 0);
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_ingestion_execution_records_read'
          AND conrelid = pg_catalog.to_regclass('meta.ingestion_execution')
    ) THEN
        ALTER TABLE "meta"."ingestion_execution" ADD CONSTRAINT "ck_ingestion_execution_records_read" CHECK (records_read >= 0);
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'ck_ingestion_execution_status'
          AND conrelid = pg_catalog.to_regclass('meta.ingestion_execution')
    ) THEN
        ALTER TABLE "meta"."ingestion_execution" ADD CONSTRAINT "ck_ingestion_execution_status" CHECK (status IN ('RUNNING', 'SUCCESS', 'FAILED'));
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_adresse_ban_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_adresse_ban')
    ) THEN
        ALTER TABLE "silver"."bdt_adresse_ban" ADD CONSTRAINT "bdt_adresse_ban_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_adresse_ban_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_adresse_ban')
    ) THEN
        ALTER TABLE "silver"."bdt_adresse_ban" ADD CONSTRAINT "bdt_adresse_ban_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_adresse_ban_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_adresse_ban')
    ) THEN
        ALTER TABLE "silver"."bdt_adresse_ban" ADD CONSTRAINT "bdt_adresse_ban_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_aerodrome_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_aerodrome')
    ) THEN
        ALTER TABLE "silver"."bdt_aerodrome" ADD CONSTRAINT "bdt_aerodrome_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_aerodrome_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_aerodrome')
    ) THEN
        ALTER TABLE "silver"."bdt_aerodrome" ADD CONSTRAINT "bdt_aerodrome_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_aerodrome_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_aerodrome')
    ) THEN
        ALTER TABLE "silver"."bdt_aerodrome" ADD CONSTRAINT "bdt_aerodrome_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_arrondissement_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_arrondissement')
    ) THEN
        ALTER TABLE "silver"."bdt_arrondissement" ADD CONSTRAINT "bdt_arrondissement_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_arrondissement_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_arrondissement')
    ) THEN
        ALTER TABLE "silver"."bdt_arrondissement" ADD CONSTRAINT "bdt_arrondissement_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_arrondissement_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_arrondissement')
    ) THEN
        ALTER TABLE "silver"."bdt_arrondissement" ADD CONSTRAINT "bdt_arrondissement_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_bassin_versant_topographique_execution_id_source_a514793d77'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_bassin_versant_topographique')
    ) THEN
        ALTER TABLE "silver"."bdt_bassin_versant_topographique" ADD CONSTRAINT "bdt_bassin_versant_topographique_execution_id_source_a514793d77" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_bassin_versant_topographique_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_bassin_versant_topographique')
    ) THEN
        ALTER TABLE "silver"."bdt_bassin_versant_topographique" ADD CONSTRAINT "bdt_bassin_versant_topographique_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_bassin_versant_topographique_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_bassin_versant_topographique')
    ) THEN
        ALTER TABLE "silver"."bdt_bassin_versant_topographique" ADD CONSTRAINT "bdt_bassin_versant_topographique_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_batiment_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_batiment')
    ) THEN
        ALTER TABLE "silver"."bdt_batiment" ADD CONSTRAINT "bdt_batiment_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_batiment_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_batiment')
    ) THEN
        ALTER TABLE "silver"."bdt_batiment" ADD CONSTRAINT "bdt_batiment_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_batiment_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_batiment')
    ) THEN
        ALTER TABLE "silver"."bdt_batiment" ADD CONSTRAINT "bdt_batiment_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_batiment_rnb_lien_bdtopo_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_batiment_rnb_lien_bdtopo')
    ) THEN
        ALTER TABLE "silver"."bdt_batiment_rnb_lien_bdtopo" ADD CONSTRAINT "bdt_batiment_rnb_lien_bdtopo_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_batiment_rnb_lien_bdtopo_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_batiment_rnb_lien_bdtopo')
    ) THEN
        ALTER TABLE "silver"."bdt_batiment_rnb_lien_bdtopo" ADD CONSTRAINT "bdt_batiment_rnb_lien_bdtopo_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_batiment_rnb_lien_bdtopo_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_batiment_rnb_lien_bdtopo')
    ) THEN
        ALTER TABLE "silver"."bdt_batiment_rnb_lien_bdtopo" ADD CONSTRAINT "bdt_batiment_rnb_lien_bdtopo_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_canalisation_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_canalisation')
    ) THEN
        ALTER TABLE "silver"."bdt_canalisation" ADD CONSTRAINT "bdt_canalisation_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_canalisation_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_canalisation')
    ) THEN
        ALTER TABLE "silver"."bdt_canalisation" ADD CONSTRAINT "bdt_canalisation_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_canalisation_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_canalisation')
    ) THEN
        ALTER TABLE "silver"."bdt_canalisation" ADD CONSTRAINT "bdt_canalisation_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_canton_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_canton')
    ) THEN
        ALTER TABLE "silver"."bdt_canton" ADD CONSTRAINT "bdt_canton_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_canton_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_canton')
    ) THEN
        ALTER TABLE "silver"."bdt_canton" ADD CONSTRAINT "bdt_canton_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_canton_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_canton')
    ) THEN
        ALTER TABLE "silver"."bdt_canton" ADD CONSTRAINT "bdt_canton_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_cimetiere_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_cimetiere')
    ) THEN
        ALTER TABLE "silver"."bdt_cimetiere" ADD CONSTRAINT "bdt_cimetiere_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_cimetiere_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_cimetiere')
    ) THEN
        ALTER TABLE "silver"."bdt_cimetiere" ADD CONSTRAINT "bdt_cimetiere_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_cimetiere_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_cimetiere')
    ) THEN
        ALTER TABLE "silver"."bdt_cimetiere" ADD CONSTRAINT "bdt_cimetiere_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_collectivite_territoriale_execution_id_source_ro_9f7883533a'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_collectivite_territoriale')
    ) THEN
        ALTER TABLE "silver"."bdt_collectivite_territoriale" ADD CONSTRAINT "bdt_collectivite_territoriale_execution_id_source_ro_9f7883533a" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_collectivite_territoriale_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_collectivite_territoriale')
    ) THEN
        ALTER TABLE "silver"."bdt_collectivite_territoriale" ADD CONSTRAINT "bdt_collectivite_territoriale_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_collectivite_territoriale_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_collectivite_territoriale')
    ) THEN
        ALTER TABLE "silver"."bdt_collectivite_territoriale" ADD CONSTRAINT "bdt_collectivite_territoriale_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_commune_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_commune')
    ) THEN
        ALTER TABLE "silver"."bdt_commune" ADD CONSTRAINT "bdt_commune_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_commune_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_commune')
    ) THEN
        ALTER TABLE "silver"."bdt_commune" ADD CONSTRAINT "bdt_commune_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_commune_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_commune')
    ) THEN
        ALTER TABLE "silver"."bdt_commune" ADD CONSTRAINT "bdt_commune_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_commune_associee_ou_deleguee_execution_id_source_3404179fde'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_commune_associee_ou_deleguee')
    ) THEN
        ALTER TABLE "silver"."bdt_commune_associee_ou_deleguee" ADD CONSTRAINT "bdt_commune_associee_ou_deleguee_execution_id_source_3404179fde" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_commune_associee_ou_deleguee_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_commune_associee_ou_deleguee')
    ) THEN
        ALTER TABLE "silver"."bdt_commune_associee_ou_deleguee" ADD CONSTRAINT "bdt_commune_associee_ou_deleguee_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_commune_associee_ou_deleguee_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_commune_associee_ou_deleguee')
    ) THEN
        ALTER TABLE "silver"."bdt_commune_associee_ou_deleguee" ADD CONSTRAINT "bdt_commune_associee_ou_deleguee_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_construction_lineaire_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_construction_lineaire')
    ) THEN
        ALTER TABLE "silver"."bdt_construction_lineaire" ADD CONSTRAINT "bdt_construction_lineaire_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_construction_lineaire_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_construction_lineaire')
    ) THEN
        ALTER TABLE "silver"."bdt_construction_lineaire" ADD CONSTRAINT "bdt_construction_lineaire_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_construction_lineaire_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_construction_lineaire')
    ) THEN
        ALTER TABLE "silver"."bdt_construction_lineaire" ADD CONSTRAINT "bdt_construction_lineaire_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_construction_ponctuelle_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_construction_ponctuelle')
    ) THEN
        ALTER TABLE "silver"."bdt_construction_ponctuelle" ADD CONSTRAINT "bdt_construction_ponctuelle_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_construction_ponctuelle_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_construction_ponctuelle')
    ) THEN
        ALTER TABLE "silver"."bdt_construction_ponctuelle" ADD CONSTRAINT "bdt_construction_ponctuelle_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_construction_ponctuelle_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_construction_ponctuelle')
    ) THEN
        ALTER TABLE "silver"."bdt_construction_ponctuelle" ADD CONSTRAINT "bdt_construction_ponctuelle_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_construction_surfacique_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_construction_surfacique')
    ) THEN
        ALTER TABLE "silver"."bdt_construction_surfacique" ADD CONSTRAINT "bdt_construction_surfacique_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_construction_surfacique_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_construction_surfacique')
    ) THEN
        ALTER TABLE "silver"."bdt_construction_surfacique" ADD CONSTRAINT "bdt_construction_surfacique_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_construction_surfacique_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_construction_surfacique')
    ) THEN
        ALTER TABLE "silver"."bdt_construction_surfacique" ADD CONSTRAINT "bdt_construction_surfacique_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_cours_d_eau_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_cours_d_eau')
    ) THEN
        ALTER TABLE "silver"."bdt_cours_d_eau" ADD CONSTRAINT "bdt_cours_d_eau_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_cours_d_eau_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_cours_d_eau')
    ) THEN
        ALTER TABLE "silver"."bdt_cours_d_eau" ADD CONSTRAINT "bdt_cours_d_eau_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_cours_d_eau_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_cours_d_eau')
    ) THEN
        ALTER TABLE "silver"."bdt_cours_d_eau" ADD CONSTRAINT "bdt_cours_d_eau_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_departement_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_departement')
    ) THEN
        ALTER TABLE "silver"."bdt_departement" ADD CONSTRAINT "bdt_departement_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_departement_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_departement')
    ) THEN
        ALTER TABLE "silver"."bdt_departement" ADD CONSTRAINT "bdt_departement_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_departement_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_departement')
    ) THEN
        ALTER TABLE "silver"."bdt_departement" ADD CONSTRAINT "bdt_departement_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_detail_hydrographique_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_detail_hydrographique')
    ) THEN
        ALTER TABLE "silver"."bdt_detail_hydrographique" ADD CONSTRAINT "bdt_detail_hydrographique_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_detail_hydrographique_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_detail_hydrographique')
    ) THEN
        ALTER TABLE "silver"."bdt_detail_hydrographique" ADD CONSTRAINT "bdt_detail_hydrographique_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_detail_hydrographique_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_detail_hydrographique')
    ) THEN
        ALTER TABLE "silver"."bdt_detail_hydrographique" ADD CONSTRAINT "bdt_detail_hydrographique_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_detail_orographique_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_detail_orographique')
    ) THEN
        ALTER TABLE "silver"."bdt_detail_orographique" ADD CONSTRAINT "bdt_detail_orographique_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_detail_orographique_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_detail_orographique')
    ) THEN
        ALTER TABLE "silver"."bdt_detail_orographique" ADD CONSTRAINT "bdt_detail_orographique_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_detail_orographique_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_detail_orographique')
    ) THEN
        ALTER TABLE "silver"."bdt_detail_orographique" ADD CONSTRAINT "bdt_detail_orographique_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_epci_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_epci')
    ) THEN
        ALTER TABLE "silver"."bdt_epci" ADD CONSTRAINT "bdt_epci_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_epci_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_epci')
    ) THEN
        ALTER TABLE "silver"."bdt_epci" ADD CONSTRAINT "bdt_epci_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_epci_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_epci')
    ) THEN
        ALTER TABLE "silver"."bdt_epci" ADD CONSTRAINT "bdt_epci_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_equipement_de_transport_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_equipement_de_transport')
    ) THEN
        ALTER TABLE "silver"."bdt_equipement_de_transport" ADD CONSTRAINT "bdt_equipement_de_transport_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_equipement_de_transport_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_equipement_de_transport')
    ) THEN
        ALTER TABLE "silver"."bdt_equipement_de_transport" ADD CONSTRAINT "bdt_equipement_de_transport_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_equipement_de_transport_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_equipement_de_transport')
    ) THEN
        ALTER TABLE "silver"."bdt_equipement_de_transport" ADD CONSTRAINT "bdt_equipement_de_transport_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_erp_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_erp')
    ) THEN
        ALTER TABLE "silver"."bdt_erp" ADD CONSTRAINT "bdt_erp_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_erp_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_erp')
    ) THEN
        ALTER TABLE "silver"."bdt_erp" ADD CONSTRAINT "bdt_erp_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_erp_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_erp')
    ) THEN
        ALTER TABLE "silver"."bdt_erp" ADD CONSTRAINT "bdt_erp_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_foret_publique_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_foret_publique')
    ) THEN
        ALTER TABLE "silver"."bdt_foret_publique" ADD CONSTRAINT "bdt_foret_publique_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_foret_publique_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_foret_publique')
    ) THEN
        ALTER TABLE "silver"."bdt_foret_publique" ADD CONSTRAINT "bdt_foret_publique_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_foret_publique_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_foret_publique')
    ) THEN
        ALTER TABLE "silver"."bdt_foret_publique" ADD CONSTRAINT "bdt_foret_publique_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_haie_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_haie')
    ) THEN
        ALTER TABLE "silver"."bdt_haie" ADD CONSTRAINT "bdt_haie_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_haie_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_haie')
    ) THEN
        ALTER TABLE "silver"."bdt_haie" ADD CONSTRAINT "bdt_haie_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_haie_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_haie')
    ) THEN
        ALTER TABLE "silver"."bdt_haie" ADD CONSTRAINT "bdt_haie_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_itineraire_autre_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_itineraire_autre')
    ) THEN
        ALTER TABLE "silver"."bdt_itineraire_autre" ADD CONSTRAINT "bdt_itineraire_autre_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_itineraire_autre_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_itineraire_autre')
    ) THEN
        ALTER TABLE "silver"."bdt_itineraire_autre" ADD CONSTRAINT "bdt_itineraire_autre_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_itineraire_autre_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_itineraire_autre')
    ) THEN
        ALTER TABLE "silver"."bdt_itineraire_autre" ADD CONSTRAINT "bdt_itineraire_autre_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_lien_adresse_vers_bdtopo_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_lien_adresse_vers_bdtopo')
    ) THEN
        ALTER TABLE "silver"."bdt_lien_adresse_vers_bdtopo" ADD CONSTRAINT "bdt_lien_adresse_vers_bdtopo_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_lien_adresse_vers_bdtopo_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_lien_adresse_vers_bdtopo')
    ) THEN
        ALTER TABLE "silver"."bdt_lien_adresse_vers_bdtopo" ADD CONSTRAINT "bdt_lien_adresse_vers_bdtopo_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_lien_adresse_vers_bdtopo_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_lien_adresse_vers_bdtopo')
    ) THEN
        ALTER TABLE "silver"."bdt_lien_adresse_vers_bdtopo" ADD CONSTRAINT "bdt_lien_adresse_vers_bdtopo_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_lieu_dit_non_habite_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_lieu_dit_non_habite')
    ) THEN
        ALTER TABLE "silver"."bdt_lieu_dit_non_habite" ADD CONSTRAINT "bdt_lieu_dit_non_habite_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_lieu_dit_non_habite_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_lieu_dit_non_habite')
    ) THEN
        ALTER TABLE "silver"."bdt_lieu_dit_non_habite" ADD CONSTRAINT "bdt_lieu_dit_non_habite_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_lieu_dit_non_habite_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_lieu_dit_non_habite')
    ) THEN
        ALTER TABLE "silver"."bdt_lieu_dit_non_habite" ADD CONSTRAINT "bdt_lieu_dit_non_habite_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_ligne_electrique_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_ligne_electrique')
    ) THEN
        ALTER TABLE "silver"."bdt_ligne_electrique" ADD CONSTRAINT "bdt_ligne_electrique_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_ligne_electrique_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_ligne_electrique')
    ) THEN
        ALTER TABLE "silver"."bdt_ligne_electrique" ADD CONSTRAINT "bdt_ligne_electrique_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_ligne_electrique_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_ligne_electrique')
    ) THEN
        ALTER TABLE "silver"."bdt_ligne_electrique" ADD CONSTRAINT "bdt_ligne_electrique_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_ligne_orographique_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_ligne_orographique')
    ) THEN
        ALTER TABLE "silver"."bdt_ligne_orographique" ADD CONSTRAINT "bdt_ligne_orographique_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_ligne_orographique_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_ligne_orographique')
    ) THEN
        ALTER TABLE "silver"."bdt_ligne_orographique" ADD CONSTRAINT "bdt_ligne_orographique_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_ligne_orographique_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_ligne_orographique')
    ) THEN
        ALTER TABLE "silver"."bdt_ligne_orographique" ADD CONSTRAINT "bdt_ligne_orographique_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_limite_terre_mer_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_limite_terre_mer')
    ) THEN
        ALTER TABLE "silver"."bdt_limite_terre_mer" ADD CONSTRAINT "bdt_limite_terre_mer_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_limite_terre_mer_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_limite_terre_mer')
    ) THEN
        ALTER TABLE "silver"."bdt_limite_terre_mer" ADD CONSTRAINT "bdt_limite_terre_mer_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_limite_terre_mer_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_limite_terre_mer')
    ) THEN
        ALTER TABLE "silver"."bdt_limite_terre_mer" ADD CONSTRAINT "bdt_limite_terre_mer_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_noeud_hydrographique_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_noeud_hydrographique')
    ) THEN
        ALTER TABLE "silver"."bdt_noeud_hydrographique" ADD CONSTRAINT "bdt_noeud_hydrographique_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_noeud_hydrographique_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_noeud_hydrographique')
    ) THEN
        ALTER TABLE "silver"."bdt_noeud_hydrographique" ADD CONSTRAINT "bdt_noeud_hydrographique_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_noeud_hydrographique_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_noeud_hydrographique')
    ) THEN
        ALTER TABLE "silver"."bdt_noeud_hydrographique" ADD CONSTRAINT "bdt_noeud_hydrographique_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_non_communication_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_non_communication')
    ) THEN
        ALTER TABLE "silver"."bdt_non_communication" ADD CONSTRAINT "bdt_non_communication_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_non_communication_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_non_communication')
    ) THEN
        ALTER TABLE "silver"."bdt_non_communication" ADD CONSTRAINT "bdt_non_communication_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_non_communication_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_non_communication')
    ) THEN
        ALTER TABLE "silver"."bdt_non_communication" ADD CONSTRAINT "bdt_non_communication_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_parc_ou_reserve_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_parc_ou_reserve')
    ) THEN
        ALTER TABLE "silver"."bdt_parc_ou_reserve" ADD CONSTRAINT "bdt_parc_ou_reserve_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_parc_ou_reserve_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_parc_ou_reserve')
    ) THEN
        ALTER TABLE "silver"."bdt_parc_ou_reserve" ADD CONSTRAINT "bdt_parc_ou_reserve_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_parc_ou_reserve_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_parc_ou_reserve')
    ) THEN
        ALTER TABLE "silver"."bdt_parc_ou_reserve" ADD CONSTRAINT "bdt_parc_ou_reserve_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_piste_d_aerodrome_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_piste_d_aerodrome')
    ) THEN
        ALTER TABLE "silver"."bdt_piste_d_aerodrome" ADD CONSTRAINT "bdt_piste_d_aerodrome_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_piste_d_aerodrome_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_piste_d_aerodrome')
    ) THEN
        ALTER TABLE "silver"."bdt_piste_d_aerodrome" ADD CONSTRAINT "bdt_piste_d_aerodrome_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_piste_d_aerodrome_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_piste_d_aerodrome')
    ) THEN
        ALTER TABLE "silver"."bdt_piste_d_aerodrome" ADD CONSTRAINT "bdt_piste_d_aerodrome_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_plan_d_eau_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_plan_d_eau')
    ) THEN
        ALTER TABLE "silver"."bdt_plan_d_eau" ADD CONSTRAINT "bdt_plan_d_eau_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_plan_d_eau_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_plan_d_eau')
    ) THEN
        ALTER TABLE "silver"."bdt_plan_d_eau" ADD CONSTRAINT "bdt_plan_d_eau_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_plan_d_eau_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_plan_d_eau')
    ) THEN
        ALTER TABLE "silver"."bdt_plan_d_eau" ADD CONSTRAINT "bdt_plan_d_eau_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_point_de_repere_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_point_de_repere')
    ) THEN
        ALTER TABLE "silver"."bdt_point_de_repere" ADD CONSTRAINT "bdt_point_de_repere_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_point_de_repere_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_point_de_repere')
    ) THEN
        ALTER TABLE "silver"."bdt_point_de_repere" ADD CONSTRAINT "bdt_point_de_repere_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_point_de_repere_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_point_de_repere')
    ) THEN
        ALTER TABLE "silver"."bdt_point_de_repere" ADD CONSTRAINT "bdt_point_de_repere_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_point_du_reseau_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_point_du_reseau')
    ) THEN
        ALTER TABLE "silver"."bdt_point_du_reseau" ADD CONSTRAINT "bdt_point_du_reseau_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_point_du_reseau_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_point_du_reseau')
    ) THEN
        ALTER TABLE "silver"."bdt_point_du_reseau" ADD CONSTRAINT "bdt_point_du_reseau_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_point_du_reseau_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_point_du_reseau')
    ) THEN
        ALTER TABLE "silver"."bdt_point_du_reseau" ADD CONSTRAINT "bdt_point_du_reseau_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_poste_de_transformation_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_poste_de_transformation')
    ) THEN
        ALTER TABLE "silver"."bdt_poste_de_transformation" ADD CONSTRAINT "bdt_poste_de_transformation_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_poste_de_transformation_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_poste_de_transformation')
    ) THEN
        ALTER TABLE "silver"."bdt_poste_de_transformation" ADD CONSTRAINT "bdt_poste_de_transformation_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_poste_de_transformation_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_poste_de_transformation')
    ) THEN
        ALTER TABLE "silver"."bdt_poste_de_transformation" ADD CONSTRAINT "bdt_poste_de_transformation_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_pylone_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_pylone')
    ) THEN
        ALTER TABLE "silver"."bdt_pylone" ADD CONSTRAINT "bdt_pylone_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_pylone_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_pylone')
    ) THEN
        ALTER TABLE "silver"."bdt_pylone" ADD CONSTRAINT "bdt_pylone_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_pylone_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_pylone')
    ) THEN
        ALTER TABLE "silver"."bdt_pylone" ADD CONSTRAINT "bdt_pylone_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_region_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_region')
    ) THEN
        ALTER TABLE "silver"."bdt_region" ADD CONSTRAINT "bdt_region_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_region_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_region')
    ) THEN
        ALTER TABLE "silver"."bdt_region" ADD CONSTRAINT "bdt_region_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_region_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_region')
    ) THEN
        ALTER TABLE "silver"."bdt_region" ADD CONSTRAINT "bdt_region_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_reservoir_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_reservoir')
    ) THEN
        ALTER TABLE "silver"."bdt_reservoir" ADD CONSTRAINT "bdt_reservoir_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_reservoir_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_reservoir')
    ) THEN
        ALTER TABLE "silver"."bdt_reservoir" ADD CONSTRAINT "bdt_reservoir_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_reservoir_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_reservoir')
    ) THEN
        ALTER TABLE "silver"."bdt_reservoir" ADD CONSTRAINT "bdt_reservoir_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_route_numerotee_ou_nommee_execution_id_source_ro_a4179b9312'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_route_numerotee_ou_nommee')
    ) THEN
        ALTER TABLE "silver"."bdt_route_numerotee_ou_nommee" ADD CONSTRAINT "bdt_route_numerotee_ou_nommee_execution_id_source_ro_a4179b9312" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_route_numerotee_ou_nommee_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_route_numerotee_ou_nommee')
    ) THEN
        ALTER TABLE "silver"."bdt_route_numerotee_ou_nommee" ADD CONSTRAINT "bdt_route_numerotee_ou_nommee_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_route_numerotee_ou_nommee_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_route_numerotee_ou_nommee')
    ) THEN
        ALTER TABLE "silver"."bdt_route_numerotee_ou_nommee" ADD CONSTRAINT "bdt_route_numerotee_ou_nommee_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_section_de_points_de_repere_execution_id_source__0e845884d5'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_section_de_points_de_repere')
    ) THEN
        ALTER TABLE "silver"."bdt_section_de_points_de_repere" ADD CONSTRAINT "bdt_section_de_points_de_repere_execution_id_source__0e845884d5" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_section_de_points_de_repere_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_section_de_points_de_repere')
    ) THEN
        ALTER TABLE "silver"."bdt_section_de_points_de_repere" ADD CONSTRAINT "bdt_section_de_points_de_repere_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_section_de_points_de_repere_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_section_de_points_de_repere')
    ) THEN
        ALTER TABLE "silver"."bdt_section_de_points_de_repere" ADD CONSTRAINT "bdt_section_de_points_de_repere_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_surface_hydrographique_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_surface_hydrographique')
    ) THEN
        ALTER TABLE "silver"."bdt_surface_hydrographique" ADD CONSTRAINT "bdt_surface_hydrographique_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_surface_hydrographique_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_surface_hydrographique')
    ) THEN
        ALTER TABLE "silver"."bdt_surface_hydrographique" ADD CONSTRAINT "bdt_surface_hydrographique_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_surface_hydrographique_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_surface_hydrographique')
    ) THEN
        ALTER TABLE "silver"."bdt_surface_hydrographique" ADD CONSTRAINT "bdt_surface_hydrographique_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_terrain_de_sport_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_terrain_de_sport')
    ) THEN
        ALTER TABLE "silver"."bdt_terrain_de_sport" ADD CONSTRAINT "bdt_terrain_de_sport_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_terrain_de_sport_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_terrain_de_sport')
    ) THEN
        ALTER TABLE "silver"."bdt_terrain_de_sport" ADD CONSTRAINT "bdt_terrain_de_sport_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_terrain_de_sport_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_terrain_de_sport')
    ) THEN
        ALTER TABLE "silver"."bdt_terrain_de_sport" ADD CONSTRAINT "bdt_terrain_de_sport_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_toponymie_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_toponymie')
    ) THEN
        ALTER TABLE "silver"."bdt_toponymie" ADD CONSTRAINT "bdt_toponymie_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_toponymie_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_toponymie')
    ) THEN
        ALTER TABLE "silver"."bdt_toponymie" ADD CONSTRAINT "bdt_toponymie_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_toponymie_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_toponymie')
    ) THEN
        ALTER TABLE "silver"."bdt_toponymie" ADD CONSTRAINT "bdt_toponymie_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_transport_par_cable_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_transport_par_cable')
    ) THEN
        ALTER TABLE "silver"."bdt_transport_par_cable" ADD CONSTRAINT "bdt_transport_par_cable_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_transport_par_cable_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_transport_par_cable')
    ) THEN
        ALTER TABLE "silver"."bdt_transport_par_cable" ADD CONSTRAINT "bdt_transport_par_cable_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_transport_par_cable_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_transport_par_cable')
    ) THEN
        ALTER TABLE "silver"."bdt_transport_par_cable" ADD CONSTRAINT "bdt_transport_par_cable_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_troncon_de_route_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_troncon_de_route')
    ) THEN
        ALTER TABLE "silver"."bdt_troncon_de_route" ADD CONSTRAINT "bdt_troncon_de_route_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_troncon_de_route_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_troncon_de_route')
    ) THEN
        ALTER TABLE "silver"."bdt_troncon_de_route" ADD CONSTRAINT "bdt_troncon_de_route_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_troncon_de_route_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_troncon_de_route')
    ) THEN
        ALTER TABLE "silver"."bdt_troncon_de_route" ADD CONSTRAINT "bdt_troncon_de_route_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_troncon_de_voie_ferree_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_troncon_de_voie_ferree')
    ) THEN
        ALTER TABLE "silver"."bdt_troncon_de_voie_ferree" ADD CONSTRAINT "bdt_troncon_de_voie_ferree_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_troncon_de_voie_ferree_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_troncon_de_voie_ferree')
    ) THEN
        ALTER TABLE "silver"."bdt_troncon_de_voie_ferree" ADD CONSTRAINT "bdt_troncon_de_voie_ferree_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_troncon_de_voie_ferree_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_troncon_de_voie_ferree')
    ) THEN
        ALTER TABLE "silver"."bdt_troncon_de_voie_ferree" ADD CONSTRAINT "bdt_troncon_de_voie_ferree_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_troncon_hydrographique_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_troncon_hydrographique')
    ) THEN
        ALTER TABLE "silver"."bdt_troncon_hydrographique" ADD CONSTRAINT "bdt_troncon_hydrographique_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_troncon_hydrographique_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_troncon_hydrographique')
    ) THEN
        ALTER TABLE "silver"."bdt_troncon_hydrographique" ADD CONSTRAINT "bdt_troncon_hydrographique_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_troncon_hydrographique_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_troncon_hydrographique')
    ) THEN
        ALTER TABLE "silver"."bdt_troncon_hydrographique" ADD CONSTRAINT "bdt_troncon_hydrographique_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_voie_ferree_nommee_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_voie_ferree_nommee')
    ) THEN
        ALTER TABLE "silver"."bdt_voie_ferree_nommee" ADD CONSTRAINT "bdt_voie_ferree_nommee_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_voie_ferree_nommee_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_voie_ferree_nommee')
    ) THEN
        ALTER TABLE "silver"."bdt_voie_ferree_nommee" ADD CONSTRAINT "bdt_voie_ferree_nommee_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_voie_ferree_nommee_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_voie_ferree_nommee')
    ) THEN
        ALTER TABLE "silver"."bdt_voie_ferree_nommee" ADD CONSTRAINT "bdt_voie_ferree_nommee_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_voie_nommee_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_voie_nommee')
    ) THEN
        ALTER TABLE "silver"."bdt_voie_nommee" ADD CONSTRAINT "bdt_voie_nommee_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_voie_nommee_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_voie_nommee')
    ) THEN
        ALTER TABLE "silver"."bdt_voie_nommee" ADD CONSTRAINT "bdt_voie_nommee_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_voie_nommee_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_voie_nommee')
    ) THEN
        ALTER TABLE "silver"."bdt_voie_nommee" ADD CONSTRAINT "bdt_voie_nommee_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_zone_d_activite_ou_d_interet_execution_id_source_a84a94cb26'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_zone_d_activite_ou_d_interet')
    ) THEN
        ALTER TABLE "silver"."bdt_zone_d_activite_ou_d_interet" ADD CONSTRAINT "bdt_zone_d_activite_ou_d_interet_execution_id_source_a84a94cb26" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_zone_d_activite_ou_d_interet_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_zone_d_activite_ou_d_interet')
    ) THEN
        ALTER TABLE "silver"."bdt_zone_d_activite_ou_d_interet" ADD CONSTRAINT "bdt_zone_d_activite_ou_d_interet_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_zone_d_activite_ou_d_interet_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_zone_d_activite_ou_d_interet')
    ) THEN
        ALTER TABLE "silver"."bdt_zone_d_activite_ou_d_interet" ADD CONSTRAINT "bdt_zone_d_activite_ou_d_interet_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_zone_d_estran_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_zone_d_estran')
    ) THEN
        ALTER TABLE "silver"."bdt_zone_d_estran" ADD CONSTRAINT "bdt_zone_d_estran_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_zone_d_estran_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_zone_d_estran')
    ) THEN
        ALTER TABLE "silver"."bdt_zone_d_estran" ADD CONSTRAINT "bdt_zone_d_estran_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_zone_d_estran_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_zone_d_estran')
    ) THEN
        ALTER TABLE "silver"."bdt_zone_d_estran" ADD CONSTRAINT "bdt_zone_d_estran_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_zone_d_habitation_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_zone_d_habitation')
    ) THEN
        ALTER TABLE "silver"."bdt_zone_d_habitation" ADD CONSTRAINT "bdt_zone_d_habitation_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_zone_d_habitation_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_zone_d_habitation')
    ) THEN
        ALTER TABLE "silver"."bdt_zone_d_habitation" ADD CONSTRAINT "bdt_zone_d_habitation_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_zone_d_habitation_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_zone_d_habitation')
    ) THEN
        ALTER TABLE "silver"."bdt_zone_d_habitation" ADD CONSTRAINT "bdt_zone_d_habitation_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_zone_de_vegetation_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_zone_de_vegetation')
    ) THEN
        ALTER TABLE "silver"."bdt_zone_de_vegetation" ADD CONSTRAINT "bdt_zone_de_vegetation_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_zone_de_vegetation_execution_id_source_fid_key'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_zone_de_vegetation')
    ) THEN
        ALTER TABLE "silver"."bdt_zone_de_vegetation" ADD CONSTRAINT "bdt_zone_de_vegetation_execution_id_source_fid_key" UNIQUE ("execution_id", "source_fid");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_zone_de_vegetation_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_zone_de_vegetation')
    ) THEN
        ALTER TABLE "silver"."bdt_zone_de_vegetation" ADD CONSTRAINT "bdt_zone_de_vegetation_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_batiments_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.cad_batiments')
    ) THEN
        ALTER TABLE "silver"."cad_batiments" ADD CONSTRAINT "cad_batiments_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_batiments_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.cad_batiments')
    ) THEN
        ALTER TABLE "silver"."cad_batiments" ADD CONSTRAINT "cad_batiments_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_communes_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.cad_communes')
    ) THEN
        ALTER TABLE "silver"."cad_communes" ADD CONSTRAINT "cad_communes_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_communes_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.cad_communes')
    ) THEN
        ALTER TABLE "silver"."cad_communes" ADD CONSTRAINT "cad_communes_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_feuilles_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.cad_feuilles')
    ) THEN
        ALTER TABLE "silver"."cad_feuilles" ADD CONSTRAINT "cad_feuilles_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_feuilles_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.cad_feuilles')
    ) THEN
        ALTER TABLE "silver"."cad_feuilles" ADD CONSTRAINT "cad_feuilles_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_lieux_dits_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.cad_lieux_dits')
    ) THEN
        ALTER TABLE "silver"."cad_lieux_dits" ADD CONSTRAINT "cad_lieux_dits_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_lieux_dits_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.cad_lieux_dits')
    ) THEN
        ALTER TABLE "silver"."cad_lieux_dits" ADD CONSTRAINT "cad_lieux_dits_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_parcelles_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.cad_parcelles')
    ) THEN
        ALTER TABLE "silver"."cad_parcelles" ADD CONSTRAINT "cad_parcelles_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_parcelles_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.cad_parcelles')
    ) THEN
        ALTER TABLE "silver"."cad_parcelles" ADD CONSTRAINT "cad_parcelles_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_prefixes_sections_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.cad_prefixes_sections')
    ) THEN
        ALTER TABLE "silver"."cad_prefixes_sections" ADD CONSTRAINT "cad_prefixes_sections_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_prefixes_sections_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.cad_prefixes_sections')
    ) THEN
        ALTER TABLE "silver"."cad_prefixes_sections" ADD CONSTRAINT "cad_prefixes_sections_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_sections_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.cad_sections')
    ) THEN
        ALTER TABLE "silver"."cad_sections" ADD CONSTRAINT "cad_sections_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_sections_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.cad_sections')
    ) THEN
        ALTER TABLE "silver"."cad_sections" ADD CONSTRAINT "cad_sections_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_subdivisions_fiscales_execution_id_source_row_number_key'
          AND conrelid = pg_catalog.to_regclass('silver.cad_subdivisions_fiscales')
    ) THEN
        ALTER TABLE "silver"."cad_subdivisions_fiscales" ADD CONSTRAINT "cad_subdivisions_fiscales_execution_id_source_row_number_key" UNIQUE ("execution_id", "source_row_number");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_subdivisions_fiscales_pkey'
          AND conrelid = pg_catalog.to_regclass('silver.cad_subdivisions_fiscales')
    ) THEN
        ALTER TABLE "silver"."cad_subdivisions_fiscales" ADD CONSTRAINT "cad_subdivisions_fiscales_pkey" PRIMARY KEY ("silver_id");
    END IF;
END;
$ddl$;
COMMIT;
