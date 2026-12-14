-- ClÃ©s Ã©trangÃ¨res externes â€” revue obligatoire
-- GÃ©nÃ©rÃ© automatiquement. Revue requise avant exÃ©cution.
-- Base cible : ban_geolocalisation

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_adresse_ban
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_adresse_ban" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_aerodrome
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_aerodrome" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_arrondissement
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_arrondissement" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_bassin_versant_topographique
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_bassin_versant_topographique" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_batiment
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_batiment" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_batiment_rnb_lien_bdtopo
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_batiment_rnb_lien_bdtopo" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_canalisation
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_canalisation" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_canton
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_canton" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_cimetiere
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_cimetiere" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_collectivite_territoriale
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_collectivite_territoriale" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_commune
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_commune" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_commune_associee_ou_deleguee
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_commune_associee_ou_deleguee" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_construction_lineaire
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_construction_lineaire" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_construction_ponctuelle
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_construction_ponctuelle" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_construction_surfacique
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_construction_surfacique" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_cours_d_eau
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_cours_d_eau" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_departement
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_departement" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_detail_hydrographique
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_detail_hydrographique" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_detail_orographique
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_detail_orographique" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_epci
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_epci" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_equipement_de_transport
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_equipement_de_transport" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_erp
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_erp" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_foret_publique
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_foret_publique" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_haie
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_haie" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_itineraire_autre
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_itineraire_autre" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_lien_adresse_vers_bdtopo
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_lien_adresse_vers_bdtopo" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_lieu_dit_non_habite
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_lieu_dit_non_habite" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_ligne_electrique
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_ligne_electrique" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_ligne_orographique
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_ligne_orographique" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_limite_terre_mer
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_limite_terre_mer" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_noeud_hydrographique
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_noeud_hydrographique" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_non_communication
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_non_communication" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_parc_ou_reserve
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_parc_ou_reserve" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_piste_d_aerodrome
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_piste_d_aerodrome" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_plan_d_eau
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_plan_d_eau" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_point_de_repere
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_point_de_repere" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_point_du_reseau
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_point_du_reseau" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_poste_de_transformation
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_poste_de_transformation" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_pylone
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_pylone" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_region
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_region" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_reservoir
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_reservoir" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_route_numerotee_ou_nommee
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_route_numerotee_ou_nommee" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_section_de_points_de_repere
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_section_de_points_de_repere" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_surface_hydrographique
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_surface_hydrographique" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_terrain_de_sport
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_terrain_de_sport" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_toponymie
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_toponymie" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_transport_par_cable
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_transport_par_cable" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_troncon_de_route
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_troncon_de_route" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_troncon_de_voie_ferree
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_troncon_de_voie_ferree" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_troncon_hydrographique
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_troncon_hydrographique" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_voie_ferree_nommee
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_voie_ferree_nommee" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_voie_nommee
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_voie_nommee" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_zone_d_activite_ou_d_interet
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_zone_d_activite_ou_d_interet" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_zone_d_estran
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_zone_d_estran" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_zone_d_habitation
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_zone_d_habitation" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.bdt_zone_de_vegetation
-- Ã€ VALIDER : ALTER TABLE "gold"."bdt_zone_de_vegetation" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.cad_batiment
-- Ã€ VALIDER : ALTER TABLE "gold"."cad_batiment" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.cad_communes
-- Ã€ VALIDER : ALTER TABLE "gold"."cad_communes" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.cad_feuille
-- Ã€ VALIDER : ALTER TABLE "gold"."cad_feuille" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.cad_lieu_dit
-- Ã€ VALIDER : ALTER TABLE "gold"."cad_lieu_dit" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.cad_parcelle
-- Ã€ VALIDER : ALTER TABLE "gold"."cad_parcelle" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.cad_prefixe_section
-- Ã€ VALIDER : ALTER TABLE "gold"."cad_prefixe_section" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.cad_section
-- Ã€ VALIDER : ALTER TABLE "gold"."cad_section" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.gold_snapshot
-- RÃ©fÃ©rencÃ©e par : gold.cad_subdivision_fiscale
-- Ã€ VALIDER : ALTER TABLE "gold"."cad_subdivision_fiscale" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_adresse_ban
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_adresse_ban" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_aerodrome
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_aerodrome" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_arrondissement
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_arrondissement" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_bassin_versant_topographique
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_bassin_versant_topographique" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_batiment
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_batiment" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_batiment_rnb_lien_bdtopo
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_batiment_rnb_lien_bdtopo" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_canalisation
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_canalisation" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_canton
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_canton" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_cimetiere
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_cimetiere" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_collectivite_territoriale
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_collectivite_territoriale" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_commune
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_commune" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_commune_associee_ou_deleguee
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_commune_associee_ou_deleguee" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_construction_lineaire
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_construction_lineaire" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_construction_ponctuelle
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_construction_ponctuelle" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_construction_surfacique
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_construction_surfacique" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_cours_d_eau
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_cours_d_eau" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_departement
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_departement" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_detail_hydrographique
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_detail_hydrographique" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_detail_orographique
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_detail_orographique" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_epci
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_epci" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_equipement_de_transport
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_equipement_de_transport" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_erp
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_erp" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_foret_publique
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_foret_publique" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_haie
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_haie" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_itineraire_autre
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_itineraire_autre" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_lien_adresse_vers_bdtopo
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_lien_adresse_vers_bdtopo" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_lieu_dit_non_habite
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_lieu_dit_non_habite" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_ligne_electrique
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_ligne_electrique" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_ligne_orographique
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_ligne_orographique" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_limite_terre_mer
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_limite_terre_mer" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_noeud_hydrographique
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_noeud_hydrographique" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_non_communication
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_non_communication" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_parc_ou_reserve
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_parc_ou_reserve" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_piste_d_aerodrome
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_piste_d_aerodrome" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_plan_d_eau
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_plan_d_eau" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_point_de_repere
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_point_de_repere" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_point_du_reseau
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_point_du_reseau" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_poste_de_transformation
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_poste_de_transformation" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_pylone
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_pylone" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_region
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_region" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_reservoir
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_reservoir" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_route_numerotee_ou_nommee
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_route_numerotee_ou_nommee" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_section_de_points_de_repere
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_section_de_points_de_repere" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_surface_hydrographique
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_surface_hydrographique" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_terrain_de_sport
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_terrain_de_sport" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_toponymie
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_toponymie" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_transport_par_cable
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_transport_par_cable" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_troncon_de_route
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_troncon_de_route" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_troncon_de_voie_ferree
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_troncon_de_voie_ferree" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_troncon_hydrographique
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_troncon_hydrographique" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_voie_ferree_nommee
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_voie_ferree_nommee" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_voie_nommee
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_voie_nommee" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_zone_d_activite_ou_d_interet
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_zone_d_activite_ou_d_interet" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_zone_d_estran
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_zone_d_estran" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_zone_d_habitation
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_zone_d_habitation" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.bdt_zone_de_vegetation
-- Ã€ VALIDER : ALTER TABLE "silver"."bdt_zone_de_vegetation" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.cad_batiments
-- Ã€ VALIDER : ALTER TABLE "silver"."cad_batiments" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.cad_communes
-- Ã€ VALIDER : ALTER TABLE "silver"."cad_communes" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.cad_feuilles
-- Ã€ VALIDER : ALTER TABLE "silver"."cad_feuilles" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.cad_lieux_dits
-- Ã€ VALIDER : ALTER TABLE "silver"."cad_lieux_dits" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.cad_parcelles
-- Ã€ VALIDER : ALTER TABLE "silver"."cad_parcelles" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.cad_prefixes_sections
-- Ã€ VALIDER : ALTER TABLE "silver"."cad_prefixes_sections" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.cad_sections
-- Ã€ VALIDER : ALTER TABLE "silver"."cad_sections" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");

-- DÃ©pendance externe : meta.ingestion_execution
-- RÃ©fÃ©rencÃ©e par : silver.cad_subdivisions_fiscales
-- Ã€ VALIDER : ALTER TABLE "silver"."cad_subdivisions_fiscales" ADD FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id");
