-- BAN Geolocalisation - Vues de consultation du snapshot actif
-- A executer apres 02_create_gold_snapshot.sql et 03_create_gold.sql.
-- Les vues masquent snapshot_id : les applications consomment un modele stable.

CREATE OR REPLACE VIEW gold.v_commune AS
SELECT c.commune_id, c.code_insee, c.id_ban_commune, c.nom_commune,
       c.created_at, c.updated_at
FROM gold.commune c
JOIN meta.gold_snapshot_control ctl
  ON ctl.control_id = 1
 AND c.snapshot_id = ctl.active_snapshot_id;

CREATE OR REPLACE VIEW gold.v_toponyme AS
SELECT t.toponyme_id, t.id_ban_toponyme, t.id_fantoir, t.nom_voie,
       t.commune_id, t.created_at, t.updated_at
FROM gold.toponyme t
JOIN meta.gold_snapshot_control ctl
  ON ctl.control_id = 1
 AND t.snapshot_id = ctl.active_snapshot_id;

CREATE OR REPLACE VIEW gold.v_adresse AS
SELECT a.adresse_id, a.id_ban_adresse, a.source_execution_id,
       a.source_row_number, a.commune_id, a.toponyme_id,
       a.numero, a.rep, a.nom_voie, a.code_postal,
       a.code_insee_ancienne_commune, a.nom_ancienne_commune,
       a.alias, a.nom_ld, a.libelle_acheminement, a.nom_afnor,
       a.id_fantoir, a.lon, a.lat, a.x, a.y,
       a.type_position, a.source_position, a.source_nom_voie,
       a.certification_commune, a.created_at, a.updated_at
FROM gold.adresse a
JOIN meta.gold_snapshot_control ctl
  ON ctl.control_id = 1
 AND a.snapshot_id = ctl.active_snapshot_id;

CREATE OR REPLACE VIEW gold.v_parcelle AS
SELECT p.parcelle_id, p.reference_cadastrale, p.created_at, p.updated_at
FROM gold.parcelle p
JOIN meta.gold_snapshot_control ctl
  ON ctl.control_id = 1
 AND p.snapshot_id = ctl.active_snapshot_id;

CREATE OR REPLACE VIEW gold.v_adresse_parcelle AS
SELECT ap.adresse_id, ap.parcelle_id, ap.created_at
FROM gold.adresse_parcelle ap
JOIN meta.gold_snapshot_control ctl
  ON ctl.control_id = 1
 AND ap.snapshot_id = ctl.active_snapshot_id;
