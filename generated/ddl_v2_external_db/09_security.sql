-- Droits applicatifs
-- Généré automatiquement. Revue requise avant exécution.
-- Le script doit être exécuté sur la base cible configurée.

-- Propriétaire cible : ban_owner
-- Rôle applicatif : ban_app
-- Aucun DDL de création ou modification de rôle.
-- Les commandes OWNER TO restent commentées.
-- Les privilèges par défaut sont actifs pour ban_owner.

-- Droits de ban_app sur gold
GRANT USAGE ON SCHEMA "gold" TO "ban_app";
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA "gold" TO "ban_app";
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA "gold" TO "ban_app";
ALTER DEFAULT PRIVILEGES FOR ROLE "ban_owner" IN SCHEMA "gold" GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO "ban_app";
ALTER DEFAULT PRIVILEGES FOR ROLE "ban_owner" IN SCHEMA "gold" GRANT USAGE, SELECT ON SEQUENCES TO "ban_app";

-- Droits de ban_app sur meta
GRANT USAGE ON SCHEMA "meta" TO "ban_app";
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA "meta" TO "ban_app";
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA "meta" TO "ban_app";
ALTER DEFAULT PRIVILEGES FOR ROLE "ban_owner" IN SCHEMA "meta" GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO "ban_app";
ALTER DEFAULT PRIVILEGES FOR ROLE "ban_owner" IN SCHEMA "meta" GRANT USAGE, SELECT ON SEQUENCES TO "ban_app";

-- Droits de ban_app sur silver
GRANT USAGE ON SCHEMA "silver" TO "ban_app";
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA "silver" TO "ban_app";
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA "silver" TO "ban_app";
ALTER DEFAULT PRIVILEGES FOR ROLE "ban_owner" IN SCHEMA "silver" GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO "ban_app";
ALTER DEFAULT PRIVILEGES FOR ROLE "ban_owner" IN SCHEMA "silver" GRANT USAGE, SELECT ON SEQUENCES TO "ban_app";
