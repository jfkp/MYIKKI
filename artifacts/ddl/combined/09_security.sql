-- Droits applicatifs
-- Généré automatiquement. Revue requise avant exécution.

-- Rôle propriétaire/exécutant attendu : ban_owner
-- Rôle applicatif préexistant attendu : ban_app
-- Aucun rôle n'est créé ou modifié par ce générateur.
GRANT USAGE ON SCHEMA "gold" TO "ban_app";
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA "gold" TO "ban_app";
ALTER DEFAULT PRIVILEGES FOR ROLE "ban_owner" IN SCHEMA "gold" GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO "ban_app";
GRANT USAGE ON SCHEMA "meta" TO "ban_app";
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA "meta" TO "ban_app";
ALTER DEFAULT PRIVILEGES FOR ROLE "ban_owner" IN SCHEMA "meta" GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO "ban_app";
GRANT USAGE ON SCHEMA "silver" TO "ban_app";
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA "silver" TO "ban_app";
ALTER DEFAULT PRIVILEGES FOR ROLE "ban_owner" IN SCHEMA "silver" GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO "ban_app";
