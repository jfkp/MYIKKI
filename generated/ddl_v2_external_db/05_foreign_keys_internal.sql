-- Clés étrangères internes — ajout non destructif
-- Généré automatiquement. Revue requise avant exécution.
-- Le script doit être exécuté sur la base cible configurée.

BEGIN;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_adresse_ban_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_adresse_ban')
    ) THEN
        ALTER TABLE "gold"."bdt_adresse_ban" ADD CONSTRAINT "bdt_adresse_ban_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_aerodrome_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_aerodrome')
    ) THEN
        ALTER TABLE "gold"."bdt_aerodrome" ADD CONSTRAINT "bdt_aerodrome_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_arrondissement_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_arrondissement')
    ) THEN
        ALTER TABLE "gold"."bdt_arrondissement" ADD CONSTRAINT "bdt_arrondissement_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_bassin_versant_topographique_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_bassin_versant_topographique')
    ) THEN
        ALTER TABLE "gold"."bdt_bassin_versant_topographique" ADD CONSTRAINT "bdt_bassin_versant_topographique_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_batiment_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_batiment')
    ) THEN
        ALTER TABLE "gold"."bdt_batiment" ADD CONSTRAINT "bdt_batiment_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_batiment_rnb_lien_bdtopo_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_batiment_rnb_lien_bdtopo')
    ) THEN
        ALTER TABLE "gold"."bdt_batiment_rnb_lien_bdtopo" ADD CONSTRAINT "bdt_batiment_rnb_lien_bdtopo_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_canalisation_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_canalisation')
    ) THEN
        ALTER TABLE "gold"."bdt_canalisation" ADD CONSTRAINT "bdt_canalisation_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_canton_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_canton')
    ) THEN
        ALTER TABLE "gold"."bdt_canton" ADD CONSTRAINT "bdt_canton_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_cimetiere_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_cimetiere')
    ) THEN
        ALTER TABLE "gold"."bdt_cimetiere" ADD CONSTRAINT "bdt_cimetiere_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_collectivite_territoriale_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_collectivite_territoriale')
    ) THEN
        ALTER TABLE "gold"."bdt_collectivite_territoriale" ADD CONSTRAINT "bdt_collectivite_territoriale_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_commune_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_commune')
    ) THEN
        ALTER TABLE "gold"."bdt_commune" ADD CONSTRAINT "bdt_commune_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_commune_associee_ou_deleguee_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_commune_associee_ou_deleguee')
    ) THEN
        ALTER TABLE "gold"."bdt_commune_associee_ou_deleguee" ADD CONSTRAINT "bdt_commune_associee_ou_deleguee_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_construction_lineaire_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_construction_lineaire')
    ) THEN
        ALTER TABLE "gold"."bdt_construction_lineaire" ADD CONSTRAINT "bdt_construction_lineaire_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_construction_ponctuelle_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_construction_ponctuelle')
    ) THEN
        ALTER TABLE "gold"."bdt_construction_ponctuelle" ADD CONSTRAINT "bdt_construction_ponctuelle_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_construction_surfacique_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_construction_surfacique')
    ) THEN
        ALTER TABLE "gold"."bdt_construction_surfacique" ADD CONSTRAINT "bdt_construction_surfacique_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_cours_d_eau_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_cours_d_eau')
    ) THEN
        ALTER TABLE "gold"."bdt_cours_d_eau" ADD CONSTRAINT "bdt_cours_d_eau_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_departement_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_departement')
    ) THEN
        ALTER TABLE "gold"."bdt_departement" ADD CONSTRAINT "bdt_departement_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_detail_hydrographique_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_detail_hydrographique')
    ) THEN
        ALTER TABLE "gold"."bdt_detail_hydrographique" ADD CONSTRAINT "bdt_detail_hydrographique_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_detail_orographique_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_detail_orographique')
    ) THEN
        ALTER TABLE "gold"."bdt_detail_orographique" ADD CONSTRAINT "bdt_detail_orographique_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_epci_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_epci')
    ) THEN
        ALTER TABLE "gold"."bdt_epci" ADD CONSTRAINT "bdt_epci_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_equipement_de_transport_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_equipement_de_transport')
    ) THEN
        ALTER TABLE "gold"."bdt_equipement_de_transport" ADD CONSTRAINT "bdt_equipement_de_transport_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_erp_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_erp')
    ) THEN
        ALTER TABLE "gold"."bdt_erp" ADD CONSTRAINT "bdt_erp_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_foret_publique_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_foret_publique')
    ) THEN
        ALTER TABLE "gold"."bdt_foret_publique" ADD CONSTRAINT "bdt_foret_publique_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_haie_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_haie')
    ) THEN
        ALTER TABLE "gold"."bdt_haie" ADD CONSTRAINT "bdt_haie_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_itineraire_autre_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_itineraire_autre')
    ) THEN
        ALTER TABLE "gold"."bdt_itineraire_autre" ADD CONSTRAINT "bdt_itineraire_autre_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_lien_adresse_vers_bdtopo_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_lien_adresse_vers_bdtopo')
    ) THEN
        ALTER TABLE "gold"."bdt_lien_adresse_vers_bdtopo" ADD CONSTRAINT "bdt_lien_adresse_vers_bdtopo_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_lieu_dit_non_habite_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_lieu_dit_non_habite')
    ) THEN
        ALTER TABLE "gold"."bdt_lieu_dit_non_habite" ADD CONSTRAINT "bdt_lieu_dit_non_habite_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_ligne_electrique_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_ligne_electrique')
    ) THEN
        ALTER TABLE "gold"."bdt_ligne_electrique" ADD CONSTRAINT "bdt_ligne_electrique_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_ligne_orographique_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_ligne_orographique')
    ) THEN
        ALTER TABLE "gold"."bdt_ligne_orographique" ADD CONSTRAINT "bdt_ligne_orographique_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_limite_terre_mer_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_limite_terre_mer')
    ) THEN
        ALTER TABLE "gold"."bdt_limite_terre_mer" ADD CONSTRAINT "bdt_limite_terre_mer_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_noeud_hydrographique_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_noeud_hydrographique')
    ) THEN
        ALTER TABLE "gold"."bdt_noeud_hydrographique" ADD CONSTRAINT "bdt_noeud_hydrographique_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_non_communication_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_non_communication')
    ) THEN
        ALTER TABLE "gold"."bdt_non_communication" ADD CONSTRAINT "bdt_non_communication_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_parc_ou_reserve_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_parc_ou_reserve')
    ) THEN
        ALTER TABLE "gold"."bdt_parc_ou_reserve" ADD CONSTRAINT "bdt_parc_ou_reserve_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_piste_d_aerodrome_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_piste_d_aerodrome')
    ) THEN
        ALTER TABLE "gold"."bdt_piste_d_aerodrome" ADD CONSTRAINT "bdt_piste_d_aerodrome_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_plan_d_eau_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_plan_d_eau')
    ) THEN
        ALTER TABLE "gold"."bdt_plan_d_eau" ADD CONSTRAINT "bdt_plan_d_eau_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_point_de_repere_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_point_de_repere')
    ) THEN
        ALTER TABLE "gold"."bdt_point_de_repere" ADD CONSTRAINT "bdt_point_de_repere_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_point_du_reseau_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_point_du_reseau')
    ) THEN
        ALTER TABLE "gold"."bdt_point_du_reseau" ADD CONSTRAINT "bdt_point_du_reseau_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_poste_de_transformation_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_poste_de_transformation')
    ) THEN
        ALTER TABLE "gold"."bdt_poste_de_transformation" ADD CONSTRAINT "bdt_poste_de_transformation_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_pylone_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_pylone')
    ) THEN
        ALTER TABLE "gold"."bdt_pylone" ADD CONSTRAINT "bdt_pylone_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_region_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_region')
    ) THEN
        ALTER TABLE "gold"."bdt_region" ADD CONSTRAINT "bdt_region_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_reservoir_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_reservoir')
    ) THEN
        ALTER TABLE "gold"."bdt_reservoir" ADD CONSTRAINT "bdt_reservoir_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_route_numerotee_ou_nommee_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_route_numerotee_ou_nommee')
    ) THEN
        ALTER TABLE "gold"."bdt_route_numerotee_ou_nommee" ADD CONSTRAINT "bdt_route_numerotee_ou_nommee_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_section_de_points_de_repere_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_section_de_points_de_repere')
    ) THEN
        ALTER TABLE "gold"."bdt_section_de_points_de_repere" ADD CONSTRAINT "bdt_section_de_points_de_repere_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_surface_hydrographique_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_surface_hydrographique')
    ) THEN
        ALTER TABLE "gold"."bdt_surface_hydrographique" ADD CONSTRAINT "bdt_surface_hydrographique_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_terrain_de_sport_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_terrain_de_sport')
    ) THEN
        ALTER TABLE "gold"."bdt_terrain_de_sport" ADD CONSTRAINT "bdt_terrain_de_sport_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_toponymie_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_toponymie')
    ) THEN
        ALTER TABLE "gold"."bdt_toponymie" ADD CONSTRAINT "bdt_toponymie_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_transport_par_cable_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_transport_par_cable')
    ) THEN
        ALTER TABLE "gold"."bdt_transport_par_cable" ADD CONSTRAINT "bdt_transport_par_cable_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_troncon_de_route_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_troncon_de_route')
    ) THEN
        ALTER TABLE "gold"."bdt_troncon_de_route" ADD CONSTRAINT "bdt_troncon_de_route_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_troncon_de_voie_ferree_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_troncon_de_voie_ferree')
    ) THEN
        ALTER TABLE "gold"."bdt_troncon_de_voie_ferree" ADD CONSTRAINT "bdt_troncon_de_voie_ferree_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_troncon_hydrographique_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_troncon_hydrographique')
    ) THEN
        ALTER TABLE "gold"."bdt_troncon_hydrographique" ADD CONSTRAINT "bdt_troncon_hydrographique_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_voie_ferree_nommee_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_voie_ferree_nommee')
    ) THEN
        ALTER TABLE "gold"."bdt_voie_ferree_nommee" ADD CONSTRAINT "bdt_voie_ferree_nommee_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_voie_nommee_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_voie_nommee')
    ) THEN
        ALTER TABLE "gold"."bdt_voie_nommee" ADD CONSTRAINT "bdt_voie_nommee_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_zone_d_activite_ou_d_interet_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_zone_d_activite_ou_d_interet')
    ) THEN
        ALTER TABLE "gold"."bdt_zone_d_activite_ou_d_interet" ADD CONSTRAINT "bdt_zone_d_activite_ou_d_interet_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_zone_d_estran_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_zone_d_estran')
    ) THEN
        ALTER TABLE "gold"."bdt_zone_d_estran" ADD CONSTRAINT "bdt_zone_d_estran_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_zone_d_habitation_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_zone_d_habitation')
    ) THEN
        ALTER TABLE "gold"."bdt_zone_d_habitation" ADD CONSTRAINT "bdt_zone_d_habitation_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_zone_de_vegetation_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.bdt_zone_de_vegetation')
    ) THEN
        ALTER TABLE "gold"."bdt_zone_de_vegetation" ADD CONSTRAINT "bdt_zone_de_vegetation_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_batiment_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.cad_batiment')
    ) THEN
        ALTER TABLE "gold"."cad_batiment" ADD CONSTRAINT "cad_batiment_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_communes_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.cad_communes')
    ) THEN
        ALTER TABLE "gold"."cad_communes" ADD CONSTRAINT "cad_communes_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_feuille_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.cad_feuille')
    ) THEN
        ALTER TABLE "gold"."cad_feuille" ADD CONSTRAINT "cad_feuille_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_lieu_dit_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.cad_lieu_dit')
    ) THEN
        ALTER TABLE "gold"."cad_lieu_dit" ADD CONSTRAINT "cad_lieu_dit_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_parcelle_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.cad_parcelle')
    ) THEN
        ALTER TABLE "gold"."cad_parcelle" ADD CONSTRAINT "cad_parcelle_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_prefixe_section_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.cad_prefixe_section')
    ) THEN
        ALTER TABLE "gold"."cad_prefixe_section" ADD CONSTRAINT "cad_prefixe_section_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_section_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.cad_section')
    ) THEN
        ALTER TABLE "gold"."cad_section" ADD CONSTRAINT "cad_section_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_subdivision_fiscale_snapshot_id_fkey'
          AND conrelid = pg_catalog.to_regclass('gold.cad_subdivision_fiscale')
    ) THEN
        ALTER TABLE "gold"."cad_subdivision_fiscale" ADD CONSTRAINT "cad_subdivision_fiscale_snapshot_id_fkey" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'fk_acquisition_dataset_acquisition'
          AND conrelid = pg_catalog.to_regclass('meta.acquisition_dataset')
    ) THEN
        ALTER TABLE "meta"."acquisition_dataset" ADD CONSTRAINT "fk_acquisition_dataset_acquisition" FOREIGN KEY ("acquisition_id") REFERENCES "meta"."acquisition" ("acquisition_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'fk_acquisition_dataset_content_object'
          AND conrelid = pg_catalog.to_regclass('meta.acquisition_dataset')
    ) THEN
        ALTER TABLE "meta"."acquisition_dataset" ADD CONSTRAINT "fk_acquisition_dataset_content_object" FOREIGN KEY ("sha256") REFERENCES "meta"."content_object" ("sha256");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'fk_acquisition_dataset_dataset_version'
          AND conrelid = pg_catalog.to_regclass('meta.acquisition_dataset')
    ) THEN
        ALTER TABLE "meta"."acquisition_dataset" ADD CONSTRAINT "fk_acquisition_dataset_dataset_version" FOREIGN KEY ("dataset_version_id") REFERENCES "meta"."dataset_version" ("dataset_version_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'fk_dataset_version_content_object'
          AND conrelid = pg_catalog.to_regclass('meta.dataset_version')
    ) THEN
        ALTER TABLE "meta"."dataset_version" ADD CONSTRAINT "fk_dataset_version_content_object" FOREIGN KEY ("content_hash") REFERENCES "meta"."content_object" ("sha256");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'fk_gold_snapshot_control_active'
          AND conrelid = pg_catalog.to_regclass('meta.gold_snapshot_control')
    ) THEN
        ALTER TABLE "meta"."gold_snapshot_control" ADD CONSTRAINT "fk_gold_snapshot_control_active" FOREIGN KEY ("active_snapshot_id", "domain_name", "publication_name", "scope_type", "scope_key") REFERENCES "meta"."gold_snapshot" ("snapshot_id", "domain_name", "publication_name", "scope_type", "scope_key") ON DELETE RESTRICT;
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'fk_gold_snapshot_object_snapshot'
          AND conrelid = pg_catalog.to_regclass('meta.gold_snapshot_object')
    ) THEN
        ALTER TABLE "meta"."gold_snapshot_object" ADD CONSTRAINT "fk_gold_snapshot_object_snapshot" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id") ON DELETE CASCADE;
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'fk_gold_snapshot_source_snapshot'
          AND conrelid = pg_catalog.to_regclass('meta.gold_snapshot_source')
    ) THEN
        ALTER TABLE "meta"."gold_snapshot_source" ADD CONSTRAINT "fk_gold_snapshot_source_snapshot" FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id") ON DELETE CASCADE;
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'fk_gold_snapshot_source_execution'
          AND conrelid = pg_catalog.to_regclass('meta.gold_snapshot_source')
    ) THEN
        ALTER TABLE "meta"."gold_snapshot_source" ADD CONSTRAINT "fk_gold_snapshot_source_execution" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id") ON DELETE RESTRICT;
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'fk_gold_snapshot_source_dataset_version'
          AND conrelid = pg_catalog.to_regclass('meta.gold_snapshot_source')
    ) THEN
        ALTER TABLE "meta"."gold_snapshot_source" ADD CONSTRAINT "fk_gold_snapshot_source_dataset_version" FOREIGN KEY ("dataset_version_id") REFERENCES "meta"."dataset_version" ("dataset_version_id") ON DELETE RESTRICT;
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'fk_ingestion_execution_acquisition_dataset'
          AND conrelid = pg_catalog.to_regclass('meta.ingestion_execution')
    ) THEN
        ALTER TABLE "meta"."ingestion_execution" ADD CONSTRAINT "fk_ingestion_execution_acquisition_dataset" FOREIGN KEY ("acquisition_dataset_id") REFERENCES "meta"."acquisition_dataset" ("acquisition_dataset_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_adresse_ban_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_adresse_ban')
    ) THEN
        ALTER TABLE "silver"."bdt_adresse_ban" ADD CONSTRAINT "bdt_adresse_ban_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_aerodrome_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_aerodrome')
    ) THEN
        ALTER TABLE "silver"."bdt_aerodrome" ADD CONSTRAINT "bdt_aerodrome_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_arrondissement_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_arrondissement')
    ) THEN
        ALTER TABLE "silver"."bdt_arrondissement" ADD CONSTRAINT "bdt_arrondissement_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_bassin_versant_topographique_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_bassin_versant_topographique')
    ) THEN
        ALTER TABLE "silver"."bdt_bassin_versant_topographique" ADD CONSTRAINT "bdt_bassin_versant_topographique_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_batiment_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_batiment')
    ) THEN
        ALTER TABLE "silver"."bdt_batiment" ADD CONSTRAINT "bdt_batiment_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_batiment_rnb_lien_bdtopo_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_batiment_rnb_lien_bdtopo')
    ) THEN
        ALTER TABLE "silver"."bdt_batiment_rnb_lien_bdtopo" ADD CONSTRAINT "bdt_batiment_rnb_lien_bdtopo_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_canalisation_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_canalisation')
    ) THEN
        ALTER TABLE "silver"."bdt_canalisation" ADD CONSTRAINT "bdt_canalisation_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_canton_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_canton')
    ) THEN
        ALTER TABLE "silver"."bdt_canton" ADD CONSTRAINT "bdt_canton_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_cimetiere_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_cimetiere')
    ) THEN
        ALTER TABLE "silver"."bdt_cimetiere" ADD CONSTRAINT "bdt_cimetiere_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_collectivite_territoriale_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_collectivite_territoriale')
    ) THEN
        ALTER TABLE "silver"."bdt_collectivite_territoriale" ADD CONSTRAINT "bdt_collectivite_territoriale_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_commune_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_commune')
    ) THEN
        ALTER TABLE "silver"."bdt_commune" ADD CONSTRAINT "bdt_commune_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_commune_associee_ou_deleguee_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_commune_associee_ou_deleguee')
    ) THEN
        ALTER TABLE "silver"."bdt_commune_associee_ou_deleguee" ADD CONSTRAINT "bdt_commune_associee_ou_deleguee_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_construction_lineaire_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_construction_lineaire')
    ) THEN
        ALTER TABLE "silver"."bdt_construction_lineaire" ADD CONSTRAINT "bdt_construction_lineaire_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_construction_ponctuelle_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_construction_ponctuelle')
    ) THEN
        ALTER TABLE "silver"."bdt_construction_ponctuelle" ADD CONSTRAINT "bdt_construction_ponctuelle_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_construction_surfacique_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_construction_surfacique')
    ) THEN
        ALTER TABLE "silver"."bdt_construction_surfacique" ADD CONSTRAINT "bdt_construction_surfacique_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_cours_d_eau_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_cours_d_eau')
    ) THEN
        ALTER TABLE "silver"."bdt_cours_d_eau" ADD CONSTRAINT "bdt_cours_d_eau_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_departement_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_departement')
    ) THEN
        ALTER TABLE "silver"."bdt_departement" ADD CONSTRAINT "bdt_departement_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_detail_hydrographique_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_detail_hydrographique')
    ) THEN
        ALTER TABLE "silver"."bdt_detail_hydrographique" ADD CONSTRAINT "bdt_detail_hydrographique_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_detail_orographique_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_detail_orographique')
    ) THEN
        ALTER TABLE "silver"."bdt_detail_orographique" ADD CONSTRAINT "bdt_detail_orographique_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_epci_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_epci')
    ) THEN
        ALTER TABLE "silver"."bdt_epci" ADD CONSTRAINT "bdt_epci_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_equipement_de_transport_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_equipement_de_transport')
    ) THEN
        ALTER TABLE "silver"."bdt_equipement_de_transport" ADD CONSTRAINT "bdt_equipement_de_transport_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_erp_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_erp')
    ) THEN
        ALTER TABLE "silver"."bdt_erp" ADD CONSTRAINT "bdt_erp_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_foret_publique_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_foret_publique')
    ) THEN
        ALTER TABLE "silver"."bdt_foret_publique" ADD CONSTRAINT "bdt_foret_publique_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_haie_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_haie')
    ) THEN
        ALTER TABLE "silver"."bdt_haie" ADD CONSTRAINT "bdt_haie_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_itineraire_autre_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_itineraire_autre')
    ) THEN
        ALTER TABLE "silver"."bdt_itineraire_autre" ADD CONSTRAINT "bdt_itineraire_autre_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_lien_adresse_vers_bdtopo_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_lien_adresse_vers_bdtopo')
    ) THEN
        ALTER TABLE "silver"."bdt_lien_adresse_vers_bdtopo" ADD CONSTRAINT "bdt_lien_adresse_vers_bdtopo_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_lieu_dit_non_habite_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_lieu_dit_non_habite')
    ) THEN
        ALTER TABLE "silver"."bdt_lieu_dit_non_habite" ADD CONSTRAINT "bdt_lieu_dit_non_habite_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_ligne_electrique_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_ligne_electrique')
    ) THEN
        ALTER TABLE "silver"."bdt_ligne_electrique" ADD CONSTRAINT "bdt_ligne_electrique_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_ligne_orographique_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_ligne_orographique')
    ) THEN
        ALTER TABLE "silver"."bdt_ligne_orographique" ADD CONSTRAINT "bdt_ligne_orographique_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_limite_terre_mer_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_limite_terre_mer')
    ) THEN
        ALTER TABLE "silver"."bdt_limite_terre_mer" ADD CONSTRAINT "bdt_limite_terre_mer_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_noeud_hydrographique_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_noeud_hydrographique')
    ) THEN
        ALTER TABLE "silver"."bdt_noeud_hydrographique" ADD CONSTRAINT "bdt_noeud_hydrographique_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_non_communication_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_non_communication')
    ) THEN
        ALTER TABLE "silver"."bdt_non_communication" ADD CONSTRAINT "bdt_non_communication_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_parc_ou_reserve_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_parc_ou_reserve')
    ) THEN
        ALTER TABLE "silver"."bdt_parc_ou_reserve" ADD CONSTRAINT "bdt_parc_ou_reserve_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_piste_d_aerodrome_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_piste_d_aerodrome')
    ) THEN
        ALTER TABLE "silver"."bdt_piste_d_aerodrome" ADD CONSTRAINT "bdt_piste_d_aerodrome_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_plan_d_eau_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_plan_d_eau')
    ) THEN
        ALTER TABLE "silver"."bdt_plan_d_eau" ADD CONSTRAINT "bdt_plan_d_eau_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_point_de_repere_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_point_de_repere')
    ) THEN
        ALTER TABLE "silver"."bdt_point_de_repere" ADD CONSTRAINT "bdt_point_de_repere_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_point_du_reseau_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_point_du_reseau')
    ) THEN
        ALTER TABLE "silver"."bdt_point_du_reseau" ADD CONSTRAINT "bdt_point_du_reseau_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_poste_de_transformation_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_poste_de_transformation')
    ) THEN
        ALTER TABLE "silver"."bdt_poste_de_transformation" ADD CONSTRAINT "bdt_poste_de_transformation_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_pylone_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_pylone')
    ) THEN
        ALTER TABLE "silver"."bdt_pylone" ADD CONSTRAINT "bdt_pylone_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_region_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_region')
    ) THEN
        ALTER TABLE "silver"."bdt_region" ADD CONSTRAINT "bdt_region_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_reservoir_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_reservoir')
    ) THEN
        ALTER TABLE "silver"."bdt_reservoir" ADD CONSTRAINT "bdt_reservoir_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_route_numerotee_ou_nommee_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_route_numerotee_ou_nommee')
    ) THEN
        ALTER TABLE "silver"."bdt_route_numerotee_ou_nommee" ADD CONSTRAINT "bdt_route_numerotee_ou_nommee_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_section_de_points_de_repere_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_section_de_points_de_repere')
    ) THEN
        ALTER TABLE "silver"."bdt_section_de_points_de_repere" ADD CONSTRAINT "bdt_section_de_points_de_repere_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_surface_hydrographique_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_surface_hydrographique')
    ) THEN
        ALTER TABLE "silver"."bdt_surface_hydrographique" ADD CONSTRAINT "bdt_surface_hydrographique_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_terrain_de_sport_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_terrain_de_sport')
    ) THEN
        ALTER TABLE "silver"."bdt_terrain_de_sport" ADD CONSTRAINT "bdt_terrain_de_sport_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_toponymie_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_toponymie')
    ) THEN
        ALTER TABLE "silver"."bdt_toponymie" ADD CONSTRAINT "bdt_toponymie_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_transport_par_cable_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_transport_par_cable')
    ) THEN
        ALTER TABLE "silver"."bdt_transport_par_cable" ADD CONSTRAINT "bdt_transport_par_cable_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_troncon_de_route_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_troncon_de_route')
    ) THEN
        ALTER TABLE "silver"."bdt_troncon_de_route" ADD CONSTRAINT "bdt_troncon_de_route_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_troncon_de_voie_ferree_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_troncon_de_voie_ferree')
    ) THEN
        ALTER TABLE "silver"."bdt_troncon_de_voie_ferree" ADD CONSTRAINT "bdt_troncon_de_voie_ferree_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_troncon_hydrographique_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_troncon_hydrographique')
    ) THEN
        ALTER TABLE "silver"."bdt_troncon_hydrographique" ADD CONSTRAINT "bdt_troncon_hydrographique_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_voie_ferree_nommee_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_voie_ferree_nommee')
    ) THEN
        ALTER TABLE "silver"."bdt_voie_ferree_nommee" ADD CONSTRAINT "bdt_voie_ferree_nommee_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_voie_nommee_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_voie_nommee')
    ) THEN
        ALTER TABLE "silver"."bdt_voie_nommee" ADD CONSTRAINT "bdt_voie_nommee_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_zone_d_activite_ou_d_interet_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_zone_d_activite_ou_d_interet')
    ) THEN
        ALTER TABLE "silver"."bdt_zone_d_activite_ou_d_interet" ADD CONSTRAINT "bdt_zone_d_activite_ou_d_interet_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_zone_d_estran_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_zone_d_estran')
    ) THEN
        ALTER TABLE "silver"."bdt_zone_d_estran" ADD CONSTRAINT "bdt_zone_d_estran_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_zone_d_habitation_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_zone_d_habitation')
    ) THEN
        ALTER TABLE "silver"."bdt_zone_d_habitation" ADD CONSTRAINT "bdt_zone_d_habitation_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'bdt_zone_de_vegetation_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.bdt_zone_de_vegetation')
    ) THEN
        ALTER TABLE "silver"."bdt_zone_de_vegetation" ADD CONSTRAINT "bdt_zone_de_vegetation_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_batiments_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.cad_batiments')
    ) THEN
        ALTER TABLE "silver"."cad_batiments" ADD CONSTRAINT "cad_batiments_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_communes_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.cad_communes')
    ) THEN
        ALTER TABLE "silver"."cad_communes" ADD CONSTRAINT "cad_communes_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_feuilles_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.cad_feuilles')
    ) THEN
        ALTER TABLE "silver"."cad_feuilles" ADD CONSTRAINT "cad_feuilles_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_lieux_dits_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.cad_lieux_dits')
    ) THEN
        ALTER TABLE "silver"."cad_lieux_dits" ADD CONSTRAINT "cad_lieux_dits_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_parcelles_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.cad_parcelles')
    ) THEN
        ALTER TABLE "silver"."cad_parcelles" ADD CONSTRAINT "cad_parcelles_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_prefixes_sections_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.cad_prefixes_sections')
    ) THEN
        ALTER TABLE "silver"."cad_prefixes_sections" ADD CONSTRAINT "cad_prefixes_sections_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_sections_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.cad_sections')
    ) THEN
        ALTER TABLE "silver"."cad_sections" ADD CONSTRAINT "cad_sections_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
DO $ddl$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conname = 'cad_subdivisions_fiscales_execution_id_fkey'
          AND conrelid = pg_catalog.to_regclass('silver.cad_subdivisions_fiscales')
    ) THEN
        ALTER TABLE "silver"."cad_subdivisions_fiscales" ADD CONSTRAINT "cad_subdivisions_fiscales_execution_id_fkey" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
    END IF;
END;
$ddl$;
COMMIT;
