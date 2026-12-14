-- Clés étrangères internes — après création de toutes les tables
-- Généré automatiquement. Revue requise avant exécution.

ALTER TABLE "gold"."cad_batiment" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
ALTER TABLE "gold"."cad_communes" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
ALTER TABLE "gold"."cad_feuille" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
ALTER TABLE "gold"."cad_lieu_dit" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
ALTER TABLE "gold"."cad_parcelle" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
ALTER TABLE "gold"."cad_prefixe_section" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
ALTER TABLE "gold"."cad_section" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
ALTER TABLE "gold"."cad_subdivision_fiscale" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id");
ALTER TABLE "meta"."gold_snapshot_control" ADD CONSTRAINT "fk_gold_snapshot_control_active" FOREIGN KEY ("active_snapshot_id", "domain_name", "scope_key") REFERENCES "meta"."gold_snapshot" ("snapshot_id", "domain_name", "scope_key") ON DELETE RESTRICT;
ALTER TABLE "meta"."gold_snapshot_object" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id") ON DELETE CASCADE;
ALTER TABLE "meta"."gold_snapshot_source" ADD FOREIGN KEY ("snapshot_id") REFERENCES "meta"."gold_snapshot" ("snapshot_id") ON DELETE CASCADE;
