-- ============================================================================
-- BD TOPO 3.5 - DDL des tables Silver
-- Source de génération : ingestion_bdtopo_review_v4.yaml
-- Périmètre : 56 couches - département 34 - millésime 2026-09-15
-- Base cible : ban_geolocalisation
--
-- Pré-requis : PostGIS installé ; schéma meta et meta.ingestion_execution existants.
-- Ce script ne crée/modifie aucune table meta et ne touche pas au schéma gold.
-- Les tables sont créées sans DROP : vérifier l’absence de tables homonymes avant exécution.
--
-- Intégrité technique :
--   PK silver_id ; FK execution_id -> meta.ingestion_execution(execution_id)
--   UNIQUE(execution_id, source_row_number)
--   UNIQUE(execution_id, source_fid)
-- Les attributs source et géométries sont issus du contrat YAML.
-- ============================================================================

CREATE SCHEMA IF NOT EXISTS "silver";

-- Couche source : batiment
CREATE TABLE "silver"."bdt_batiment" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "nature" TEXT,
    "usage_1" TEXT,
    "usage_2" TEXT,
    "construction_legere" BOOLEAN,
    "etat_de_l_objet" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "methode_d_acquisition_altimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "precision_altimetrique" DOUBLE PRECISION,
    "nombre_de_logements" INTEGER,
    "nombre_d_etages" INTEGER,
    "materiaux_des_murs" TEXT,
    "materiaux_de_la_toiture" TEXT,
    "hauteur" DOUBLE PRECISION,
    "altitude_minimale_sol" DOUBLE PRECISION,
    "altitude_minimale_toit" DOUBLE PRECISION,
    "altitude_maximale_toit" DOUBLE PRECISION,
    "altitude_maximale_sol" DOUBLE PRECISION,
    "origine_du_batiment" TEXT,
    "appariement_fichiers_fonciers" TEXT,
    "identifiants_rnb" TEXT,
    "geom" geometry(MULTIPOLYGONZ,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_batiment_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_batiment_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_batiment_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_batiment_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_batiment_execution_id" ON "silver"."bdt_batiment" USING btree ("execution_id");
CREATE INDEX "ix_bdt_batiment_source_fid" ON "silver"."bdt_batiment" USING btree ("source_fid");
CREATE INDEX "ix_bdt_batiment_cleabs" ON "silver"."bdt_batiment" USING btree ("cleabs");
CREATE INDEX "ix_bdt_batiment_geom" ON "silver"."bdt_batiment" USING gist ("geom");

-- Couche source : batiment_rnb_lien_bdtopo
CREATE TABLE "silver"."bdt_batiment_rnb_lien_bdtopo" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "identifiant_rnb" TEXT,
    "liens_vers_batiment" TEXT,
    "informations_rnb" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "geom" geometry(POINT,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_batiment_rnb_lien_bdtopo_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_batiment_rnb_lien_bdtopo_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_batiment_rnb_lien_bdtopo_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_batiment_rnb_lien_bdtopo_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_batiment_rnb_lien_bdtopo_execution_id" ON "silver"."bdt_batiment_rnb_lien_bdtopo" USING btree ("execution_id");
CREATE INDEX "ix_bdt_batiment_rnb_lien_bdtopo_source_fid" ON "silver"."bdt_batiment_rnb_lien_bdtopo" USING btree ("source_fid");
CREATE INDEX "ix_bdt_batiment_rnb_lien_bdtopo_cleabs" ON "silver"."bdt_batiment_rnb_lien_bdtopo" USING btree ("cleabs");
CREATE INDEX "ix_bdt_batiment_rnb_lien_bdtopo_geom" ON "silver"."bdt_batiment_rnb_lien_bdtopo" USING gist ("geom");

-- Couche source : adresse_ban
CREATE TABLE "silver"."bdt_adresse_ban" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "numero" INTEGER,
    "suffixe" TEXT,
    "identifiant_voie" TEXT,
    "nom_voie" TEXT,
    "insee_commune" TEXT,
    "nom_commune" TEXT,
    "insee_commune_deleguee" TEXT,
    "nom_commune_deleguee" TEXT,
    "type_position" TEXT,
    "lieu_dit" TEXT,
    "source_adresse" TEXT,
    "certification_commune" BOOLEAN,
    "parcelles_cadastrales" TEXT,
    "identifiant_adresse" TEXT,
    "cle_d_interoperabilite" TEXT,
    "geom" geometry(POINT,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_adresse_ban_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_adresse_ban_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_adresse_ban_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_adresse_ban_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_adresse_ban_execution_id" ON "silver"."bdt_adresse_ban" USING btree ("execution_id");
CREATE INDEX "ix_bdt_adresse_ban_source_fid" ON "silver"."bdt_adresse_ban" USING btree ("source_fid");
CREATE INDEX "ix_bdt_adresse_ban_cleabs" ON "silver"."bdt_adresse_ban" USING btree ("cleabs");
CREATE INDEX "ix_bdt_adresse_ban_geom" ON "silver"."bdt_adresse_ban" USING gist ("geom");

-- Couche source : lien_adresse_vers_bdtopo
CREATE TABLE "silver"."bdt_lien_adresse_vers_bdtopo" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "identifiant_adresse" TEXT,
    "cle_d_interoperabilite" TEXT,
    "numero" INTEGER,
    "suffixe" TEXT,
    "nom_voie" TEXT,
    "insee_commune" TEXT,
    "nom_commune" TEXT,
    "type_position" TEXT,
    "lieu_dit" TEXT,
    "cote" TEXT,
    "type_lien" TEXT,
    "lien_vers_objet_support" VARCHAR(24),
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "geom" geometry(LINESTRING,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_lien_adresse_vers_bdtopo_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_lien_adresse_vers_bdtopo_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_lien_adresse_vers_bdtopo_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_lien_adresse_vers_bdtopo_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_lien_adresse_vers_bdtopo_execution_id" ON "silver"."bdt_lien_adresse_vers_bdtopo" USING btree ("execution_id");
CREATE INDEX "ix_bdt_lien_adresse_vers_bdtopo_source_fid" ON "silver"."bdt_lien_adresse_vers_bdtopo" USING btree ("source_fid");
CREATE INDEX "ix_bdt_lien_adresse_vers_bdtopo_cleabs" ON "silver"."bdt_lien_adresse_vers_bdtopo" USING btree ("cleabs");
CREATE INDEX "ix_bdt_lien_adresse_vers_bdtopo_geom" ON "silver"."bdt_lien_adresse_vers_bdtopo" USING gist ("geom");

-- Couche source : zone_d_activite_ou_d_interet
CREATE TABLE "silver"."bdt_zone_d_activite_ou_d_interet" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "categorie" TEXT,
    "nature" TEXT,
    "nature_detaillee" TEXT,
    "toponyme" TEXT,
    "statut_du_toponyme" TEXT,
    "importance" TEXT,
    "fictif" BOOLEAN,
    "etat_de_l_objet" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "insee_commune" TEXT,
    "commune" TEXT,
    "adresse_postale" TEXT,
    "identifiant_voie_ban" TEXT,
    "nom_commercial" TEXT,
    "id_ban_odonyme" TEXT,
    "geom" geometry(MULTIPOLYGON,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_zone_d_activite_ou_d_interet_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_zone_d_activite_ou_d_interet_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_zone_d_activite_ou_d_interet_execution_id_sourc_c9de91ae" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_zone_d_activite_ou_d_interet_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_zone_d_activite_ou_d_interet_execution_id" ON "silver"."bdt_zone_d_activite_ou_d_interet" USING btree ("execution_id");
CREATE INDEX "ix_bdt_zone_d_activite_ou_d_interet_source_fid" ON "silver"."bdt_zone_d_activite_ou_d_interet" USING btree ("source_fid");
CREATE INDEX "ix_bdt_zone_d_activite_ou_d_interet_cleabs" ON "silver"."bdt_zone_d_activite_ou_d_interet" USING btree ("cleabs");
CREATE INDEX "ix_bdt_zone_d_activite_ou_d_interet_geom" ON "silver"."bdt_zone_d_activite_ou_d_interet" USING gist ("geom");

-- Couche source : zone_d_habitation
CREATE TABLE "silver"."bdt_zone_d_habitation" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "nature" TEXT,
    "nature_detaillee" TEXT,
    "toponyme" TEXT,
    "statut_du_toponyme" TEXT,
    "importance" TEXT,
    "fictif" BOOLEAN,
    "etat_de_l_objet" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "insee_commune" TEXT,
    "commune" TEXT,
    "identifiant_voie_ban" TEXT,
    "id_ban_odonyme" TEXT,
    "geom" geometry(MULTIPOLYGON,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_zone_d_habitation_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_zone_d_habitation_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_zone_d_habitation_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_zone_d_habitation_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_zone_d_habitation_execution_id" ON "silver"."bdt_zone_d_habitation" USING btree ("execution_id");
CREATE INDEX "ix_bdt_zone_d_habitation_source_fid" ON "silver"."bdt_zone_d_habitation" USING btree ("source_fid");
CREATE INDEX "ix_bdt_zone_d_habitation_cleabs" ON "silver"."bdt_zone_d_habitation" USING btree ("cleabs");
CREATE INDEX "ix_bdt_zone_d_habitation_geom" ON "silver"."bdt_zone_d_habitation" USING gist ("geom");

-- Couche source : lieu_dit_non_habite
CREATE TABLE "silver"."bdt_lieu_dit_non_habite" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "nature" TEXT,
    "toponyme" TEXT,
    "statut_du_toponyme" TEXT,
    "importance" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "insee_commune" TEXT,
    "identifiant_voie_ban" TEXT,
    "id_ban_odonyme" TEXT,
    "geom" geometry(POINT,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_lieu_dit_non_habite_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_lieu_dit_non_habite_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_lieu_dit_non_habite_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_lieu_dit_non_habite_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_lieu_dit_non_habite_execution_id" ON "silver"."bdt_lieu_dit_non_habite" USING btree ("execution_id");
CREATE INDEX "ix_bdt_lieu_dit_non_habite_source_fid" ON "silver"."bdt_lieu_dit_non_habite" USING btree ("source_fid");
CREATE INDEX "ix_bdt_lieu_dit_non_habite_cleabs" ON "silver"."bdt_lieu_dit_non_habite" USING btree ("cleabs");
CREATE INDEX "ix_bdt_lieu_dit_non_habite_geom" ON "silver"."bdt_lieu_dit_non_habite" USING gist ("geom");

-- Couche source : toponymie
CREATE TABLE "silver"."bdt_toponymie" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "classe_de_l_objet" TEXT,
    "nature_de_l_objet" TEXT,
    "nature_detaillee_de_l_objet" TEXT,
    "graphie_du_toponyme" TEXT,
    "source_du_toponyme" TEXT,
    "statut_du_toponyme" TEXT,
    "date_du_toponyme" DATE,
    "langue_du_toponyme" TEXT,
    "cleabs_de_l_objet" VARCHAR(24),
    "geom" geometry(POINT,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_toponymie_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_toponymie_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_toponymie_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_toponymie_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_toponymie_execution_id" ON "silver"."bdt_toponymie" USING btree ("execution_id");
CREATE INDEX "ix_bdt_toponymie_source_fid" ON "silver"."bdt_toponymie" USING btree ("source_fid");
CREATE INDEX "ix_bdt_toponymie_geom" ON "silver"."bdt_toponymie" USING gist ("geom");

-- Couche source : commune
CREATE TABLE "silver"."bdt_commune" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" TEXT,
    "code_insee" TEXT,
    "code_insee_du_canton" TEXT,
    "code_insee_de_l_arrondissement" TEXT,
    "code_insee_de_la_collectivite_terr" TEXT,
    "code_insee_du_departement" TEXT,
    "code_insee_de_la_region" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "code_postal" TEXT,
    "nom_officiel" TEXT,
    "geom" geometry(MULTIPOLYGON,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "population" INTEGER,
    "superficie_cadastrale" INTEGER,
    "chef_lieu_d_arrondissement" BOOLEAN,
    "chef_lieu_de_collectivite_terr" BOOLEAN,
    "chef_lieu_de_departement" BOOLEAN,
    "chef_lieu_de_region" BOOLEAN,
    "capitale_d_etat" BOOLEAN,
    "date_du_recensement" DATE,
    "organisme_recenseur" TEXT,
    "code_siren" TEXT,
    "codes_siren_des_epci" TEXT,
    "lien_vers_chef_lieu" VARCHAR(24),
    "liens_vers_autorite_administrative" TEXT,
    CONSTRAINT "pk_bdt_commune_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_commune_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_commune_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_commune_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_commune_execution_id" ON "silver"."bdt_commune" USING btree ("execution_id");
CREATE INDEX "ix_bdt_commune_source_fid" ON "silver"."bdt_commune" USING btree ("source_fid");
CREATE INDEX "ix_bdt_commune_cleabs" ON "silver"."bdt_commune" USING btree ("cleabs");
CREATE INDEX "ix_bdt_commune_geom" ON "silver"."bdt_commune" USING gist ("geom");

-- Couche source : canton
CREATE TABLE "silver"."bdt_canton" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "nom_officiel" TEXT,
    "numero_du_canton" TEXT,
    "code_insee" TEXT,
    "code_insee_du_departement" TEXT,
    "code_insee_de_la_region" TEXT,
    "composition_du_canton" TEXT,
    "codes_insee_des_arrondissements" TEXT,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "geom" geometry(MULTIPOLYGON,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_canton_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_canton_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_canton_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_canton_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_canton_execution_id" ON "silver"."bdt_canton" USING btree ("execution_id");
CREATE INDEX "ix_bdt_canton_source_fid" ON "silver"."bdt_canton" USING btree ("source_fid");
CREATE INDEX "ix_bdt_canton_cleabs" ON "silver"."bdt_canton" USING btree ("cleabs");
CREATE INDEX "ix_bdt_canton_geom" ON "silver"."bdt_canton" USING gist ("geom");

-- Couche source : commune_associee_ou_deleguee
CREATE TABLE "silver"."bdt_commune_associee_ou_deleguee" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "nom_officiel" TEXT,
    "code_insee" TEXT,
    "code_insee_de_la_commune_de_rattach" TEXT,
    "nature" TEXT,
    "code_siren" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "code_postal" TEXT,
    "geom" geometry(MULTIPOLYGON,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "lien_vers_chef_lieu" VARCHAR(24),
    "liens_vers_autorite_administrative" TEXT,
    "population" INTEGER,
    CONSTRAINT "pk_bdt_commune_associee_ou_deleguee_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_commune_associee_ou_deleguee_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_commune_associee_ou_deleguee_execution_id_sourc_660d898c" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_commune_associee_ou_deleguee_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_commune_associee_ou_deleguee_execution_id" ON "silver"."bdt_commune_associee_ou_deleguee" USING btree ("execution_id");
CREATE INDEX "ix_bdt_commune_associee_ou_deleguee_source_fid" ON "silver"."bdt_commune_associee_ou_deleguee" USING btree ("source_fid");
CREATE INDEX "ix_bdt_commune_associee_ou_deleguee_cleabs" ON "silver"."bdt_commune_associee_ou_deleguee" USING btree ("cleabs");
CREATE INDEX "ix_bdt_commune_associee_ou_deleguee_geom" ON "silver"."bdt_commune_associee_ou_deleguee" USING gist ("geom");

-- Couche source : arrondissement
CREATE TABLE "silver"."bdt_arrondissement" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "nom_officiel" TEXT,
    "code_insee_de_l_arrondissement" TEXT,
    "numero_de_l_arrondissement" TEXT,
    "code_insee_du_departement" TEXT,
    "code_insee_de_la_region" TEXT,
    "liens_vers_autorite_administrative" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "geom" geometry(MULTIPOLYGON,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_arrondissement_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_arrondissement_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_arrondissement_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_arrondissement_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_arrondissement_execution_id" ON "silver"."bdt_arrondissement" USING btree ("execution_id");
CREATE INDEX "ix_bdt_arrondissement_source_fid" ON "silver"."bdt_arrondissement" USING btree ("source_fid");
CREATE INDEX "ix_bdt_arrondissement_cleabs" ON "silver"."bdt_arrondissement" USING btree ("cleabs");
CREATE INDEX "ix_bdt_arrondissement_geom" ON "silver"."bdt_arrondissement" USING gist ("geom");

-- Couche source : epci
CREATE TABLE "silver"."bdt_epci" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "nom_officiel" TEXT,
    "code_siren" TEXT,
    "nature" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "codes_insee_des_communes_membres" TEXT,
    "codes_insee_des_departements_membres" TEXT,
    "liens_vers_autorite_administrative" TEXT,
    "geom" geometry(MULTIPOLYGON,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_epci_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_epci_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_epci_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_epci_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_epci_execution_id" ON "silver"."bdt_epci" USING btree ("execution_id");
CREATE INDEX "ix_bdt_epci_source_fid" ON "silver"."bdt_epci" USING btree ("source_fid");
CREATE INDEX "ix_bdt_epci_cleabs" ON "silver"."bdt_epci" USING btree ("cleabs");
CREATE INDEX "ix_bdt_epci_geom" ON "silver"."bdt_epci" USING gist ("geom");

-- Couche source : departement
CREATE TABLE "silver"."bdt_departement" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "nom_officiel" TEXT,
    "code_insee" TEXT,
    "code_insee_de_la_region" TEXT,
    "code_siren" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "liens_vers_autorite_administrative" TEXT,
    "geom" geometry(MULTIPOLYGON,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_departement_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_departement_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_departement_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_departement_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_departement_execution_id" ON "silver"."bdt_departement" USING btree ("execution_id");
CREATE INDEX "ix_bdt_departement_source_fid" ON "silver"."bdt_departement" USING btree ("source_fid");
CREATE INDEX "ix_bdt_departement_cleabs" ON "silver"."bdt_departement" USING btree ("cleabs");
CREATE INDEX "ix_bdt_departement_geom" ON "silver"."bdt_departement" USING gist ("geom");

-- Couche source : region
CREATE TABLE "silver"."bdt_region" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "nom_officiel" TEXT,
    "code_insee" TEXT,
    "code_siren" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "liens_vers_autorite_administrative" TEXT,
    "geom" geometry(MULTIPOLYGON,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_region_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_region_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_region_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_region_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_region_execution_id" ON "silver"."bdt_region" USING btree ("execution_id");
CREATE INDEX "ix_bdt_region_source_fid" ON "silver"."bdt_region" USING btree ("source_fid");
CREATE INDEX "ix_bdt_region_cleabs" ON "silver"."bdt_region" USING btree ("cleabs");
CREATE INDEX "ix_bdt_region_geom" ON "silver"."bdt_region" USING gist ("geom");

-- Couche source : collectivite_territoriale
CREATE TABLE "silver"."bdt_collectivite_territoriale" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "nom_officiel" TEXT,
    "code_insee" TEXT,
    "code_insee_de_la_region" TEXT,
    "code_siren" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "liens_vers_autorite_administrative" TEXT,
    "geom" geometry(MULTIPOLYGON,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_collectivite_territoriale_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_collectivite_territoriale_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_collectivite_territoriale_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_collectivite_territoriale_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_collectivite_territoriale_execution_id" ON "silver"."bdt_collectivite_territoriale" USING btree ("execution_id");
CREATE INDEX "ix_bdt_collectivite_territoriale_source_fid" ON "silver"."bdt_collectivite_territoriale" USING btree ("source_fid");
CREATE INDEX "ix_bdt_collectivite_territoriale_cleabs" ON "silver"."bdt_collectivite_territoriale" USING btree ("cleabs");
CREATE INDEX "ix_bdt_collectivite_territoriale_geom" ON "silver"."bdt_collectivite_territoriale" USING gist ("geom");

-- Couche source : voie_nommee
CREATE TABLE "silver"."bdt_voie_nommee" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "identifiant_voie_ban" TEXT,
    "nom_voie_ban" TEXT,
    "insee_commune" TEXT,
    "nom_commune" TEXT,
    "source_voie_ban" TEXT,
    "nom_collaboratif" TEXT,
    "type_voie" TEXT,
    "mot_directeur" TEXT,
    "lieux_dits_ban" TEXT,
    "liens_vers_supports" TEXT,
    "insee_communes_deleguees_ban" TEXT,
    "noms_communes_deleguees_ban" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "nom_normalise" TEXT,
    "id_ban_odonyme" TEXT,
    "geom" geometry(MULTILINESTRING,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_voie_nommee_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_voie_nommee_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_voie_nommee_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_voie_nommee_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_voie_nommee_execution_id" ON "silver"."bdt_voie_nommee" USING btree ("execution_id");
CREATE INDEX "ix_bdt_voie_nommee_source_fid" ON "silver"."bdt_voie_nommee" USING btree ("source_fid");
CREATE INDEX "ix_bdt_voie_nommee_cleabs" ON "silver"."bdt_voie_nommee" USING btree ("cleabs");
CREATE INDEX "ix_bdt_voie_nommee_geom" ON "silver"."bdt_voie_nommee" USING gist ("geom");

-- Couche source : troncon_de_route
CREATE TABLE "silver"."bdt_troncon_de_route" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "nature" TEXT,
    "nom_collaboratif_gauche" TEXT,
    "nom_collaboratif_droite" TEXT,
    "importance" TEXT,
    "fictif" BOOLEAN,
    "position_par_rapport_au_sol" TEXT,
    "etat_de_l_objet" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "methode_d_acquisition_altimetrique" TEXT,
    "precision_altimetrique" DOUBLE PRECISION,
    "nombre_de_voies" INTEGER,
    "largeur_de_chaussee" DOUBLE PRECISION,
    "itineraire_vert" BOOLEAN,
    "prive" BOOLEAN,
    "sens_de_circulation" TEXT,
    "reserve_aux_bus" TEXT,
    "urbain" BOOLEAN,
    "vitesse_moyenne_vl" INTEGER,
    "acces_vehicule_leger" TEXT,
    "acces_pieton" TEXT,
    "periode_de_fermeture" TEXT,
    "nature_de_la_restriction" TEXT,
    "restriction_de_hauteur" DOUBLE PRECISION,
    "restriction_de_poids_total" DOUBLE PRECISION,
    "restriction_de_poids_par_essieu" DOUBLE PRECISION,
    "restriction_de_largeur" DOUBLE PRECISION,
    "restriction_de_longueur" DOUBLE PRECISION,
    "matieres_dangereuses_interdites" BOOLEAN,
    "borne_debut_gauche" TEXT,
    "borne_debut_droite" TEXT,
    "borne_fin_gauche" TEXT,
    "borne_fin_droite" TEXT,
    "insee_commune_gauche" TEXT,
    "insee_commune_droite" TEXT,
    "alias_gauche" TEXT,
    "alias_droit" TEXT,
    "date_de_mise_en_service" DATE,
    "liens_vers_route_nommee" TEXT,
    "liens_vers_itineraire_autre" TEXT,
    "cpx_numero" TEXT,
    "cpx_numero_route_europeenne" TEXT,
    "cpx_classement_administratif" TEXT,
    "cpx_gestionnaire" TEXT,
    "cpx_toponyme_route_nommee" TEXT,
    "cpx_toponyme_itineraire_cyclable" TEXT,
    "cpx_toponyme_voie_verte" TEXT,
    "cpx_nature_itineraire_autre" TEXT,
    "cpx_toponyme_itineraire_autre" TEXT,
    "delestage" BOOLEAN,
    "source_voie_ban_gauche" TEXT,
    "source_voie_ban_droite" TEXT,
    "nom_voie_ban_gauche" TEXT,
    "nom_voie_ban_droite" TEXT,
    "lieux_dits_ban_gauche" TEXT,
    "lieux_dits_ban_droite" TEXT,
    "identifiant_voie_ban_gauche" TEXT,
    "identifiant_voie_ban_droite" TEXT,
    "sens_amenagement_cyclable_gauche" TEXT,
    "sens_amenagement_cyclable_droit" TEXT,
    "amenagement_cyclable_gauche" TEXT,
    "amenagement_cyclable_droit" TEXT,
    "aire_de_retournement_dfci" TEXT,
    "gabarit_dfci" TEXT,
    "impasse_dfci" BOOLEAN,
    "nature_detaillee_dfci" TEXT,
    "ouvrage_d_art_limitant_dfci" BOOLEAN,
    "pente_maximale_dfci" INTEGER,
    "piste_dfci" BOOLEAN,
    "piste_dfci_debroussaillee" BOOLEAN,
    "piste_dfci_fosses" TEXT,
    "sens_de_circulation_dfci" TEXT,
    "tout_terrain_dfci" BOOLEAN,
    "vitesse_moyenne_dfci" INTEGER,
    "zone_de_croisement_dfci" TEXT,
    "categorie_dfci" TEXT,
    "vitesse_collaborative" INTEGER,
    "id_ban_odonyme_droite" TEXT,
    "id_ban_odonyme_gauche" TEXT,
    "geom" geometry(LINESTRINGZ,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_troncon_de_route_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_troncon_de_route_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_troncon_de_route_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_troncon_de_route_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_troncon_de_route_execution_id" ON "silver"."bdt_troncon_de_route" USING btree ("execution_id");
CREATE INDEX "ix_bdt_troncon_de_route_source_fid" ON "silver"."bdt_troncon_de_route" USING btree ("source_fid");
CREATE INDEX "ix_bdt_troncon_de_route_cleabs" ON "silver"."bdt_troncon_de_route" USING btree ("cleabs");
CREATE INDEX "ix_bdt_troncon_de_route_geom" ON "silver"."bdt_troncon_de_route" USING gist ("geom");

-- Couche source : route_numerotee_ou_nommee
CREATE TABLE "silver"."bdt_route_numerotee_ou_nommee" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "type_de_route" TEXT,
    "numero" TEXT,
    "toponyme" TEXT,
    "statut_du_toponyme" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "gestionnaire" TEXT,
    "geom" geometry(MULTILINESTRING,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_route_numerotee_ou_nommee_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_route_numerotee_ou_nommee_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_route_numerotee_ou_nommee_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_route_numerotee_ou_nommee_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_route_numerotee_ou_nommee_execution_id" ON "silver"."bdt_route_numerotee_ou_nommee" USING btree ("execution_id");
CREATE INDEX "ix_bdt_route_numerotee_ou_nommee_source_fid" ON "silver"."bdt_route_numerotee_ou_nommee" USING btree ("source_fid");
CREATE INDEX "ix_bdt_route_numerotee_ou_nommee_cleabs" ON "silver"."bdt_route_numerotee_ou_nommee" USING btree ("cleabs");
CREATE INDEX "ix_bdt_route_numerotee_ou_nommee_geom" ON "silver"."bdt_route_numerotee_ou_nommee" USING gist ("geom");

-- Couche source : troncon_hydrographique
CREATE TABLE "silver"."bdt_troncon_hydrographique" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "code_hydrographique" TEXT,
    "code_du_pays" TEXT,
    "nature" TEXT,
    "fictif" BOOLEAN,
    "etat_de_l_objet" TEXT,
    "position_par_rapport_au_sol" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "methode_d_acquisition_altimetrique" TEXT,
    "precision_altimetrique" DOUBLE PRECISION,
    "mode_d_obtention_des_coordonnees" TEXT,
    "mode_d_obtention_de_l_altitude" TEXT,
    "statut" TEXT,
    "persistance" TEXT,
    "fosse" BOOLEAN,
    "navigabilite" BOOLEAN,
    "salinite" BOOLEAN,
    "numero_d_ordre" TEXT,
    "strategie_de_classement" TEXT,
    "origine" TEXT,
    "perimetre_d_utilisation_ou_origine" TEXT,
    "sens_de_l_ecoulement" TEXT,
    "reseau_principal_coulant" BOOLEAN,
    "trace_connu" BOOLEAN,
    "classe_de_largeur" TEXT,
    "type_de_bras" TEXT,
    "commentaire_sur_l_objet_hydro" TEXT,
    "code_du_cours_d_eau_bdcarthage" TEXT,
    "inventaire_police_de_l_eau" TEXT,
    "identifiant_police_de_l_eau" TEXT,
    "liens_vers_cours_d_eau" TEXT,
    "lien_vers_noeud_hydrographique_ini" VARCHAR(24),
    "lien_vers_noeud_hydrographique_fin" VARCHAR(24),
    "liens_vers_surface_hydrographique" TEXT,
    "lien_vers_entite_de_transition" VARCHAR(24),
    "cpx_toponyme_de_cours_d_eau" TEXT,
    "cpx_toponyme_d_entite_de_transition" TEXT,
    "geom" geometry(LINESTRINGZ,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_troncon_hydrographique_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_troncon_hydrographique_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_troncon_hydrographique_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_troncon_hydrographique_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_troncon_hydrographique_execution_id" ON "silver"."bdt_troncon_hydrographique" USING btree ("execution_id");
CREATE INDEX "ix_bdt_troncon_hydrographique_source_fid" ON "silver"."bdt_troncon_hydrographique" USING btree ("source_fid");
CREATE INDEX "ix_bdt_troncon_hydrographique_cleabs" ON "silver"."bdt_troncon_hydrographique" USING btree ("cleabs");
CREATE INDEX "ix_bdt_troncon_hydrographique_geom" ON "silver"."bdt_troncon_hydrographique" USING gist ("geom");

-- Couche source : noeud_hydrographique
CREATE TABLE "silver"."bdt_noeud_hydrographique" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "code_hydrographique" TEXT,
    "code_du_pays" TEXT,
    "categorie" TEXT,
    "toponyme" TEXT,
    "statut_du_toponyme" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "methode_d_acquisition_altimetrique" TEXT,
    "precision_altimetrique" DOUBLE PRECISION,
    "mode_d_obtention_des_coordonnees" TEXT,
    "mode_d_obtention_de_l_altitude" TEXT,
    "statut" TEXT,
    "commentaire_sur_l_objet_hydro" TEXT,
    "liens_vers_cours_d_eau_amont" TEXT,
    "liens_vers_cours_d_eau_aval" TEXT,
    "geom" geometry(POINTZ,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_noeud_hydrographique_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_noeud_hydrographique_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_noeud_hydrographique_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_noeud_hydrographique_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_noeud_hydrographique_execution_id" ON "silver"."bdt_noeud_hydrographique" USING btree ("execution_id");
CREATE INDEX "ix_bdt_noeud_hydrographique_source_fid" ON "silver"."bdt_noeud_hydrographique" USING btree ("source_fid");
CREATE INDEX "ix_bdt_noeud_hydrographique_cleabs" ON "silver"."bdt_noeud_hydrographique" USING btree ("cleabs");
CREATE INDEX "ix_bdt_noeud_hydrographique_geom" ON "silver"."bdt_noeud_hydrographique" USING gist ("geom");

-- Couche source : surface_hydrographique
CREATE TABLE "silver"."bdt_surface_hydrographique" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "code_hydrographique" TEXT,
    "code_du_pays" TEXT,
    "nature" TEXT,
    "position_par_rapport_au_sol" TEXT,
    "etat_de_l_objet" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "methode_d_acquisition_altimetrique" TEXT,
    "precision_altimetrique" DOUBLE PRECISION,
    "mode_d_obtention_des_coordonnees" TEXT,
    "mode_d_obtention_de_l_altitude" TEXT,
    "statut" TEXT,
    "persistance" TEXT,
    "salinite" BOOLEAN,
    "origine" TEXT,
    "commentaire_sur_l_objet_hydro" TEXT,
    "liens_vers_plan_d_eau" TEXT,
    "liens_vers_cours_d_eau" TEXT,
    "lien_vers_entite_de_transition" VARCHAR(24),
    "cpx_toponyme_de_plan_d_eau" TEXT,
    "cpx_toponyme_de_cours_d_eau" TEXT,
    "cpx_toponyme_d_entite_de_transition" TEXT,
    "geom" geometry(MULTIPOLYGONZ,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_surface_hydrographique_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_surface_hydrographique_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_surface_hydrographique_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_surface_hydrographique_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_surface_hydrographique_execution_id" ON "silver"."bdt_surface_hydrographique" USING btree ("execution_id");
CREATE INDEX "ix_bdt_surface_hydrographique_source_fid" ON "silver"."bdt_surface_hydrographique" USING btree ("source_fid");
CREATE INDEX "ix_bdt_surface_hydrographique_cleabs" ON "silver"."bdt_surface_hydrographique" USING btree ("cleabs");
CREATE INDEX "ix_bdt_surface_hydrographique_geom" ON "silver"."bdt_surface_hydrographique" USING gist ("geom");

-- Couche source : plan_d_eau
CREATE TABLE "silver"."bdt_plan_d_eau" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "code_hydrographique" TEXT,
    "nature" TEXT,
    "toponyme" TEXT,
    "statut_du_toponyme" TEXT,
    "importance" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "statut" TEXT,
    "influence_de_la_maree" BOOLEAN,
    "caractere_permanent" BOOLEAN,
    "altitude_moyenne" DOUBLE PRECISION,
    "referentiel_de_l_altitude_moyenne" TEXT,
    "mode_d_obtention_de_l_altitude_moy" TEXT,
    "precision_de_l_altitude_moyenne" TEXT,
    "hauteur_d_eau_maximale" DOUBLE PRECISION,
    "mode_d_obtention_de_la_hauteur" TEXT,
    "commentaire_sur_l_objet_hydro" TEXT,
    "geom" geometry(MULTIPOLYGON,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_plan_d_eau_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_plan_d_eau_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_plan_d_eau_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_plan_d_eau_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_plan_d_eau_execution_id" ON "silver"."bdt_plan_d_eau" USING btree ("execution_id");
CREATE INDEX "ix_bdt_plan_d_eau_source_fid" ON "silver"."bdt_plan_d_eau" USING btree ("source_fid");
CREATE INDEX "ix_bdt_plan_d_eau_cleabs" ON "silver"."bdt_plan_d_eau" USING btree ("cleabs");
CREATE INDEX "ix_bdt_plan_d_eau_geom" ON "silver"."bdt_plan_d_eau" USING gist ("geom");

-- Couche source : cours_d_eau
CREATE TABLE "silver"."bdt_cours_d_eau" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "code_hydrographique" TEXT,
    "toponyme" TEXT,
    "statut_du_toponyme" TEXT,
    "importance" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "statut" TEXT,
    "influence_de_la_maree" BOOLEAN,
    "caractere_permanent" BOOLEAN,
    "commentaire_sur_l_objet_hydro" TEXT,
    "geom" geometry(MULTILINESTRING,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_cours_d_eau_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_cours_d_eau_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_cours_d_eau_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_cours_d_eau_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_cours_d_eau_execution_id" ON "silver"."bdt_cours_d_eau" USING btree ("execution_id");
CREATE INDEX "ix_bdt_cours_d_eau_source_fid" ON "silver"."bdt_cours_d_eau" USING btree ("source_fid");
CREATE INDEX "ix_bdt_cours_d_eau_cleabs" ON "silver"."bdt_cours_d_eau" USING btree ("cleabs");
CREATE INDEX "ix_bdt_cours_d_eau_geom" ON "silver"."bdt_cours_d_eau" USING gist ("geom");

-- Couche source : detail_hydrographique
CREATE TABLE "silver"."bdt_detail_hydrographique" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "nature" TEXT,
    "nature_detaillee" TEXT,
    "persistance" TEXT,
    "toponyme" TEXT,
    "statut_du_toponyme" TEXT,
    "importance" TEXT,
    "etat_de_l_objet" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "insee_commune" TEXT,
    "identifiant_voie_ban" TEXT,
    "id_ban_odonyme" TEXT,
    "geom" geometry(POINT,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_detail_hydrographique_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_detail_hydrographique_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_detail_hydrographique_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_detail_hydrographique_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_detail_hydrographique_execution_id" ON "silver"."bdt_detail_hydrographique" USING btree ("execution_id");
CREATE INDEX "ix_bdt_detail_hydrographique_source_fid" ON "silver"."bdt_detail_hydrographique" USING btree ("source_fid");
CREATE INDEX "ix_bdt_detail_hydrographique_cleabs" ON "silver"."bdt_detail_hydrographique" USING btree ("cleabs");
CREATE INDEX "ix_bdt_detail_hydrographique_geom" ON "silver"."bdt_detail_hydrographique" USING gist ("geom");

-- Couche source : detail_orographique
CREATE TABLE "silver"."bdt_detail_orographique" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "nature" TEXT,
    "nature_detaillee" TEXT,
    "toponyme" TEXT,
    "statut_du_toponyme" TEXT,
    "importance" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "insee_commune" TEXT,
    "identifiant_voie_ban" TEXT,
    "id_ban_odonyme" TEXT,
    "geom" geometry(POINT,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_detail_orographique_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_detail_orographique_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_detail_orographique_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_detail_orographique_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_detail_orographique_execution_id" ON "silver"."bdt_detail_orographique" USING btree ("execution_id");
CREATE INDEX "ix_bdt_detail_orographique_source_fid" ON "silver"."bdt_detail_orographique" USING btree ("source_fid");
CREATE INDEX "ix_bdt_detail_orographique_cleabs" ON "silver"."bdt_detail_orographique" USING btree ("cleabs");
CREATE INDEX "ix_bdt_detail_orographique_geom" ON "silver"."bdt_detail_orographique" USING gist ("geom");

-- Couche source : zone_de_vegetation
CREATE TABLE "silver"."bdt_zone_de_vegetation" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" TEXT,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "nature" TEXT,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "geom" geometry(MULTIPOLYGON,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_zone_de_vegetation_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_zone_de_vegetation_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_zone_de_vegetation_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_zone_de_vegetation_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_zone_de_vegetation_execution_id" ON "silver"."bdt_zone_de_vegetation" USING btree ("execution_id");
CREATE INDEX "ix_bdt_zone_de_vegetation_source_fid" ON "silver"."bdt_zone_de_vegetation" USING btree ("source_fid");
CREATE INDEX "ix_bdt_zone_de_vegetation_cleabs" ON "silver"."bdt_zone_de_vegetation" USING btree ("cleabs");
CREATE INDEX "ix_bdt_zone_de_vegetation_geom" ON "silver"."bdt_zone_de_vegetation" USING gist ("geom");

-- Couche source : haie
CREATE TABLE "silver"."bdt_haie" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "hauteur" INTEGER,
    "largeur" INTEGER,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "geom" geometry(LINESTRING,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_haie_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_haie_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_haie_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_haie_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_haie_execution_id" ON "silver"."bdt_haie" USING btree ("execution_id");
CREATE INDEX "ix_bdt_haie_source_fid" ON "silver"."bdt_haie" USING btree ("source_fid");
CREATE INDEX "ix_bdt_haie_cleabs" ON "silver"."bdt_haie" USING btree ("cleabs");
CREATE INDEX "ix_bdt_haie_geom" ON "silver"."bdt_haie" USING gist ("geom");

-- Couche source : construction_lineaire
CREATE TABLE "silver"."bdt_construction_lineaire" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "nature" TEXT,
    "nature_detaillee" TEXT,
    "toponyme" TEXT,
    "statut_du_toponyme" TEXT,
    "importance" TEXT,
    "etat_de_l_objet" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "methode_d_acquisition_altimetrique" TEXT,
    "precision_altimetrique" DOUBLE PRECISION,
    "geom" geometry(LINESTRINGZ,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_construction_lineaire_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_construction_lineaire_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_construction_lineaire_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_construction_lineaire_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_construction_lineaire_execution_id" ON "silver"."bdt_construction_lineaire" USING btree ("execution_id");
CREATE INDEX "ix_bdt_construction_lineaire_source_fid" ON "silver"."bdt_construction_lineaire" USING btree ("source_fid");
CREATE INDEX "ix_bdt_construction_lineaire_cleabs" ON "silver"."bdt_construction_lineaire" USING btree ("cleabs");
CREATE INDEX "ix_bdt_construction_lineaire_geom" ON "silver"."bdt_construction_lineaire" USING gist ("geom");

-- Couche source : construction_ponctuelle
CREATE TABLE "silver"."bdt_construction_ponctuelle" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "nature" TEXT,
    "nature_detaillee" TEXT,
    "toponyme" TEXT,
    "statut_du_toponyme" TEXT,
    "importance" TEXT,
    "etat_de_l_objet" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "methode_d_acquisition_altimetrique" TEXT,
    "precision_altimetrique" DOUBLE PRECISION,
    "hauteur" DOUBLE PRECISION,
    "geom" geometry(POINTZ,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_construction_ponctuelle_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_construction_ponctuelle_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_construction_ponctuelle_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_construction_ponctuelle_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_construction_ponctuelle_execution_id" ON "silver"."bdt_construction_ponctuelle" USING btree ("execution_id");
CREATE INDEX "ix_bdt_construction_ponctuelle_source_fid" ON "silver"."bdt_construction_ponctuelle" USING btree ("source_fid");
CREATE INDEX "ix_bdt_construction_ponctuelle_cleabs" ON "silver"."bdt_construction_ponctuelle" USING btree ("cleabs");
CREATE INDEX "ix_bdt_construction_ponctuelle_geom" ON "silver"."bdt_construction_ponctuelle" USING gist ("geom");

-- Couche source : construction_surfacique
CREATE TABLE "silver"."bdt_construction_surfacique" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "nature" TEXT,
    "nature_detaillee" TEXT,
    "toponyme" TEXT,
    "statut_du_toponyme" TEXT,
    "importance" TEXT,
    "etat_de_l_objet" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "methode_d_acquisition_altimetrique" TEXT,
    "precision_altimetrique" DOUBLE PRECISION,
    "geom" geometry(MULTIPOLYGONZ,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_construction_surfacique_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_construction_surfacique_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_construction_surfacique_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_construction_surfacique_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_construction_surfacique_execution_id" ON "silver"."bdt_construction_surfacique" USING btree ("execution_id");
CREATE INDEX "ix_bdt_construction_surfacique_source_fid" ON "silver"."bdt_construction_surfacique" USING btree ("source_fid");
CREATE INDEX "ix_bdt_construction_surfacique_cleabs" ON "silver"."bdt_construction_surfacique" USING btree ("cleabs");
CREATE INDEX "ix_bdt_construction_surfacique_geom" ON "silver"."bdt_construction_surfacique" USING gist ("geom");

-- Couche source : foret_publique
CREATE TABLE "silver"."bdt_foret_publique" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "nature" TEXT,
    "toponyme" TEXT,
    "statut_du_toponyme" TEXT,
    "importance" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "geom" geometry(MULTIPOLYGON,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_foret_publique_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_foret_publique_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_foret_publique_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_foret_publique_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_foret_publique_execution_id" ON "silver"."bdt_foret_publique" USING btree ("execution_id");
CREATE INDEX "ix_bdt_foret_publique_source_fid" ON "silver"."bdt_foret_publique" USING btree ("source_fid");
CREATE INDEX "ix_bdt_foret_publique_cleabs" ON "silver"."bdt_foret_publique" USING btree ("cleabs");
CREATE INDEX "ix_bdt_foret_publique_geom" ON "silver"."bdt_foret_publique" USING gist ("geom");

-- Couche source : parc_ou_reserve
CREATE TABLE "silver"."bdt_parc_ou_reserve" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "nature" TEXT,
    "nature_detaillee" TEXT,
    "toponyme" TEXT,
    "statut_du_toponyme" TEXT,
    "fictif" BOOLEAN,
    "etat_de_l_objet" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "geom" geometry(MULTIPOLYGON,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_parc_ou_reserve_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_parc_ou_reserve_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_parc_ou_reserve_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_parc_ou_reserve_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_parc_ou_reserve_execution_id" ON "silver"."bdt_parc_ou_reserve" USING btree ("execution_id");
CREATE INDEX "ix_bdt_parc_ou_reserve_source_fid" ON "silver"."bdt_parc_ou_reserve" USING btree ("source_fid");
CREATE INDEX "ix_bdt_parc_ou_reserve_cleabs" ON "silver"."bdt_parc_ou_reserve" USING btree ("cleabs");
CREATE INDEX "ix_bdt_parc_ou_reserve_geom" ON "silver"."bdt_parc_ou_reserve" USING gist ("geom");

-- Couche source : equipement_de_transport
CREATE TABLE "silver"."bdt_equipement_de_transport" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "nature" TEXT,
    "nature_detaillee" TEXT,
    "toponyme" TEXT,
    "statut_du_toponyme" TEXT,
    "nom_commercial" TEXT,
    "importance" TEXT,
    "numero" TEXT,
    "fictif" BOOLEAN,
    "adresse_postale" TEXT,
    "etat_de_l_objet" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "methode_d_acquisition_altimetrique" TEXT,
    "precision_altimetrique" DOUBLE PRECISION,
    "insee_commune" TEXT,
    "commune" TEXT,
    "identifiant_voie_ban" TEXT,
    "id_ban_odonyme" TEXT,
    "geom" geometry(MULTIPOLYGONZ,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_equipement_de_transport_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_equipement_de_transport_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_equipement_de_transport_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_equipement_de_transport_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_equipement_de_transport_execution_id" ON "silver"."bdt_equipement_de_transport" USING btree ("execution_id");
CREATE INDEX "ix_bdt_equipement_de_transport_source_fid" ON "silver"."bdt_equipement_de_transport" USING btree ("source_fid");
CREATE INDEX "ix_bdt_equipement_de_transport_cleabs" ON "silver"."bdt_equipement_de_transport" USING btree ("cleabs");
CREATE INDEX "ix_bdt_equipement_de_transport_geom" ON "silver"."bdt_equipement_de_transport" USING gist ("geom");

-- Couche source : troncon_de_voie_ferree
CREATE TABLE "silver"."bdt_troncon_de_voie_ferree" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "nature" TEXT,
    "position_par_rapport_au_sol" TEXT,
    "etat_de_l_objet" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "methode_d_acquisition_altimetrique" TEXT,
    "precision_altimetrique" DOUBLE PRECISION,
    "electrifie" BOOLEAN,
    "largeur" TEXT,
    "nombre_de_voies" INTEGER,
    "usage" TEXT,
    "vitesse_maximale" INTEGER,
    "liens_vers_voie_ferree_nommee" TEXT,
    "cpx_toponyme" TEXT,
    "geom" geometry(LINESTRINGZ,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_troncon_de_voie_ferree_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_troncon_de_voie_ferree_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_troncon_de_voie_ferree_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_troncon_de_voie_ferree_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_troncon_de_voie_ferree_execution_id" ON "silver"."bdt_troncon_de_voie_ferree" USING btree ("execution_id");
CREATE INDEX "ix_bdt_troncon_de_voie_ferree_source_fid" ON "silver"."bdt_troncon_de_voie_ferree" USING btree ("source_fid");
CREATE INDEX "ix_bdt_troncon_de_voie_ferree_cleabs" ON "silver"."bdt_troncon_de_voie_ferree" USING btree ("cleabs");
CREATE INDEX "ix_bdt_troncon_de_voie_ferree_geom" ON "silver"."bdt_troncon_de_voie_ferree" USING gist ("geom");

-- Couche source : voie_ferree_nommee
CREATE TABLE "silver"."bdt_voie_ferree_nommee" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "toponyme" TEXT,
    "statut_du_toponyme" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "geom" geometry(MULTILINESTRING,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_voie_ferree_nommee_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_voie_ferree_nommee_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_voie_ferree_nommee_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_voie_ferree_nommee_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_voie_ferree_nommee_execution_id" ON "silver"."bdt_voie_ferree_nommee" USING btree ("execution_id");
CREATE INDEX "ix_bdt_voie_ferree_nommee_source_fid" ON "silver"."bdt_voie_ferree_nommee" USING btree ("source_fid");
CREATE INDEX "ix_bdt_voie_ferree_nommee_cleabs" ON "silver"."bdt_voie_ferree_nommee" USING btree ("cleabs");
CREATE INDEX "ix_bdt_voie_ferree_nommee_geom" ON "silver"."bdt_voie_ferree_nommee" USING gist ("geom");

-- Couche source : aerodrome
CREATE TABLE "silver"."bdt_aerodrome" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "categorie" TEXT,
    "nature" TEXT,
    "usage" TEXT,
    "toponyme" TEXT,
    "statut_du_toponyme" TEXT,
    "fictif" BOOLEAN,
    "etat_de_l_objet" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "altitude" DOUBLE PRECISION,
    "code_icao" TEXT,
    "code_iata" TEXT,
    "geom" geometry(MULTIPOLYGON,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_aerodrome_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_aerodrome_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_aerodrome_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_aerodrome_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_aerodrome_execution_id" ON "silver"."bdt_aerodrome" USING btree ("execution_id");
CREATE INDEX "ix_bdt_aerodrome_source_fid" ON "silver"."bdt_aerodrome" USING btree ("source_fid");
CREATE INDEX "ix_bdt_aerodrome_cleabs" ON "silver"."bdt_aerodrome" USING btree ("cleabs");
CREATE INDEX "ix_bdt_aerodrome_geom" ON "silver"."bdt_aerodrome" USING gist ("geom");

-- Couche source : bassin_versant_topographique
CREATE TABLE "silver"."bdt_bassin_versant_topographique" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "liens_vers_cours_d_eau_principal" TEXT,
    "code_bdcarthage" TEXT,
    "code_du_bassin_hydrographique" TEXT,
    "commentaire_sur_l_objet_hydro" TEXT,
    "origine" TEXT,
    "bassin_fluvial" TEXT,
    "statut" TEXT,
    "mode_d_obtention_des_coordonnees" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "methode_d_acquisition_planimetrique" TEXT,
    "identifiants_sources" TEXT,
    "sources" TEXT,
    "date_de_confirmation" DATE,
    "date_d_apparition" DATE,
    "date_modification" TIMESTAMP,
    "date_creation" TIMESTAMP,
    "libelle_du_bassin_hydrographique" TEXT,
    "toponyme" TEXT,
    "code_hydrographique" TEXT,
    "cleabs" VARCHAR(24),
    "geom" geometry(MULTIPOLYGON,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_bassin_versant_topographique_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_bassin_versant_topographique_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_bassin_versant_topographique_execution_id_sourc_21ad303c" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_bassin_versant_topographique_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_bassin_versant_topographique_execution_id" ON "silver"."bdt_bassin_versant_topographique" USING btree ("execution_id");
CREATE INDEX "ix_bdt_bassin_versant_topographique_source_fid" ON "silver"."bdt_bassin_versant_topographique" USING btree ("source_fid");
CREATE INDEX "ix_bdt_bassin_versant_topographique_cleabs" ON "silver"."bdt_bassin_versant_topographique" USING btree ("cleabs");
CREATE INDEX "ix_bdt_bassin_versant_topographique_geom" ON "silver"."bdt_bassin_versant_topographique" USING gist ("geom");

-- Couche source : canalisation
CREATE TABLE "silver"."bdt_canalisation" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "nature" TEXT,
    "position_par_rapport_au_sol" TEXT,
    "etat_de_l_objet" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "methode_d_acquisition_altimetrique" TEXT,
    "precision_altimetrique" DOUBLE PRECISION,
    "geom" geometry(LINESTRINGZ,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_canalisation_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_canalisation_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_canalisation_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_canalisation_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_canalisation_execution_id" ON "silver"."bdt_canalisation" USING btree ("execution_id");
CREATE INDEX "ix_bdt_canalisation_source_fid" ON "silver"."bdt_canalisation" USING btree ("source_fid");
CREATE INDEX "ix_bdt_canalisation_cleabs" ON "silver"."bdt_canalisation" USING btree ("cleabs");
CREATE INDEX "ix_bdt_canalisation_geom" ON "silver"."bdt_canalisation" USING gist ("geom");

-- Couche source : cimetiere
CREATE TABLE "silver"."bdt_cimetiere" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "nature" TEXT,
    "nature_detaillee" TEXT,
    "toponyme" TEXT,
    "statut_du_toponyme" TEXT,
    "importance" TEXT,
    "etat_de_l_objet" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "methode_d_acquisition_altimetrique" TEXT,
    "precision_altimetrique" DOUBLE PRECISION,
    "geom" geometry(MULTIPOLYGONZ,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_cimetiere_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_cimetiere_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_cimetiere_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_cimetiere_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_cimetiere_execution_id" ON "silver"."bdt_cimetiere" USING btree ("execution_id");
CREATE INDEX "ix_bdt_cimetiere_source_fid" ON "silver"."bdt_cimetiere" USING btree ("source_fid");
CREATE INDEX "ix_bdt_cimetiere_cleabs" ON "silver"."bdt_cimetiere" USING btree ("cleabs");
CREATE INDEX "ix_bdt_cimetiere_geom" ON "silver"."bdt_cimetiere" USING gist ("geom");

-- Couche source : erp
CREATE TABLE "silver"."bdt_erp" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "id_reference" TEXT,
    "categorie" TEXT,
    "type_principal" TEXT,
    "types_secondaires" TEXT,
    "activite_principale" TEXT,
    "activites_secondaires" TEXT,
    "libelle" TEXT,
    "etat_de_l_objet" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "public" BOOLEAN,
    "ouvert" BOOLEAN,
    "capacite_d_accueil_du_public" INTEGER,
    "capacite_d_hebergement" INTEGER,
    "origine_de_la_geometrie" TEXT,
    "type_de_localisation" TEXT,
    "validation_ign" BOOLEAN,
    "insee_commune" TEXT,
    "numero_siret" TEXT,
    "adresse_numero" TEXT,
    "adresse_indice_de_repetition" TEXT,
    "adresse_designation_de_l_entree" TEXT,
    "adresse_nom_1" TEXT,
    "adresse_nom_2" TEXT,
    "code_postal" TEXT,
    "liens_vers_batiment" TEXT,
    "liens_vers_enceinte" TEXT,
    "geom" geometry(POINT,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_erp_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_erp_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_erp_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_erp_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_erp_execution_id" ON "silver"."bdt_erp" USING btree ("execution_id");
CREATE INDEX "ix_bdt_erp_source_fid" ON "silver"."bdt_erp" USING btree ("source_fid");
CREATE INDEX "ix_bdt_erp_cleabs" ON "silver"."bdt_erp" USING btree ("cleabs");
CREATE INDEX "ix_bdt_erp_geom" ON "silver"."bdt_erp" USING gist ("geom");

-- Couche source : ligne_electrique
CREATE TABLE "silver"."bdt_ligne_electrique" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "voltage" TEXT,
    "gestionnaire" TEXT,
    "siren_gestionnaire" TEXT,
    "etat_de_l_objet" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "methode_d_acquisition_altimetrique" TEXT,
    "precision_altimetrique" DOUBLE PRECISION,
    "geom" geometry(LINESTRINGZ,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_ligne_electrique_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_ligne_electrique_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_ligne_electrique_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_ligne_electrique_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_ligne_electrique_execution_id" ON "silver"."bdt_ligne_electrique" USING btree ("execution_id");
CREATE INDEX "ix_bdt_ligne_electrique_source_fid" ON "silver"."bdt_ligne_electrique" USING btree ("source_fid");
CREATE INDEX "ix_bdt_ligne_electrique_cleabs" ON "silver"."bdt_ligne_electrique" USING btree ("cleabs");
CREATE INDEX "ix_bdt_ligne_electrique_geom" ON "silver"."bdt_ligne_electrique" USING gist ("geom");

-- Couche source : ligne_orographique
CREATE TABLE "silver"."bdt_ligne_orographique" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "nature" TEXT,
    "etat_de_l_objet" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "toponyme" TEXT,
    "statut_du_toponyme" TEXT,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "methode_d_acquisition_altimetrique" TEXT,
    "precision_altimetrique" DOUBLE PRECISION,
    "geom" geometry(LINESTRINGZ,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_ligne_orographique_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_ligne_orographique_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_ligne_orographique_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_ligne_orographique_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_ligne_orographique_execution_id" ON "silver"."bdt_ligne_orographique" USING btree ("execution_id");
CREATE INDEX "ix_bdt_ligne_orographique_source_fid" ON "silver"."bdt_ligne_orographique" USING btree ("source_fid");
CREATE INDEX "ix_bdt_ligne_orographique_cleabs" ON "silver"."bdt_ligne_orographique" USING btree ("cleabs");
CREATE INDEX "ix_bdt_ligne_orographique_geom" ON "silver"."bdt_ligne_orographique" USING gist ("geom");

-- Couche source : limite_terre_mer
CREATE TABLE "silver"."bdt_limite_terre_mer" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "code_hydrographique" TEXT,
    "code_du_pays" TEXT,
    "type_de_limite" TEXT,
    "niveau" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "mode_d_obtention_des_coordonnees" TEXT,
    "statut" TEXT,
    "origine" TEXT,
    "commentaire_sur_l_objet_hydro" TEXT,
    "geom" geometry(LINESTRING,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_limite_terre_mer_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_limite_terre_mer_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_limite_terre_mer_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_limite_terre_mer_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_limite_terre_mer_execution_id" ON "silver"."bdt_limite_terre_mer" USING btree ("execution_id");
CREATE INDEX "ix_bdt_limite_terre_mer_source_fid" ON "silver"."bdt_limite_terre_mer" USING btree ("source_fid");
CREATE INDEX "ix_bdt_limite_terre_mer_cleabs" ON "silver"."bdt_limite_terre_mer" USING btree ("cleabs");
CREATE INDEX "ix_bdt_limite_terre_mer_geom" ON "silver"."bdt_limite_terre_mer" USING gist ("geom");

-- Couche source : non_communication
CREATE TABLE "silver"."bdt_non_communication" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "lien_vers_troncon_entree" VARCHAR(24),
    "liens_vers_troncon_sortie" TEXT,
    "geom" geometry(POINT,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_non_communication_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_non_communication_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_non_communication_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_non_communication_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_non_communication_execution_id" ON "silver"."bdt_non_communication" USING btree ("execution_id");
CREATE INDEX "ix_bdt_non_communication_source_fid" ON "silver"."bdt_non_communication" USING btree ("source_fid");
CREATE INDEX "ix_bdt_non_communication_cleabs" ON "silver"."bdt_non_communication" USING btree ("cleabs");
CREATE INDEX "ix_bdt_non_communication_geom" ON "silver"."bdt_non_communication" USING gist ("geom");

-- Couche source : piste_d_aerodrome
CREATE TABLE "silver"."bdt_piste_d_aerodrome" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "nature" TEXT,
    "fonction" TEXT,
    "etat_de_l_objet" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "methode_d_acquisition_altimetrique" TEXT,
    "precision_altimetrique" DOUBLE PRECISION,
    "geom" geometry(MULTIPOLYGONZ,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_piste_d_aerodrome_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_piste_d_aerodrome_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_piste_d_aerodrome_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_piste_d_aerodrome_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_piste_d_aerodrome_execution_id" ON "silver"."bdt_piste_d_aerodrome" USING btree ("execution_id");
CREATE INDEX "ix_bdt_piste_d_aerodrome_source_fid" ON "silver"."bdt_piste_d_aerodrome" USING btree ("source_fid");
CREATE INDEX "ix_bdt_piste_d_aerodrome_cleabs" ON "silver"."bdt_piste_d_aerodrome" USING btree ("cleabs");
CREATE INDEX "ix_bdt_piste_d_aerodrome_geom" ON "silver"."bdt_piste_d_aerodrome" USING gist ("geom");

-- Couche source : point_de_repere
CREATE TABLE "silver"."bdt_point_de_repere" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "route" TEXT,
    "numero" TEXT,
    "abscisse" INTEGER,
    "ordre" DOUBLE PRECISION,
    "cote" TEXT,
    "statut" TEXT,
    "type_de_pr" TEXT,
    "libelle" TEXT,
    "identifiant_de_section" TEXT,
    "code_insee_du_departement" TEXT,
    "lien_vers_route_nommee" VARCHAR(24),
    "gestionnaire" TEXT,
    "geom" geometry(POINT,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_point_de_repere_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_point_de_repere_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_point_de_repere_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_point_de_repere_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_point_de_repere_execution_id" ON "silver"."bdt_point_de_repere" USING btree ("execution_id");
CREATE INDEX "ix_bdt_point_de_repere_source_fid" ON "silver"."bdt_point_de_repere" USING btree ("source_fid");
CREATE INDEX "ix_bdt_point_de_repere_cleabs" ON "silver"."bdt_point_de_repere" USING btree ("cleabs");
CREATE INDEX "ix_bdt_point_de_repere_geom" ON "silver"."bdt_point_de_repere" USING gist ("geom");

-- Couche source : point_du_reseau
CREATE TABLE "silver"."bdt_point_du_reseau" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "nature" TEXT,
    "nature_detaillee" TEXT,
    "altitude" TEXT,
    "toponyme" TEXT,
    "statut_du_toponyme" TEXT,
    "etat_de_l_objet" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "methode_d_acquisition_altimetrique" TEXT,
    "precision_altimetrique" DOUBLE PRECISION,
    "insee_commune" TEXT,
    "identifiant_voie_ban" TEXT,
    "id_ban_odonyme" TEXT,
    "geom" geometry(POINTZ,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_point_du_reseau_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_point_du_reseau_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_point_du_reseau_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_point_du_reseau_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_point_du_reseau_execution_id" ON "silver"."bdt_point_du_reseau" USING btree ("execution_id");
CREATE INDEX "ix_bdt_point_du_reseau_source_fid" ON "silver"."bdt_point_du_reseau" USING btree ("source_fid");
CREATE INDEX "ix_bdt_point_du_reseau_cleabs" ON "silver"."bdt_point_du_reseau" USING btree ("cleabs");
CREATE INDEX "ix_bdt_point_du_reseau_geom" ON "silver"."bdt_point_du_reseau" USING gist ("geom");

-- Couche source : poste_de_transformation
CREATE TABLE "silver"."bdt_poste_de_transformation" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "toponyme" TEXT,
    "statut_du_toponyme" TEXT,
    "importance" TEXT,
    "etat_de_l_objet" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "methode_d_acquisition_altimetrique" TEXT,
    "precision_altimetrique" DOUBLE PRECISION,
    "geom" geometry(MULTIPOLYGONZ,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_poste_de_transformation_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_poste_de_transformation_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_poste_de_transformation_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_poste_de_transformation_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_poste_de_transformation_execution_id" ON "silver"."bdt_poste_de_transformation" USING btree ("execution_id");
CREATE INDEX "ix_bdt_poste_de_transformation_source_fid" ON "silver"."bdt_poste_de_transformation" USING btree ("source_fid");
CREATE INDEX "ix_bdt_poste_de_transformation_cleabs" ON "silver"."bdt_poste_de_transformation" USING btree ("cleabs");
CREATE INDEX "ix_bdt_poste_de_transformation_geom" ON "silver"."bdt_poste_de_transformation" USING gist ("geom");

-- Couche source : pylone
CREATE TABLE "silver"."bdt_pylone" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "etat_de_l_objet" TEXT,
    "numero" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "methode_d_acquisition_altimetrique" TEXT,
    "precision_altimetrique" DOUBLE PRECISION,
    "hauteur" DOUBLE PRECISION,
    "geom" geometry(POINTZ,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_pylone_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_pylone_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_pylone_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_pylone_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_pylone_execution_id" ON "silver"."bdt_pylone" USING btree ("execution_id");
CREATE INDEX "ix_bdt_pylone_source_fid" ON "silver"."bdt_pylone" USING btree ("source_fid");
CREATE INDEX "ix_bdt_pylone_cleabs" ON "silver"."bdt_pylone" USING btree ("cleabs");
CREATE INDEX "ix_bdt_pylone_geom" ON "silver"."bdt_pylone" USING gist ("geom");

-- Couche source : reservoir
CREATE TABLE "silver"."bdt_reservoir" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "nature" TEXT,
    "etat_de_l_objet" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "methode_d_acquisition_altimetrique" TEXT,
    "precision_altimetrique" DOUBLE PRECISION,
    "altitude_minimale_sol" DOUBLE PRECISION,
    "altitude_minimale_toit" DOUBLE PRECISION,
    "hauteur" DOUBLE PRECISION,
    "altitude_maximale_toit" DOUBLE PRECISION,
    "altitude_maximale_sol" DOUBLE PRECISION,
    "origine_du_batiment" TEXT,
    "volume" DOUBLE PRECISION,
    "geom" geometry(MULTIPOLYGONZ,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_reservoir_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_reservoir_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_reservoir_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_reservoir_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_reservoir_execution_id" ON "silver"."bdt_reservoir" USING btree ("execution_id");
CREATE INDEX "ix_bdt_reservoir_source_fid" ON "silver"."bdt_reservoir" USING btree ("source_fid");
CREATE INDEX "ix_bdt_reservoir_cleabs" ON "silver"."bdt_reservoir" USING btree ("cleabs");
CREATE INDEX "ix_bdt_reservoir_geom" ON "silver"."bdt_reservoir" USING gist ("geom");

-- Couche source : itineraire_autre
CREATE TABLE "silver"."bdt_itineraire_autre" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "nature" TEXT,
    "nature_detaillee" TEXT,
    "toponyme" TEXT,
    "statut_du_toponyme" TEXT,
    "numero" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "etat_de_l_objet" TEXT,
    "geom" geometry(MULTILINESTRING,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_itineraire_autre_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_itineraire_autre_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_itineraire_autre_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_itineraire_autre_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_itineraire_autre_execution_id" ON "silver"."bdt_itineraire_autre" USING btree ("execution_id");
CREATE INDEX "ix_bdt_itineraire_autre_source_fid" ON "silver"."bdt_itineraire_autre" USING btree ("source_fid");
CREATE INDEX "ix_bdt_itineraire_autre_cleabs" ON "silver"."bdt_itineraire_autre" USING btree ("cleabs");
CREATE INDEX "ix_bdt_itineraire_autre_geom" ON "silver"."bdt_itineraire_autre" USING gist ("geom");

-- Couche source : section_de_points_de_repere
CREATE TABLE "silver"."bdt_section_de_points_de_repere" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "identifiant_de_section" TEXT,
    "numero_de_route" TEXT,
    "gestionnaire" TEXT,
    "lien_vers_route_nommee" VARCHAR(24),
    "code_insee_du_departement" TEXT,
    "cote" TEXT,
    "sources" TEXT,
    "date_de_confirmation" DATE,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "geom" geometry(LINESTRING,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_section_de_points_de_repere_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_section_de_points_de_repere_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_section_de_points_de_repere_execution_id_source_cd3d7869" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_section_de_points_de_repere_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_section_de_points_de_repere_execution_id" ON "silver"."bdt_section_de_points_de_repere" USING btree ("execution_id");
CREATE INDEX "ix_bdt_section_de_points_de_repere_source_fid" ON "silver"."bdt_section_de_points_de_repere" USING btree ("source_fid");
CREATE INDEX "ix_bdt_section_de_points_de_repere_cleabs" ON "silver"."bdt_section_de_points_de_repere" USING btree ("cleabs");
CREATE INDEX "ix_bdt_section_de_points_de_repere_geom" ON "silver"."bdt_section_de_points_de_repere" USING gist ("geom");

-- Couche source : terrain_de_sport
CREATE TABLE "silver"."bdt_terrain_de_sport" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "nature" TEXT,
    "nature_detaillee" TEXT,
    "etat_de_l_objet" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "methode_d_acquisition_altimetrique" TEXT,
    "precision_altimetrique" DOUBLE PRECISION,
    "geom" geometry(MULTIPOLYGONZ,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_terrain_de_sport_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_terrain_de_sport_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_terrain_de_sport_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_terrain_de_sport_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_terrain_de_sport_execution_id" ON "silver"."bdt_terrain_de_sport" USING btree ("execution_id");
CREATE INDEX "ix_bdt_terrain_de_sport_source_fid" ON "silver"."bdt_terrain_de_sport" USING btree ("source_fid");
CREATE INDEX "ix_bdt_terrain_de_sport_cleabs" ON "silver"."bdt_terrain_de_sport" USING btree ("cleabs");
CREATE INDEX "ix_bdt_terrain_de_sport_geom" ON "silver"."bdt_terrain_de_sport" USING gist ("geom");

-- Couche source : transport_par_cable
CREATE TABLE "silver"."bdt_transport_par_cable" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "nature" TEXT,
    "toponyme" TEXT,
    "statut_du_toponyme" TEXT,
    "importance" TEXT,
    "etat_de_l_objet" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "methode_d_acquisition_altimetrique" TEXT,
    "precision_altimetrique" DOUBLE PRECISION,
    "geom" geometry(LINESTRINGZ,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_transport_par_cable_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_transport_par_cable_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_transport_par_cable_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_transport_par_cable_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_transport_par_cable_execution_id" ON "silver"."bdt_transport_par_cable" USING btree ("execution_id");
CREATE INDEX "ix_bdt_transport_par_cable_source_fid" ON "silver"."bdt_transport_par_cable" USING btree ("source_fid");
CREATE INDEX "ix_bdt_transport_par_cable_cleabs" ON "silver"."bdt_transport_par_cable" USING btree ("cleabs");
CREATE INDEX "ix_bdt_transport_par_cable_geom" ON "silver"."bdt_transport_par_cable" USING gist ("geom");

-- Couche source : zone_d_estran
CREATE TABLE "silver"."bdt_zone_d_estran" (
    "silver_id" BIGINT GENERATED ALWAYS AS IDENTITY,
    "execution_id" UUID NOT NULL,
    "source_row_number" BIGINT NOT NULL,
    "source_fid" BIGINT NOT NULL,
    "cleabs" VARCHAR(24),
    "nature" TEXT,
    "date_creation" TIMESTAMP,
    "date_modification" TIMESTAMP,
    "date_d_apparition" DATE,
    "date_de_confirmation" DATE,
    "sources" TEXT,
    "identifiants_sources" TEXT,
    "methode_d_acquisition_planimetrique" TEXT,
    "precision_planimetrique" DOUBLE PRECISION,
    "geom" geometry(MULTIPOLYGON,2154),
    "loaded_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "pk_bdt_zone_d_estran_silver_id" PRIMARY KEY ("silver_id"),
    CONSTRAINT "fk_bdt_zone_d_estran_execution_id" FOREIGN KEY ("execution_id") REFERENCES "meta"."ingestion_execution" ("execution_id"),
    CONSTRAINT "uq_bdt_zone_d_estran_execution_id_source_row_number" UNIQUE ("execution_id", "source_row_number"),
    CONSTRAINT "uq_bdt_zone_d_estran_execution_id_source_fid" UNIQUE ("execution_id", "source_fid")
);

CREATE INDEX "ix_bdt_zone_d_estran_execution_id" ON "silver"."bdt_zone_d_estran" USING btree ("execution_id");
CREATE INDEX "ix_bdt_zone_d_estran_source_fid" ON "silver"."bdt_zone_d_estran" USING btree ("source_fid");
CREATE INDEX "ix_bdt_zone_d_estran_cleabs" ON "silver"."bdt_zone_d_estran" USING btree ("cleabs");
CREATE INDEX "ix_bdt_zone_d_estran_geom" ON "silver"."bdt_zone_d_estran" USING gist ("geom");

-- ============================================================================
-- Vérification post-création : nombre de tables BD TOPO créées
-- ============================================================================
SELECT COUNT(*) AS nb_tables_bdtopo_silver
FROM information_schema.tables
WHERE table_schema = 'silver'
  AND table_type = 'BASE TABLE'
  AND table_name LIKE 'bdt_%';

-- Vérification des contraintes d’unicité sur execution_id/source_fid
SELECT tc.table_name, tc.constraint_name, kcu.column_name, kcu.ordinal_position
FROM information_schema.table_constraints tc
JOIN information_schema.key_column_usage kcu
  ON tc.constraint_schema = kcu.constraint_schema
 AND tc.constraint_name = kcu.constraint_name
WHERE tc.constraint_schema = 'silver'
  AND tc.constraint_type = 'UNIQUE'
  AND tc.table_name LIKE 'bdt_%'
  AND tc.constraint_name LIKE 'uq_%_execution_id_source_fid'
ORDER BY tc.table_name, kcu.ordinal_position;
