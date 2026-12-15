-- Tables â€” sans contraintes ni clÃ©s Ã©trangÃ¨res
-- Généré automatiquement. Revue requise avant exécution.
-- Le script doit être exécuté sur la base cible configurée.

CREATE TABLE IF NOT EXISTS "gold"."bdt_adresse_ban" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "numero" INTEGER NULL,
    "suffixe" TEXT NULL,
    "identifiant_voie" TEXT NULL,
    "nom_voie" TEXT NULL,
    "insee_commune" TEXT NULL,
    "nom_commune" TEXT NULL,
    "insee_commune_deleguee" TEXT NULL,
    "nom_commune_deleguee" TEXT NULL,
    "type_position" TEXT NULL,
    "lieu_dit" TEXT NULL,
    "source_adresse" TEXT NULL,
    "certification_commune" BOOLEAN NULL,
    "parcelles_cadastrales" TEXT NULL,
    "identifiant_adresse" TEXT NULL,
    "cle_d_interoperabilite" TEXT NULL,
    "geom" geometry(POINT,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_adresse_ban" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_aerodrome" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "categorie" TEXT NULL,
    "nature" TEXT NULL,
    "usage" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "fictif" BOOLEAN NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "altitude" DOUBLE PRECISION NULL,
    "code_icao" TEXT NULL,
    "code_iata" TEXT NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_aerodrome" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_arrondissement" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nom_officiel" TEXT NULL,
    "code_insee_de_l_arrondissement" TEXT NULL,
    "numero_de_l_arrondissement" TEXT NULL,
    "code_insee_du_departement" TEXT NULL,
    "code_insee_de_la_region" TEXT NULL,
    "liens_vers_autorite_administrative" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_arrondissement" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_bassin_versant_topographique" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "liens_vers_cours_d_eau_principal" TEXT NULL,
    "code_bdcarthage" TEXT NULL,
    "code_du_bassin_hydrographique" TEXT NULL,
    "commentaire_sur_l_objet_hydro" TEXT NULL,
    "origine" TEXT NULL,
    "bassin_fluvial" TEXT NULL,
    "statut" TEXT NULL,
    "mode_d_obtention_des_coordonnees" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "sources" TEXT NULL,
    "date_de_confirmation" DATE NULL,
    "date_d_apparition" DATE NULL,
    "date_modification" TIMESTAMP NULL,
    "date_creation" TIMESTAMP NULL,
    "libelle_du_bassin_hydrographique" TEXT NULL,
    "toponyme" TEXT NULL,
    "code_hydrographique" TEXT NULL,
    "cleabs" VARCHAR(24) NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_bassin_versant_topographique" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_batiment" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "usage_1" TEXT NULL,
    "usage_2" TEXT NULL,
    "construction_legere" BOOLEAN NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "nombre_de_logements" INTEGER NULL,
    "nombre_d_etages" INTEGER NULL,
    "materiaux_des_murs" TEXT NULL,
    "materiaux_de_la_toiture" TEXT NULL,
    "hauteur" DOUBLE PRECISION NULL,
    "altitude_minimale_sol" DOUBLE PRECISION NULL,
    "altitude_minimale_toit" DOUBLE PRECISION NULL,
    "altitude_maximale_toit" DOUBLE PRECISION NULL,
    "altitude_maximale_sol" DOUBLE PRECISION NULL,
    "origine_du_batiment" TEXT NULL,
    "appariement_fichiers_fonciers" TEXT NULL,
    "identifiants_rnb" TEXT NULL,
    "geom" geometry(MULTIPOLYGONZ,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_batiment" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_batiment_rnb_lien_bdtopo" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "identifiant_rnb" TEXT NULL,
    "liens_vers_batiment" TEXT NULL,
    "informations_rnb" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "geom" geometry(POINT,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_batiment_rnb_lien_bdtopo" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_canalisation" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "position_par_rapport_au_sol" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "geom" geometry(LINESTRINGZ,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_canalisation" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_canton" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nom_officiel" TEXT NULL,
    "numero_du_canton" TEXT NULL,
    "code_insee" TEXT NULL,
    "code_insee_du_departement" TEXT NULL,
    "code_insee_de_la_region" TEXT NULL,
    "composition_du_canton" TEXT NULL,
    "codes_insee_des_arrondissements" TEXT NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_canton" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_cimetiere" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "nature_detaillee" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "importance" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "geom" geometry(MULTIPOLYGONZ,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_cimetiere" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_collectivite_territoriale" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nom_officiel" TEXT NULL,
    "code_insee" TEXT NULL,
    "code_insee_de_la_region" TEXT NULL,
    "code_siren" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "liens_vers_autorite_administrative" TEXT NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_collectivite_territoriale" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_commune" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" TEXT NULL,
    "code_insee" TEXT NULL,
    "code_insee_du_canton" TEXT NULL,
    "code_insee_de_l_arrondissement" TEXT NULL,
    "code_insee_de_la_collectivite_terr" TEXT NULL,
    "code_insee_du_departement" TEXT NULL,
    "code_insee_de_la_region" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "code_postal" TEXT NULL,
    "nom_officiel" TEXT NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "population" INTEGER NULL,
    "superficie_cadastrale" INTEGER NULL,
    "chef_lieu_d_arrondissement" BOOLEAN NULL,
    "chef_lieu_de_collectivite_terr" BOOLEAN NULL,
    "chef_lieu_de_departement" BOOLEAN NULL,
    "chef_lieu_de_region" BOOLEAN NULL,
    "capitale_d_etat" BOOLEAN NULL,
    "date_du_recensement" DATE NULL,
    "organisme_recenseur" TEXT NULL,
    "code_siren" TEXT NULL,
    "codes_siren_des_epci" TEXT NULL,
    "lien_vers_chef_lieu" VARCHAR(24) NULL,
    "liens_vers_autorite_administrative" TEXT NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_commune" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_commune_associee_ou_deleguee" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nom_officiel" TEXT NULL,
    "code_insee" TEXT NULL,
    "code_insee_de_la_commune_de_rattach" TEXT NULL,
    "nature" TEXT NULL,
    "code_siren" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "code_postal" TEXT NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "lien_vers_chef_lieu" VARCHAR(24) NULL,
    "liens_vers_autorite_administrative" TEXT NULL,
    "population" INTEGER NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_commune_associee_ou_deleguee" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_construction_lineaire" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "nature_detaillee" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "importance" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "geom" geometry(LINESTRINGZ,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_construction_lineaire" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_construction_ponctuelle" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "nature_detaillee" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "importance" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "hauteur" DOUBLE PRECISION NULL,
    "geom" geometry(POINTZ,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_construction_ponctuelle" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_construction_surfacique" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "nature_detaillee" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "importance" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "geom" geometry(MULTIPOLYGONZ,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_construction_surfacique" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_cours_d_eau" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "code_hydrographique" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "importance" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "statut" TEXT NULL,
    "influence_de_la_maree" BOOLEAN NULL,
    "caractere_permanent" BOOLEAN NULL,
    "commentaire_sur_l_objet_hydro" TEXT NULL,
    "geom" geometry(MULTILINESTRING,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_cours_d_eau" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_departement" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nom_officiel" TEXT NULL,
    "code_insee" TEXT NULL,
    "code_insee_de_la_region" TEXT NULL,
    "code_siren" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "liens_vers_autorite_administrative" TEXT NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_departement" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_detail_hydrographique" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "nature_detaillee" TEXT NULL,
    "persistance" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "importance" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "insee_commune" TEXT NULL,
    "identifiant_voie_ban" TEXT NULL,
    "id_ban_odonyme" TEXT NULL,
    "geom" geometry(POINT,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_detail_hydrographique" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_detail_orographique" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "nature_detaillee" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "importance" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "insee_commune" TEXT NULL,
    "identifiant_voie_ban" TEXT NULL,
    "id_ban_odonyme" TEXT NULL,
    "geom" geometry(POINT,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_detail_orographique" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_epci" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nom_officiel" TEXT NULL,
    "code_siren" TEXT NULL,
    "nature" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "codes_insee_des_communes_membres" TEXT NULL,
    "codes_insee_des_departements_membres" TEXT NULL,
    "liens_vers_autorite_administrative" TEXT NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_epci" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_equipement_de_transport" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "nature_detaillee" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "nom_commercial" TEXT NULL,
    "importance" TEXT NULL,
    "numero" TEXT NULL,
    "fictif" BOOLEAN NULL,
    "adresse_postale" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "insee_commune" TEXT NULL,
    "commune" TEXT NULL,
    "identifiant_voie_ban" TEXT NULL,
    "id_ban_odonyme" TEXT NULL,
    "geom" geometry(MULTIPOLYGONZ,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_equipement_de_transport" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_erp" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "id_reference" TEXT NULL,
    "categorie" TEXT NULL,
    "type_principal" TEXT NULL,
    "types_secondaires" TEXT NULL,
    "activite_principale" TEXT NULL,
    "activites_secondaires" TEXT NULL,
    "libelle" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "public" BOOLEAN NULL,
    "ouvert" BOOLEAN NULL,
    "capacite_d_accueil_du_public" INTEGER NULL,
    "capacite_d_hebergement" INTEGER NULL,
    "origine_de_la_geometrie" TEXT NULL,
    "type_de_localisation" TEXT NULL,
    "validation_ign" BOOLEAN NULL,
    "insee_commune" TEXT NULL,
    "numero_siret" TEXT NULL,
    "adresse_numero" TEXT NULL,
    "adresse_indice_de_repetition" TEXT NULL,
    "adresse_designation_de_l_entree" TEXT NULL,
    "adresse_nom_1" TEXT NULL,
    "adresse_nom_2" TEXT NULL,
    "code_postal" TEXT NULL,
    "liens_vers_batiment" TEXT NULL,
    "liens_vers_enceinte" TEXT NULL,
    "geom" geometry(POINT,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_erp" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_foret_publique" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "importance" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_foret_publique" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_haie" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "hauteur" INTEGER NULL,
    "largeur" INTEGER NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "geom" geometry(LINESTRING,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_haie" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_itineraire_autre" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "nature_detaillee" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "numero" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "geom" geometry(MULTILINESTRING,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_itineraire_autre" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_lien_adresse_vers_bdtopo" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "identifiant_adresse" TEXT NULL,
    "cle_d_interoperabilite" TEXT NULL,
    "numero" INTEGER NULL,
    "suffixe" TEXT NULL,
    "nom_voie" TEXT NULL,
    "insee_commune" TEXT NULL,
    "nom_commune" TEXT NULL,
    "type_position" TEXT NULL,
    "lieu_dit" TEXT NULL,
    "cote" TEXT NULL,
    "type_lien" TEXT NULL,
    "lien_vers_objet_support" VARCHAR(24) NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "geom" geometry(LINESTRING,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_lien_adresse_vers_bdtopo" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_lieu_dit_non_habite" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "importance" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "insee_commune" TEXT NULL,
    "identifiant_voie_ban" TEXT NULL,
    "id_ban_odonyme" TEXT NULL,
    "geom" geometry(POINT,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_lieu_dit_non_habite" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_ligne_electrique" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "voltage" TEXT NULL,
    "gestionnaire" TEXT NULL,
    "siren_gestionnaire" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "geom" geometry(LINESTRINGZ,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_ligne_electrique" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_ligne_orographique" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "geom" geometry(LINESTRINGZ,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_ligne_orographique" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_limite_terre_mer" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "code_hydrographique" TEXT NULL,
    "code_du_pays" TEXT NULL,
    "type_de_limite" TEXT NULL,
    "niveau" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "mode_d_obtention_des_coordonnees" TEXT NULL,
    "statut" TEXT NULL,
    "origine" TEXT NULL,
    "commentaire_sur_l_objet_hydro" TEXT NULL,
    "geom" geometry(LINESTRING,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_limite_terre_mer" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_noeud_hydrographique" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "code_hydrographique" TEXT NULL,
    "code_du_pays" TEXT NULL,
    "categorie" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "mode_d_obtention_des_coordonnees" TEXT NULL,
    "mode_d_obtention_de_l_altitude" TEXT NULL,
    "statut" TEXT NULL,
    "commentaire_sur_l_objet_hydro" TEXT NULL,
    "liens_vers_cours_d_eau_amont" TEXT NULL,
    "liens_vers_cours_d_eau_aval" TEXT NULL,
    "geom" geometry(POINTZ,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_noeud_hydrographique" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_non_communication" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "lien_vers_troncon_entree" VARCHAR(24) NULL,
    "liens_vers_troncon_sortie" TEXT NULL,
    "geom" geometry(POINT,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_non_communication" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_parc_ou_reserve" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "nature_detaillee" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "fictif" BOOLEAN NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_parc_ou_reserve" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_piste_d_aerodrome" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "fonction" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "geom" geometry(MULTIPOLYGONZ,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_piste_d_aerodrome" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_plan_d_eau" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "code_hydrographique" TEXT NULL,
    "nature" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "importance" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "statut" TEXT NULL,
    "influence_de_la_maree" BOOLEAN NULL,
    "caractere_permanent" BOOLEAN NULL,
    "altitude_moyenne" DOUBLE PRECISION NULL,
    "referentiel_de_l_altitude_moyenne" TEXT NULL,
    "mode_d_obtention_de_l_altitude_moy" TEXT NULL,
    "precision_de_l_altitude_moyenne" TEXT NULL,
    "hauteur_d_eau_maximale" DOUBLE PRECISION NULL,
    "mode_d_obtention_de_la_hauteur" TEXT NULL,
    "commentaire_sur_l_objet_hydro" TEXT NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_plan_d_eau" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_point_de_repere" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "route" TEXT NULL,
    "numero" TEXT NULL,
    "abscisse" INTEGER NULL,
    "ordre" DOUBLE PRECISION NULL,
    "cote" TEXT NULL,
    "statut" TEXT NULL,
    "type_de_pr" TEXT NULL,
    "libelle" TEXT NULL,
    "identifiant_de_section" TEXT NULL,
    "code_insee_du_departement" TEXT NULL,
    "lien_vers_route_nommee" VARCHAR(24) NULL,
    "gestionnaire" TEXT NULL,
    "geom" geometry(POINT,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_point_de_repere" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_point_du_reseau" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "nature_detaillee" TEXT NULL,
    "altitude" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "insee_commune" TEXT NULL,
    "identifiant_voie_ban" TEXT NULL,
    "id_ban_odonyme" TEXT NULL,
    "geom" geometry(POINTZ,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_point_du_reseau" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_poste_de_transformation" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "importance" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "geom" geometry(MULTIPOLYGONZ,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_poste_de_transformation" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_pylone" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "etat_de_l_objet" TEXT NULL,
    "numero" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "hauteur" DOUBLE PRECISION NULL,
    "geom" geometry(POINTZ,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_pylone" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_region" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nom_officiel" TEXT NULL,
    "code_insee" TEXT NULL,
    "code_siren" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "liens_vers_autorite_administrative" TEXT NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_region" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_reservoir" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "altitude_minimale_sol" DOUBLE PRECISION NULL,
    "altitude_minimale_toit" DOUBLE PRECISION NULL,
    "hauteur" DOUBLE PRECISION NULL,
    "altitude_maximale_toit" DOUBLE PRECISION NULL,
    "altitude_maximale_sol" DOUBLE PRECISION NULL,
    "origine_du_batiment" TEXT NULL,
    "volume" DOUBLE PRECISION NULL,
    "geom" geometry(MULTIPOLYGONZ,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_reservoir" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_route_numerotee_ou_nommee" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "type_de_route" TEXT NULL,
    "numero" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "gestionnaire" TEXT NULL,
    "geom" geometry(MULTILINESTRING,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_route_numerotee_ou_nommee" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_section_de_points_de_repere" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "identifiant_de_section" TEXT NULL,
    "numero_de_route" TEXT NULL,
    "gestionnaire" TEXT NULL,
    "lien_vers_route_nommee" VARCHAR(24) NULL,
    "code_insee_du_departement" TEXT NULL,
    "cote" TEXT NULL,
    "sources" TEXT NULL,
    "date_de_confirmation" DATE NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "geom" geometry(LINESTRING,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_section_de_points_de_repere" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_surface_hydrographique" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "code_hydrographique" TEXT NULL,
    "code_du_pays" TEXT NULL,
    "nature" TEXT NULL,
    "position_par_rapport_au_sol" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "mode_d_obtention_des_coordonnees" TEXT NULL,
    "mode_d_obtention_de_l_altitude" TEXT NULL,
    "statut" TEXT NULL,
    "persistance" TEXT NULL,
    "salinite" BOOLEAN NULL,
    "origine" TEXT NULL,
    "commentaire_sur_l_objet_hydro" TEXT NULL,
    "liens_vers_plan_d_eau" TEXT NULL,
    "liens_vers_cours_d_eau" TEXT NULL,
    "lien_vers_entite_de_transition" VARCHAR(24) NULL,
    "cpx_toponyme_de_plan_d_eau" TEXT NULL,
    "cpx_toponyme_de_cours_d_eau" TEXT NULL,
    "cpx_toponyme_d_entite_de_transition" TEXT NULL,
    "geom" geometry(MULTIPOLYGONZ,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_surface_hydrographique" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_terrain_de_sport" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "nature_detaillee" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "geom" geometry(MULTIPOLYGONZ,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_terrain_de_sport" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_toponymie" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "classe_de_l_objet" TEXT NULL,
    "nature_de_l_objet" TEXT NULL,
    "nature_detaillee_de_l_objet" TEXT NULL,
    "graphie_du_toponyme" TEXT NULL,
    "source_du_toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "date_du_toponyme" DATE NULL,
    "langue_du_toponyme" TEXT NULL,
    "cleabs_de_l_objet" VARCHAR(24) NULL,
    "geom" geometry(POINT,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_toponymie" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_transport_par_cable" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "importance" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "geom" geometry(LINESTRINGZ,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_transport_par_cable" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_troncon_de_route" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "nom_collaboratif_gauche" TEXT NULL,
    "nom_collaboratif_droite" TEXT NULL,
    "importance" TEXT NULL,
    "fictif" BOOLEAN NULL,
    "position_par_rapport_au_sol" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "nombre_de_voies" INTEGER NULL,
    "largeur_de_chaussee" DOUBLE PRECISION NULL,
    "itineraire_vert" BOOLEAN NULL,
    "prive" BOOLEAN NULL,
    "sens_de_circulation" TEXT NULL,
    "reserve_aux_bus" TEXT NULL,
    "urbain" BOOLEAN NULL,
    "vitesse_moyenne_vl" INTEGER NULL,
    "acces_vehicule_leger" TEXT NULL,
    "acces_pieton" TEXT NULL,
    "periode_de_fermeture" TEXT NULL,
    "nature_de_la_restriction" TEXT NULL,
    "restriction_de_hauteur" DOUBLE PRECISION NULL,
    "restriction_de_poids_total" DOUBLE PRECISION NULL,
    "restriction_de_poids_par_essieu" DOUBLE PRECISION NULL,
    "restriction_de_largeur" DOUBLE PRECISION NULL,
    "restriction_de_longueur" DOUBLE PRECISION NULL,
    "matieres_dangereuses_interdites" BOOLEAN NULL,
    "borne_debut_gauche" TEXT NULL,
    "borne_debut_droite" TEXT NULL,
    "borne_fin_gauche" TEXT NULL,
    "borne_fin_droite" TEXT NULL,
    "insee_commune_gauche" TEXT NULL,
    "insee_commune_droite" TEXT NULL,
    "alias_gauche" TEXT NULL,
    "alias_droit" TEXT NULL,
    "date_de_mise_en_service" DATE NULL,
    "liens_vers_route_nommee" TEXT NULL,
    "liens_vers_itineraire_autre" TEXT NULL,
    "cpx_numero" TEXT NULL,
    "cpx_numero_route_europeenne" TEXT NULL,
    "cpx_classement_administratif" TEXT NULL,
    "cpx_gestionnaire" TEXT NULL,
    "cpx_toponyme_route_nommee" TEXT NULL,
    "cpx_toponyme_itineraire_cyclable" TEXT NULL,
    "cpx_toponyme_voie_verte" TEXT NULL,
    "cpx_nature_itineraire_autre" TEXT NULL,
    "cpx_toponyme_itineraire_autre" TEXT NULL,
    "delestage" BOOLEAN NULL,
    "source_voie_ban_gauche" TEXT NULL,
    "source_voie_ban_droite" TEXT NULL,
    "nom_voie_ban_gauche" TEXT NULL,
    "nom_voie_ban_droite" TEXT NULL,
    "lieux_dits_ban_gauche" TEXT NULL,
    "lieux_dits_ban_droite" TEXT NULL,
    "identifiant_voie_ban_gauche" TEXT NULL,
    "identifiant_voie_ban_droite" TEXT NULL,
    "sens_amenagement_cyclable_gauche" TEXT NULL,
    "sens_amenagement_cyclable_droit" TEXT NULL,
    "amenagement_cyclable_gauche" TEXT NULL,
    "amenagement_cyclable_droit" TEXT NULL,
    "aire_de_retournement_dfci" TEXT NULL,
    "gabarit_dfci" TEXT NULL,
    "impasse_dfci" BOOLEAN NULL,
    "nature_detaillee_dfci" TEXT NULL,
    "ouvrage_d_art_limitant_dfci" BOOLEAN NULL,
    "pente_maximale_dfci" INTEGER NULL,
    "piste_dfci" BOOLEAN NULL,
    "piste_dfci_debroussaillee" BOOLEAN NULL,
    "piste_dfci_fosses" TEXT NULL,
    "sens_de_circulation_dfci" TEXT NULL,
    "tout_terrain_dfci" BOOLEAN NULL,
    "vitesse_moyenne_dfci" INTEGER NULL,
    "zone_de_croisement_dfci" TEXT NULL,
    "categorie_dfci" TEXT NULL,
    "vitesse_collaborative" INTEGER NULL,
    "id_ban_odonyme_droite" TEXT NULL,
    "id_ban_odonyme_gauche" TEXT NULL,
    "geom" geometry(LINESTRING,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_troncon_de_route" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_troncon_de_voie_ferree" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "position_par_rapport_au_sol" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "electrifie" BOOLEAN NULL,
    "largeur" TEXT NULL,
    "nombre_de_voies" INTEGER NULL,
    "usage" TEXT NULL,
    "vitesse_maximale" INTEGER NULL,
    "liens_vers_voie_ferree_nommee" TEXT NULL,
    "cpx_toponyme" TEXT NULL,
    "geom" geometry(LINESTRINGZ,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_troncon_de_voie_ferree" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_troncon_hydrographique" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "code_hydrographique" TEXT NULL,
    "code_du_pays" TEXT NULL,
    "nature" TEXT NULL,
    "fictif" BOOLEAN NULL,
    "etat_de_l_objet" TEXT NULL,
    "position_par_rapport_au_sol" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "mode_d_obtention_des_coordonnees" TEXT NULL,
    "mode_d_obtention_de_l_altitude" TEXT NULL,
    "statut" TEXT NULL,
    "persistance" TEXT NULL,
    "fosse" BOOLEAN NULL,
    "navigabilite" BOOLEAN NULL,
    "salinite" BOOLEAN NULL,
    "numero_d_ordre" TEXT NULL,
    "strategie_de_classement" TEXT NULL,
    "origine" TEXT NULL,
    "perimetre_d_utilisation_ou_origine" TEXT NULL,
    "sens_de_l_ecoulement" TEXT NULL,
    "reseau_principal_coulant" BOOLEAN NULL,
    "trace_connu" BOOLEAN NULL,
    "classe_de_largeur" TEXT NULL,
    "type_de_bras" TEXT NULL,
    "commentaire_sur_l_objet_hydro" TEXT NULL,
    "code_du_cours_d_eau_bdcarthage" TEXT NULL,
    "inventaire_police_de_l_eau" TEXT NULL,
    "identifiant_police_de_l_eau" TEXT NULL,
    "liens_vers_cours_d_eau" TEXT NULL,
    "lien_vers_noeud_hydrographique_ini" VARCHAR(24) NULL,
    "lien_vers_noeud_hydrographique_fin" VARCHAR(24) NULL,
    "liens_vers_surface_hydrographique" TEXT NULL,
    "lien_vers_entite_de_transition" VARCHAR(24) NULL,
    "cpx_toponyme_de_cours_d_eau" TEXT NULL,
    "cpx_toponyme_d_entite_de_transition" TEXT NULL,
    "geom" geometry(LINESTRINGZ,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_troncon_hydrographique" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_voie_ferree_nommee" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "geom" geometry(MULTILINESTRING,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_voie_ferree_nommee" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_voie_nommee" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "identifiant_voie_ban" TEXT NULL,
    "nom_voie_ban" TEXT NULL,
    "insee_commune" TEXT NULL,
    "nom_commune" TEXT NULL,
    "source_voie_ban" TEXT NULL,
    "nom_collaboratif" TEXT NULL,
    "type_voie" TEXT NULL,
    "mot_directeur" TEXT NULL,
    "lieux_dits_ban" TEXT NULL,
    "liens_vers_supports" TEXT NULL,
    "insee_communes_deleguees_ban" TEXT NULL,
    "noms_communes_deleguees_ban" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "nom_normalise" TEXT NULL,
    "id_ban_odonyme" TEXT NULL,
    "geom" geometry(MULTILINESTRING,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_voie_nommee" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_zone_d_activite_ou_d_interet" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "categorie" TEXT NULL,
    "nature" TEXT NULL,
    "nature_detaillee" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "importance" TEXT NULL,
    "fictif" BOOLEAN NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "insee_commune" TEXT NULL,
    "commune" TEXT NULL,
    "adresse_postale" TEXT NULL,
    "identifiant_voie_ban" TEXT NULL,
    "nom_commercial" TEXT NULL,
    "id_ban_odonyme" TEXT NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_zone_d_activite_ou_d_interet" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_zone_d_estran" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_zone_d_estran" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_zone_d_habitation" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "nature_detaillee" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "importance" TEXT NULL,
    "fictif" BOOLEAN NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "insee_commune" TEXT NULL,
    "commune" TEXT NULL,
    "identifiant_voie_ban" TEXT NULL,
    "id_ban_odonyme" TEXT NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_zone_d_habitation" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."bdt_zone_de_vegetation" (
    "snapshot_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" TEXT NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "nature" TEXT NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "source_silver_id" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."bdt_zone_de_vegetation" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."cad_batiment" (
    "snapshot_id" UUID NOT NULL,
    "type" VARCHAR(2) NOT NULL,
    "nom" VARCHAR(38) NULL,
    "commune" VARCHAR(5) NOT NULL,
    "created" DATE NOT NULL,
    "updated" DATE NOT NULL,
    "geom" geometry(MultiPolygon,4326) NOT NULL,
    "geometry_was_repaired" BOOLEAN DEFAULT False NOT NULL,
    "geometry_validity_reason" TEXT NULL,
    "source_silver_id" BIGINT NOT NULL,
    "source_row_number" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."cad_batiment" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."cad_communes" (
    "commune_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "snapshot_id" UUID NOT NULL,
    "code_insee" VARCHAR(5) NOT NULL,
    "id_ban_commune" VARCHAR NULL,
    "nom_commune" VARCHAR(30) NULL,
    "created_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL,
    "updated_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "gold"."cad_communes" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."cad_feuille" (
    "snapshot_id" UUID NOT NULL,
    "id" VARCHAR(12) NOT NULL,
    "commune" VARCHAR(5) NOT NULL,
    "prefixe" VARCHAR(3) NOT NULL,
    "section" VARCHAR(2) NOT NULL,
    "numero" VARCHAR(2) NOT NULL,
    "qualite" VARCHAR(2) NOT NULL,
    "mode_confection" VARCHAR(2) NOT NULL,
    "echelle" INTEGER NOT NULL,
    "created" DATE NOT NULL,
    "updated" DATE NOT NULL,
    "geom" geometry(MultiPolygon,4326) NOT NULL,
    "geometry_was_repaired" BOOLEAN DEFAULT False NOT NULL,
    "geometry_validity_reason" TEXT NULL,
    "source_silver_id" BIGINT NOT NULL,
    "source_row_number" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."cad_feuille" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."cad_lieu_dit" (
    "snapshot_id" UUID NOT NULL,
    "nom" VARCHAR(89) NOT NULL,
    "commune" VARCHAR(5) NOT NULL,
    "created" DATE NOT NULL,
    "updated" DATE NOT NULL,
    "geom" geometry(MultiPolygon,4326) NOT NULL,
    "geometry_was_repaired" BOOLEAN DEFAULT False NOT NULL,
    "geometry_validity_reason" TEXT NULL,
    "source_silver_id" BIGINT NOT NULL,
    "source_row_number" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."cad_lieu_dit" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."cad_parcelle" (
    "snapshot_id" UUID NOT NULL,
    "id" VARCHAR NOT NULL,
    "commune" VARCHAR NULL,
    "prefixe" VARCHAR NULL,
    "section" VARCHAR NULL,
    "numero" VARCHAR NULL,
    "contenance" INTEGER NULL,
    "arpente" BOOLEAN NULL,
    "created" DATE NULL,
    "updated" DATE NULL,
    "geom" geometry(MultiPolygon,4326) NOT NULL,
    "geometry_was_repaired" BOOLEAN DEFAULT False NOT NULL,
    "geometry_validity_reason" TEXT NULL,
    "source_silver_id" BIGINT NOT NULL,
    "source_row_number" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."cad_parcelle" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."cad_prefixe_section" (
    "snapshot_id" UUID NOT NULL,
    "id" VARCHAR(8) NOT NULL,
    "commune" VARCHAR(5) NOT NULL,
    "prefixe" VARCHAR(3) NOT NULL,
    "geom" geometry(MultiPolygon,4326) NOT NULL,
    "geometry_was_repaired" BOOLEAN DEFAULT False NOT NULL,
    "geometry_validity_reason" TEXT NULL,
    "source_silver_id" BIGINT NOT NULL,
    "source_row_number" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."cad_prefixe_section" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."cad_section" (
    "snapshot_id" UUID NOT NULL,
    "id" VARCHAR(10) NOT NULL,
    "commune" VARCHAR(5) NOT NULL,
    "prefixe" VARCHAR(3) NOT NULL,
    "code" VARCHAR(2) NOT NULL,
    "created" DATE NOT NULL,
    "updated" DATE NOT NULL,
    "geom" geometry(MultiPolygon,4326) NOT NULL,
    "geometry_was_repaired" BOOLEAN DEFAULT False NOT NULL,
    "geometry_validity_reason" TEXT NULL,
    "source_silver_id" BIGINT NOT NULL,
    "source_row_number" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."cad_section" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "gold"."cad_subdivision_fiscale" (
    "snapshot_id" UUID NOT NULL,
    "parcelle" VARCHAR(14) NULL,
    "lettre" VARCHAR(3) NULL,
    "created" DATE NOT NULL,
    "updated" DATE NOT NULL,
    "geom" geometry(MultiPolygon,4326) NOT NULL,
    "geometry_was_repaired" BOOLEAN DEFAULT False NOT NULL,
    "geometry_validity_reason" TEXT NULL,
    "source_silver_id" BIGINT NOT NULL,
    "source_row_number" BIGINT NOT NULL
);
-- ALTER TABLE "gold"."cad_subdivision_fiscale" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "meta"."acquisition" (
    "acquisition_id" UUID NOT NULL,
    "source_name" VARCHAR(100) NOT NULL,
    "vintage" VARCHAR(100) NULL,
    "scope_type" VARCHAR(30) NOT NULL,
    "scope_codes" JSONB NOT NULL,
    "acquisition_status" VARCHAR(20) NOT NULL,
    "started_at" TIMESTAMPTZ NOT NULL,
    "completed_at" TIMESTAMPTZ NULL,
    "manifest_path" TEXT NULL,
    "error_message" TEXT NULL,
    "created_at" TIMESTAMPTZ DEFAULT now() NOT NULL
);
-- ALTER TABLE "meta"."acquisition" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "meta"."acquisition_dataset" (
    "acquisition_dataset_id" BIGINT GENERATED ALWAYS AS IDENTITY NOT NULL,
    "acquisition_id" UUID NOT NULL,
    "dataset_version_id" BIGINT NULL,
    "resource_name" VARCHAR(100) NOT NULL,
    "country_code" CHAR(2) NOT NULL,
    "scope_type" VARCHAR(30) NOT NULL,
    "scope_code" VARCHAR(100) NOT NULL,
    "acquisition_status" VARCHAR(20) NOT NULL,
    "source_url" TEXT NOT NULL,
    "sha256" CHAR(64) NULL,
    "file_size_bytes" BIGINT NULL,
    "bronze_path" TEXT NULL,
    "attempts" INTEGER DEFAULT 0 NOT NULL,
    "acquired_at" TIMESTAMPTZ NULL,
    "error_message" TEXT NULL
);
-- ALTER TABLE "meta"."acquisition_dataset" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "meta"."content_object" (
    "sha256" CHAR(64) NOT NULL,
    "storage_path" TEXT NOT NULL,
    "file_size_bytes" BIGINT NOT NULL,
    "compression" VARCHAR(20) NULL,
    "created_at" TIMESTAMPTZ DEFAULT now() NOT NULL
);
-- ALTER TABLE "meta"."content_object" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "meta"."dataset_version" (
    "dataset_version_id" BIGINT GENERATED ALWAYS AS IDENTITY NOT NULL,
    "source_name" VARCHAR(100) NOT NULL,
    "vintage" VARCHAR(100) NOT NULL,
    "file_format" VARCHAR(30) NOT NULL,
    "compression" VARCHAR(20) NULL,
    "content_hash" CHAR(64) NOT NULL,
    "file_size_bytes" BIGINT NOT NULL,
    "bronze_path" TEXT NOT NULL,
    "created_at" TIMESTAMPTZ DEFAULT now() NOT NULL,
    "resource_name" VARCHAR(100) NOT NULL,
    "country_code" CHAR(2) NOT NULL,
    "scope_type" VARCHAR(30) NOT NULL,
    "scope_code" VARCHAR(100) NOT NULL
);
-- ALTER TABLE "meta"."dataset_version" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "meta"."gold_snapshot" (
    "snapshot_id" UUID NOT NULL,
    "domain_name" VARCHAR(100) NOT NULL,
    "publication_name" VARCHAR(150) NOT NULL,
    "scope_type" VARCHAR(50) NOT NULL,
    "scope_key" VARCHAR(250) NOT NULL,
    "vintage" DATE NULL,
    "status" VARCHAR(20) NOT NULL,
    "started_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL,
    "completed_at" TIMESTAMPTZ NULL,
    "published_at" TIMESTAMPTZ NULL,
    "error_message" TEXT NULL,
    "definition_version" VARCHAR(100) NOT NULL,
    "definition_hash" CHAR(64) NOT NULL,
    "source_fingerprint" CHAR(64) NOT NULL,
    "definition_config" JSONB NOT NULL
);
-- ALTER TABLE "meta"."gold_snapshot" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "meta"."gold_snapshot_control" (
    "domain_name" VARCHAR(100) NOT NULL,
    "publication_name" VARCHAR(150) NOT NULL,
    "scope_type" VARCHAR(50) NOT NULL,
    "scope_key" VARCHAR(250) NOT NULL,
    "active_snapshot_id" UUID NULL
);
-- ALTER TABLE "meta"."gold_snapshot_control" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "meta"."gold_snapshot_object" (
    "snapshot_id" UUID NOT NULL,
    "object_name" VARCHAR(150) NOT NULL,
    "records_written" BIGINT DEFAULT 0 NOT NULL,
    "records_rejected" BIGINT DEFAULT 0 NOT NULL,
    "records_repaired" BIGINT DEFAULT 0 NOT NULL,
    "created_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "meta"."gold_snapshot_object" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "meta"."gold_snapshot_source" (
    "snapshot_id" UUID NOT NULL,
    "resource_name" VARCHAR(150) NOT NULL,
    "source_name" VARCHAR(150) NOT NULL,
    "execution_id" UUID NOT NULL,
    "dataset_version_id" BIGINT NOT NULL,
    "content_hash" CHAR(64) NOT NULL,
    "records_read" BIGINT NOT NULL,
    "records_loaded" BIGINT NOT NULL,
    "created_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "meta"."gold_snapshot_source" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "meta"."ingestion_execution" (
    "execution_id" UUID NOT NULL,
    "acquisition_dataset_id" BIGINT NULL,
    "source_url" TEXT NOT NULL,
    "source_filename" VARCHAR(255) NOT NULL,
    "source_sha256" CHAR(64) NOT NULL,
    "file_size_bytes" BIGINT NOT NULL,
    "started_at" TIMESTAMPTZ NOT NULL,
    "completed_at" TIMESTAMPTZ NULL,
    "records_read" BIGINT DEFAULT 0 NOT NULL,
    "records_loaded" BIGINT DEFAULT 0 NOT NULL,
    "status" VARCHAR(20) DEFAULT 'RUNNING' NOT NULL,
    "error_message" TEXT NULL
);
-- ALTER TABLE "meta"."ingestion_execution" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_adresse_ban" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "numero" INTEGER NULL,
    "suffixe" TEXT NULL,
    "identifiant_voie" TEXT NULL,
    "nom_voie" TEXT NULL,
    "insee_commune" TEXT NULL,
    "nom_commune" TEXT NULL,
    "insee_commune_deleguee" TEXT NULL,
    "nom_commune_deleguee" TEXT NULL,
    "type_position" TEXT NULL,
    "lieu_dit" TEXT NULL,
    "source_adresse" TEXT NULL,
    "certification_commune" BOOLEAN NULL,
    "parcelles_cadastrales" TEXT NULL,
    "identifiant_adresse" TEXT NULL,
    "cle_d_interoperabilite" TEXT NULL,
    "geom" geometry(POINT,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_adresse_ban" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_aerodrome" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "categorie" TEXT NULL,
    "nature" TEXT NULL,
    "usage" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "fictif" BOOLEAN NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "altitude" DOUBLE PRECISION NULL,
    "code_icao" TEXT NULL,
    "code_iata" TEXT NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_aerodrome" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_arrondissement" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nom_officiel" TEXT NULL,
    "code_insee_de_l_arrondissement" TEXT NULL,
    "numero_de_l_arrondissement" TEXT NULL,
    "code_insee_du_departement" TEXT NULL,
    "code_insee_de_la_region" TEXT NULL,
    "liens_vers_autorite_administrative" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_arrondissement" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_bassin_versant_topographique" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "liens_vers_cours_d_eau_principal" TEXT NULL,
    "code_bdcarthage" TEXT NULL,
    "code_du_bassin_hydrographique" TEXT NULL,
    "commentaire_sur_l_objet_hydro" TEXT NULL,
    "origine" TEXT NULL,
    "bassin_fluvial" TEXT NULL,
    "statut" TEXT NULL,
    "mode_d_obtention_des_coordonnees" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "sources" TEXT NULL,
    "date_de_confirmation" DATE NULL,
    "date_d_apparition" DATE NULL,
    "date_modification" TIMESTAMP NULL,
    "date_creation" TIMESTAMP NULL,
    "libelle_du_bassin_hydrographique" TEXT NULL,
    "toponyme" TEXT NULL,
    "code_hydrographique" TEXT NULL,
    "cleabs" VARCHAR(24) NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_bassin_versant_topographique" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_batiment" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "usage_1" TEXT NULL,
    "usage_2" TEXT NULL,
    "construction_legere" BOOLEAN NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "nombre_de_logements" INTEGER NULL,
    "nombre_d_etages" INTEGER NULL,
    "materiaux_des_murs" TEXT NULL,
    "materiaux_de_la_toiture" TEXT NULL,
    "hauteur" DOUBLE PRECISION NULL,
    "altitude_minimale_sol" DOUBLE PRECISION NULL,
    "altitude_minimale_toit" DOUBLE PRECISION NULL,
    "altitude_maximale_toit" DOUBLE PRECISION NULL,
    "altitude_maximale_sol" DOUBLE PRECISION NULL,
    "origine_du_batiment" TEXT NULL,
    "appariement_fichiers_fonciers" TEXT NULL,
    "identifiants_rnb" TEXT NULL,
    "geom" geometry(MULTIPOLYGONZ,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_batiment" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_batiment_rnb_lien_bdtopo" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "identifiant_rnb" TEXT NULL,
    "liens_vers_batiment" TEXT NULL,
    "informations_rnb" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "geom" geometry(POINT,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_batiment_rnb_lien_bdtopo" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_canalisation" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "position_par_rapport_au_sol" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "geom" geometry(LINESTRINGZ,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_canalisation" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_canton" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nom_officiel" TEXT NULL,
    "numero_du_canton" TEXT NULL,
    "code_insee" TEXT NULL,
    "code_insee_du_departement" TEXT NULL,
    "code_insee_de_la_region" TEXT NULL,
    "composition_du_canton" TEXT NULL,
    "codes_insee_des_arrondissements" TEXT NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_canton" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_cimetiere" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "nature_detaillee" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "importance" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "geom" geometry(MULTIPOLYGONZ,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_cimetiere" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_collectivite_territoriale" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nom_officiel" TEXT NULL,
    "code_insee" TEXT NULL,
    "code_insee_de_la_region" TEXT NULL,
    "code_siren" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "liens_vers_autorite_administrative" TEXT NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_collectivite_territoriale" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_commune" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" TEXT NULL,
    "code_insee" TEXT NULL,
    "code_insee_du_canton" TEXT NULL,
    "code_insee_de_l_arrondissement" TEXT NULL,
    "code_insee_de_la_collectivite_terr" TEXT NULL,
    "code_insee_du_departement" TEXT NULL,
    "code_insee_de_la_region" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "code_postal" TEXT NULL,
    "nom_officiel" TEXT NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL,
    "population" INTEGER NULL,
    "superficie_cadastrale" INTEGER NULL,
    "chef_lieu_d_arrondissement" BOOLEAN NULL,
    "chef_lieu_de_collectivite_terr" BOOLEAN NULL,
    "chef_lieu_de_departement" BOOLEAN NULL,
    "chef_lieu_de_region" BOOLEAN NULL,
    "capitale_d_etat" BOOLEAN NULL,
    "date_du_recensement" DATE NULL,
    "organisme_recenseur" TEXT NULL,
    "code_siren" TEXT NULL,
    "codes_siren_des_epci" TEXT NULL,
    "lien_vers_chef_lieu" VARCHAR(24) NULL,
    "liens_vers_autorite_administrative" TEXT NULL
);
-- ALTER TABLE "silver"."bdt_commune" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_commune_associee_ou_deleguee" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nom_officiel" TEXT NULL,
    "code_insee" TEXT NULL,
    "code_insee_de_la_commune_de_rattach" TEXT NULL,
    "nature" TEXT NULL,
    "code_siren" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "code_postal" TEXT NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL,
    "lien_vers_chef_lieu" VARCHAR(24) NULL,
    "liens_vers_autorite_administrative" TEXT NULL,
    "population" INTEGER NULL
);
-- ALTER TABLE "silver"."bdt_commune_associee_ou_deleguee" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_construction_lineaire" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "nature_detaillee" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "importance" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "geom" geometry(LINESTRINGZ,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_construction_lineaire" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_construction_ponctuelle" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "nature_detaillee" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "importance" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "hauteur" DOUBLE PRECISION NULL,
    "geom" geometry(POINTZ,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_construction_ponctuelle" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_construction_surfacique" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "nature_detaillee" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "importance" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "geom" geometry(MULTIPOLYGONZ,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_construction_surfacique" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_cours_d_eau" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "code_hydrographique" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "importance" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "statut" TEXT NULL,
    "influence_de_la_maree" BOOLEAN NULL,
    "caractere_permanent" BOOLEAN NULL,
    "commentaire_sur_l_objet_hydro" TEXT NULL,
    "geom" geometry(MULTILINESTRING,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_cours_d_eau" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_departement" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nom_officiel" TEXT NULL,
    "code_insee" TEXT NULL,
    "code_insee_de_la_region" TEXT NULL,
    "code_siren" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "liens_vers_autorite_administrative" TEXT NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_departement" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_detail_hydrographique" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "nature_detaillee" TEXT NULL,
    "persistance" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "importance" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "insee_commune" TEXT NULL,
    "identifiant_voie_ban" TEXT NULL,
    "id_ban_odonyme" TEXT NULL,
    "geom" geometry(POINT,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_detail_hydrographique" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_detail_orographique" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "nature_detaillee" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "importance" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "insee_commune" TEXT NULL,
    "identifiant_voie_ban" TEXT NULL,
    "id_ban_odonyme" TEXT NULL,
    "geom" geometry(POINT,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_detail_orographique" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_epci" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nom_officiel" TEXT NULL,
    "code_siren" TEXT NULL,
    "nature" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "codes_insee_des_communes_membres" TEXT NULL,
    "codes_insee_des_departements_membres" TEXT NULL,
    "liens_vers_autorite_administrative" TEXT NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_epci" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_equipement_de_transport" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "nature_detaillee" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "nom_commercial" TEXT NULL,
    "importance" TEXT NULL,
    "numero" TEXT NULL,
    "fictif" BOOLEAN NULL,
    "adresse_postale" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "insee_commune" TEXT NULL,
    "commune" TEXT NULL,
    "identifiant_voie_ban" TEXT NULL,
    "id_ban_odonyme" TEXT NULL,
    "geom" geometry(MULTIPOLYGONZ,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_equipement_de_transport" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_erp" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "id_reference" TEXT NULL,
    "categorie" TEXT NULL,
    "type_principal" TEXT NULL,
    "types_secondaires" TEXT NULL,
    "activite_principale" TEXT NULL,
    "activites_secondaires" TEXT NULL,
    "libelle" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "public" BOOLEAN NULL,
    "ouvert" BOOLEAN NULL,
    "capacite_d_accueil_du_public" INTEGER NULL,
    "capacite_d_hebergement" INTEGER NULL,
    "origine_de_la_geometrie" TEXT NULL,
    "type_de_localisation" TEXT NULL,
    "validation_ign" BOOLEAN NULL,
    "insee_commune" TEXT NULL,
    "numero_siret" TEXT NULL,
    "adresse_numero" TEXT NULL,
    "adresse_indice_de_repetition" TEXT NULL,
    "adresse_designation_de_l_entree" TEXT NULL,
    "adresse_nom_1" TEXT NULL,
    "adresse_nom_2" TEXT NULL,
    "code_postal" TEXT NULL,
    "liens_vers_batiment" TEXT NULL,
    "liens_vers_enceinte" TEXT NULL,
    "geom" geometry(POINT,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_erp" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_foret_publique" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "importance" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_foret_publique" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_haie" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "hauteur" INTEGER NULL,
    "largeur" INTEGER NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "geom" geometry(LINESTRING,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_haie" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_itineraire_autre" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "nature_detaillee" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "numero" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "geom" geometry(MULTILINESTRING,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_itineraire_autre" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_lien_adresse_vers_bdtopo" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "identifiant_adresse" TEXT NULL,
    "cle_d_interoperabilite" TEXT NULL,
    "numero" INTEGER NULL,
    "suffixe" TEXT NULL,
    "nom_voie" TEXT NULL,
    "insee_commune" TEXT NULL,
    "nom_commune" TEXT NULL,
    "type_position" TEXT NULL,
    "lieu_dit" TEXT NULL,
    "cote" TEXT NULL,
    "type_lien" TEXT NULL,
    "lien_vers_objet_support" VARCHAR(24) NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "geom" geometry(LINESTRING,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_lien_adresse_vers_bdtopo" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_lieu_dit_non_habite" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "importance" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "insee_commune" TEXT NULL,
    "identifiant_voie_ban" TEXT NULL,
    "id_ban_odonyme" TEXT NULL,
    "geom" geometry(POINT,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_lieu_dit_non_habite" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_ligne_electrique" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "voltage" TEXT NULL,
    "gestionnaire" TEXT NULL,
    "siren_gestionnaire" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "geom" geometry(LINESTRINGZ,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_ligne_electrique" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_ligne_orographique" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "geom" geometry(LINESTRINGZ,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_ligne_orographique" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_limite_terre_mer" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "code_hydrographique" TEXT NULL,
    "code_du_pays" TEXT NULL,
    "type_de_limite" TEXT NULL,
    "niveau" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "mode_d_obtention_des_coordonnees" TEXT NULL,
    "statut" TEXT NULL,
    "origine" TEXT NULL,
    "commentaire_sur_l_objet_hydro" TEXT NULL,
    "geom" geometry(LINESTRING,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_limite_terre_mer" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_noeud_hydrographique" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "code_hydrographique" TEXT NULL,
    "code_du_pays" TEXT NULL,
    "categorie" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "mode_d_obtention_des_coordonnees" TEXT NULL,
    "mode_d_obtention_de_l_altitude" TEXT NULL,
    "statut" TEXT NULL,
    "commentaire_sur_l_objet_hydro" TEXT NULL,
    "liens_vers_cours_d_eau_amont" TEXT NULL,
    "liens_vers_cours_d_eau_aval" TEXT NULL,
    "geom" geometry(POINTZ,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_noeud_hydrographique" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_non_communication" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "lien_vers_troncon_entree" VARCHAR(24) NULL,
    "liens_vers_troncon_sortie" TEXT NULL,
    "geom" geometry(POINT,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_non_communication" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_parc_ou_reserve" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "nature_detaillee" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "fictif" BOOLEAN NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_parc_ou_reserve" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_piste_d_aerodrome" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "fonction" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "geom" geometry(MULTIPOLYGONZ,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_piste_d_aerodrome" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_plan_d_eau" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "code_hydrographique" TEXT NULL,
    "nature" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "importance" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "statut" TEXT NULL,
    "influence_de_la_maree" BOOLEAN NULL,
    "caractere_permanent" BOOLEAN NULL,
    "altitude_moyenne" DOUBLE PRECISION NULL,
    "referentiel_de_l_altitude_moyenne" TEXT NULL,
    "mode_d_obtention_de_l_altitude_moy" TEXT NULL,
    "precision_de_l_altitude_moyenne" TEXT NULL,
    "hauteur_d_eau_maximale" DOUBLE PRECISION NULL,
    "mode_d_obtention_de_la_hauteur" TEXT NULL,
    "commentaire_sur_l_objet_hydro" TEXT NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_plan_d_eau" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_point_de_repere" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "route" TEXT NULL,
    "numero" TEXT NULL,
    "abscisse" INTEGER NULL,
    "ordre" DOUBLE PRECISION NULL,
    "cote" TEXT NULL,
    "statut" TEXT NULL,
    "type_de_pr" TEXT NULL,
    "libelle" TEXT NULL,
    "identifiant_de_section" TEXT NULL,
    "code_insee_du_departement" TEXT NULL,
    "lien_vers_route_nommee" VARCHAR(24) NULL,
    "gestionnaire" TEXT NULL,
    "geom" geometry(POINT,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_point_de_repere" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_point_du_reseau" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "nature_detaillee" TEXT NULL,
    "altitude" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "insee_commune" TEXT NULL,
    "identifiant_voie_ban" TEXT NULL,
    "id_ban_odonyme" TEXT NULL,
    "geom" geometry(POINTZ,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_point_du_reseau" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_poste_de_transformation" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "importance" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "geom" geometry(MULTIPOLYGONZ,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_poste_de_transformation" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_pylone" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "etat_de_l_objet" TEXT NULL,
    "numero" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "hauteur" DOUBLE PRECISION NULL,
    "geom" geometry(POINTZ,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_pylone" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_region" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nom_officiel" TEXT NULL,
    "code_insee" TEXT NULL,
    "code_siren" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "liens_vers_autorite_administrative" TEXT NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_region" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_reservoir" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "altitude_minimale_sol" DOUBLE PRECISION NULL,
    "altitude_minimale_toit" DOUBLE PRECISION NULL,
    "hauteur" DOUBLE PRECISION NULL,
    "altitude_maximale_toit" DOUBLE PRECISION NULL,
    "altitude_maximale_sol" DOUBLE PRECISION NULL,
    "origine_du_batiment" TEXT NULL,
    "volume" DOUBLE PRECISION NULL,
    "geom" geometry(MULTIPOLYGONZ,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_reservoir" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_route_numerotee_ou_nommee" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "type_de_route" TEXT NULL,
    "numero" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "gestionnaire" TEXT NULL,
    "geom" geometry(MULTILINESTRING,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_route_numerotee_ou_nommee" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_section_de_points_de_repere" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "identifiant_de_section" TEXT NULL,
    "numero_de_route" TEXT NULL,
    "gestionnaire" TEXT NULL,
    "lien_vers_route_nommee" VARCHAR(24) NULL,
    "code_insee_du_departement" TEXT NULL,
    "cote" TEXT NULL,
    "sources" TEXT NULL,
    "date_de_confirmation" DATE NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "geom" geometry(LINESTRING,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_section_de_points_de_repere" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_surface_hydrographique" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "code_hydrographique" TEXT NULL,
    "code_du_pays" TEXT NULL,
    "nature" TEXT NULL,
    "position_par_rapport_au_sol" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "mode_d_obtention_des_coordonnees" TEXT NULL,
    "mode_d_obtention_de_l_altitude" TEXT NULL,
    "statut" TEXT NULL,
    "persistance" TEXT NULL,
    "salinite" BOOLEAN NULL,
    "origine" TEXT NULL,
    "commentaire_sur_l_objet_hydro" TEXT NULL,
    "liens_vers_plan_d_eau" TEXT NULL,
    "liens_vers_cours_d_eau" TEXT NULL,
    "lien_vers_entite_de_transition" VARCHAR(24) NULL,
    "cpx_toponyme_de_plan_d_eau" TEXT NULL,
    "cpx_toponyme_de_cours_d_eau" TEXT NULL,
    "cpx_toponyme_d_entite_de_transition" TEXT NULL,
    "geom" geometry(MULTIPOLYGONZ,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_surface_hydrographique" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_terrain_de_sport" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "nature_detaillee" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "geom" geometry(MULTIPOLYGONZ,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_terrain_de_sport" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_toponymie" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "classe_de_l_objet" TEXT NULL,
    "nature_de_l_objet" TEXT NULL,
    "nature_detaillee_de_l_objet" TEXT NULL,
    "graphie_du_toponyme" TEXT NULL,
    "source_du_toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "date_du_toponyme" DATE NULL,
    "langue_du_toponyme" TEXT NULL,
    "cleabs_de_l_objet" VARCHAR(24) NULL,
    "geom" geometry(POINT,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_toponymie" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_transport_par_cable" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "importance" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "geom" geometry(LINESTRINGZ,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_transport_par_cable" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_troncon_de_route" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "nom_collaboratif_gauche" TEXT NULL,
    "nom_collaboratif_droite" TEXT NULL,
    "importance" TEXT NULL,
    "fictif" BOOLEAN NULL,
    "position_par_rapport_au_sol" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "nombre_de_voies" INTEGER NULL,
    "largeur_de_chaussee" DOUBLE PRECISION NULL,
    "itineraire_vert" BOOLEAN NULL,
    "prive" BOOLEAN NULL,
    "sens_de_circulation" TEXT NULL,
    "reserve_aux_bus" TEXT NULL,
    "urbain" BOOLEAN NULL,
    "vitesse_moyenne_vl" INTEGER NULL,
    "acces_vehicule_leger" TEXT NULL,
    "acces_pieton" TEXT NULL,
    "periode_de_fermeture" TEXT NULL,
    "nature_de_la_restriction" TEXT NULL,
    "restriction_de_hauteur" DOUBLE PRECISION NULL,
    "restriction_de_poids_total" DOUBLE PRECISION NULL,
    "restriction_de_poids_par_essieu" DOUBLE PRECISION NULL,
    "restriction_de_largeur" DOUBLE PRECISION NULL,
    "restriction_de_longueur" DOUBLE PRECISION NULL,
    "matieres_dangereuses_interdites" BOOLEAN NULL,
    "borne_debut_gauche" TEXT NULL,
    "borne_debut_droite" TEXT NULL,
    "borne_fin_gauche" TEXT NULL,
    "borne_fin_droite" TEXT NULL,
    "insee_commune_gauche" TEXT NULL,
    "insee_commune_droite" TEXT NULL,
    "alias_gauche" TEXT NULL,
    "alias_droit" TEXT NULL,
    "date_de_mise_en_service" DATE NULL,
    "liens_vers_route_nommee" TEXT NULL,
    "liens_vers_itineraire_autre" TEXT NULL,
    "cpx_numero" TEXT NULL,
    "cpx_numero_route_europeenne" TEXT NULL,
    "cpx_classement_administratif" TEXT NULL,
    "cpx_gestionnaire" TEXT NULL,
    "cpx_toponyme_route_nommee" TEXT NULL,
    "cpx_toponyme_itineraire_cyclable" TEXT NULL,
    "cpx_toponyme_voie_verte" TEXT NULL,
    "cpx_nature_itineraire_autre" TEXT NULL,
    "cpx_toponyme_itineraire_autre" TEXT NULL,
    "delestage" BOOLEAN NULL,
    "source_voie_ban_gauche" TEXT NULL,
    "source_voie_ban_droite" TEXT NULL,
    "nom_voie_ban_gauche" TEXT NULL,
    "nom_voie_ban_droite" TEXT NULL,
    "lieux_dits_ban_gauche" TEXT NULL,
    "lieux_dits_ban_droite" TEXT NULL,
    "identifiant_voie_ban_gauche" TEXT NULL,
    "identifiant_voie_ban_droite" TEXT NULL,
    "sens_amenagement_cyclable_gauche" TEXT NULL,
    "sens_amenagement_cyclable_droit" TEXT NULL,
    "amenagement_cyclable_gauche" TEXT NULL,
    "amenagement_cyclable_droit" TEXT NULL,
    "aire_de_retournement_dfci" TEXT NULL,
    "gabarit_dfci" TEXT NULL,
    "impasse_dfci" BOOLEAN NULL,
    "nature_detaillee_dfci" TEXT NULL,
    "ouvrage_d_art_limitant_dfci" BOOLEAN NULL,
    "pente_maximale_dfci" INTEGER NULL,
    "piste_dfci" BOOLEAN NULL,
    "piste_dfci_debroussaillee" BOOLEAN NULL,
    "piste_dfci_fosses" TEXT NULL,
    "sens_de_circulation_dfci" TEXT NULL,
    "tout_terrain_dfci" BOOLEAN NULL,
    "vitesse_moyenne_dfci" INTEGER NULL,
    "zone_de_croisement_dfci" TEXT NULL,
    "categorie_dfci" TEXT NULL,
    "vitesse_collaborative" INTEGER NULL,
    "id_ban_odonyme_droite" TEXT NULL,
    "id_ban_odonyme_gauche" TEXT NULL,
    "geom" geometry(LINESTRING,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_troncon_de_route" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_troncon_de_voie_ferree" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "position_par_rapport_au_sol" TEXT NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "electrifie" BOOLEAN NULL,
    "largeur" TEXT NULL,
    "nombre_de_voies" INTEGER NULL,
    "usage" TEXT NULL,
    "vitesse_maximale" INTEGER NULL,
    "liens_vers_voie_ferree_nommee" TEXT NULL,
    "cpx_toponyme" TEXT NULL,
    "geom" geometry(LINESTRINGZ,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_troncon_de_voie_ferree" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_troncon_hydrographique" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "code_hydrographique" TEXT NULL,
    "code_du_pays" TEXT NULL,
    "nature" TEXT NULL,
    "fictif" BOOLEAN NULL,
    "etat_de_l_objet" TEXT NULL,
    "position_par_rapport_au_sol" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "methode_d_acquisition_altimetrique" TEXT NULL,
    "precision_altimetrique" DOUBLE PRECISION NULL,
    "mode_d_obtention_des_coordonnees" TEXT NULL,
    "mode_d_obtention_de_l_altitude" TEXT NULL,
    "statut" TEXT NULL,
    "persistance" TEXT NULL,
    "fosse" BOOLEAN NULL,
    "navigabilite" BOOLEAN NULL,
    "salinite" BOOLEAN NULL,
    "numero_d_ordre" TEXT NULL,
    "strategie_de_classement" TEXT NULL,
    "origine" TEXT NULL,
    "perimetre_d_utilisation_ou_origine" TEXT NULL,
    "sens_de_l_ecoulement" TEXT NULL,
    "reseau_principal_coulant" BOOLEAN NULL,
    "trace_connu" BOOLEAN NULL,
    "classe_de_largeur" TEXT NULL,
    "type_de_bras" TEXT NULL,
    "commentaire_sur_l_objet_hydro" TEXT NULL,
    "code_du_cours_d_eau_bdcarthage" TEXT NULL,
    "inventaire_police_de_l_eau" TEXT NULL,
    "identifiant_police_de_l_eau" TEXT NULL,
    "liens_vers_cours_d_eau" TEXT NULL,
    "lien_vers_noeud_hydrographique_ini" VARCHAR(24) NULL,
    "lien_vers_noeud_hydrographique_fin" VARCHAR(24) NULL,
    "liens_vers_surface_hydrographique" TEXT NULL,
    "lien_vers_entite_de_transition" VARCHAR(24) NULL,
    "cpx_toponyme_de_cours_d_eau" TEXT NULL,
    "cpx_toponyme_d_entite_de_transition" TEXT NULL,
    "geom" geometry(LINESTRINGZ,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_troncon_hydrographique" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_voie_ferree_nommee" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "geom" geometry(MULTILINESTRING,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_voie_ferree_nommee" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_voie_nommee" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "identifiant_voie_ban" TEXT NULL,
    "nom_voie_ban" TEXT NULL,
    "insee_commune" TEXT NULL,
    "nom_commune" TEXT NULL,
    "source_voie_ban" TEXT NULL,
    "nom_collaboratif" TEXT NULL,
    "type_voie" TEXT NULL,
    "mot_directeur" TEXT NULL,
    "lieux_dits_ban" TEXT NULL,
    "liens_vers_supports" TEXT NULL,
    "insee_communes_deleguees_ban" TEXT NULL,
    "noms_communes_deleguees_ban" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "nom_normalise" TEXT NULL,
    "id_ban_odonyme" TEXT NULL,
    "geom" geometry(MULTILINESTRING,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_voie_nommee" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_zone_d_activite_ou_d_interet" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "categorie" TEXT NULL,
    "nature" TEXT NULL,
    "nature_detaillee" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "importance" TEXT NULL,
    "fictif" BOOLEAN NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "insee_commune" TEXT NULL,
    "commune" TEXT NULL,
    "adresse_postale" TEXT NULL,
    "identifiant_voie_ban" TEXT NULL,
    "nom_commercial" TEXT NULL,
    "id_ban_odonyme" TEXT NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_zone_d_activite_ou_d_interet" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_zone_d_estran" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_zone_d_estran" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_zone_d_habitation" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24) NULL,
    "nature" TEXT NULL,
    "nature_detaillee" TEXT NULL,
    "toponyme" TEXT NULL,
    "statut_du_toponyme" TEXT NULL,
    "importance" TEXT NULL,
    "fictif" BOOLEAN NULL,
    "etat_de_l_objet" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "insee_commune" TEXT NULL,
    "commune" TEXT NULL,
    "identifiant_voie_ban" TEXT NULL,
    "id_ban_odonyme" TEXT NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_zone_d_habitation" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."bdt_zone_de_vegetation" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" TEXT NULL,
    "date_d_apparition" DATE NULL,
    "date_de_confirmation" DATE NULL,
    "methode_d_acquisition_planimetrique" TEXT NULL,
    "precision_planimetrique" DOUBLE PRECISION NULL,
    "nature" TEXT NULL,
    "sources" TEXT NULL,
    "identifiants_sources" TEXT NULL,
    "date_creation" TIMESTAMP NULL,
    "date_modification" TIMESTAMP NULL,
    "geom" geometry(MULTIPOLYGON,2154) NULL,
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."bdt_zone_de_vegetation" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."cad_batiments" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "type" VARCHAR(2) NOT NULL,
    "nom" VARCHAR(38) NULL,
    "commune" VARCHAR(5) NOT NULL,
    "created" DATE NOT NULL,
    "updated" DATE NOT NULL,
    "geom" geometry(MultiPolygon,4326),
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."cad_batiments" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."cad_communes" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "id" VARCHAR(5) NOT NULL,
    "nom" VARCHAR(30) NOT NULL,
    "created" DATE NOT NULL,
    "updated" DATE NOT NULL,
    "geom" geometry(MultiPolygon,4326),
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."cad_communes" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."cad_feuilles" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "id" VARCHAR(12) NOT NULL,
    "commune" VARCHAR(5) NOT NULL,
    "prefixe" VARCHAR(3) NOT NULL,
    "section" VARCHAR(2) NOT NULL,
    "numero" VARCHAR(2) NOT NULL,
    "qualite" VARCHAR(2) NOT NULL,
    "mode_confection" VARCHAR(2) NOT NULL,
    "echelle" INTEGER NOT NULL,
    "created" DATE NOT NULL,
    "updated" DATE NOT NULL,
    "geom" geometry(MultiPolygon,4326),
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."cad_feuilles" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."cad_lieux_dits" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "nom" VARCHAR(89) NOT NULL,
    "commune" VARCHAR(5) NOT NULL,
    "created" DATE NOT NULL,
    "updated" DATE NOT NULL,
    "geom" geometry(Polygon,4326),
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."cad_lieux_dits" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."cad_parcelles" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "id" VARCHAR(14),
    "commune" VARCHAR(5),
    "prefixe" VARCHAR(3),
    "section" VARCHAR(2),
    "numero" VARCHAR(4),
    "contenance" INTEGER NULL,
    "arpente" BOOLEAN,
    "created" DATE,
    "updated" DATE,
    "geom" geometry(Polygon,4326),
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."cad_parcelles" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."cad_prefixes_sections" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "id" VARCHAR(8) NOT NULL,
    "commune" VARCHAR(5) NOT NULL,
    "prefixe" VARCHAR(3) NOT NULL,
    "geom" geometry(Geometry,4326),
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."cad_prefixes_sections" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."cad_sections" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "id" VARCHAR(10) NOT NULL,
    "commune" VARCHAR(5) NOT NULL,
    "prefixe" VARCHAR(3) NOT NULL,
    "code" VARCHAR(2) NOT NULL,
    "created" DATE NOT NULL,
    "updated" DATE NOT NULL,
    "geom" geometry(MultiPolygon,4326),
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."cad_sections" OWNER TO "ban_owner";

CREATE TABLE IF NOT EXISTS "silver"."cad_subdivisions_fiscales" (
    "silver_id" BIGINT GENERATED BY DEFAULT AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "parcelle" VARCHAR(14) NULL,
    "lettre" VARCHAR(3) NULL,
    "created" DATE NOT NULL,
    "updated" DATE NOT NULL,
    "geom" geometry(Polygon,4326),
    "loaded_at" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);
-- ALTER TABLE "silver"."cad_subdivisions_fiscales" OWNER TO "ban_owner";
