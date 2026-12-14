# Générateur DDL PostgreSQL — stratégie idempotente

## Fichiers
- `database_generator_idempotent_v2.py` : version corrigée du générateur.
- `test_ddl_database_generator_idempotent_v2.py` : tests du générateur et de la politique de sécurité.

## Comportement idempotent
- Schémas : `CREATE SCHEMA IF NOT EXISTS`.
- Séquences : `CREATE SEQUENCE IF NOT EXISTS`.
- Tables : `CREATE TABLE IF NOT EXISTS`.
- PK / UNIQUE / CHECK : `DROP CONSTRAINT IF EXISTS`, puis `ADD CONSTRAINT`.
- FK internes : `DROP CONSTRAINT IF EXISTS`, puis `ADD CONSTRAINT`.
- FK externes : restent en revue/commentées par défaut. Si `include_external_fks=True`, elles sont aussi remplacées dans une transaction.
- Index : `DROP INDEX IF EXISTS`, puis `CREATE INDEX`.

Les fichiers de remplacement des contraintes, FK internes et index sont encadrés par `BEGIN` / `COMMIT`. Une erreur pendant le remplacement annule donc le fichier concerné et évite de laisser les contraintes supprimées dans un état validé.

Les noms de contraintes sans nom explicite sont déterministes. Pour les PK, UNIQUE et FK, les conventions PostgreSQL usuelles sont reprises afin de retrouver les contraintes créées par les anciennes versions du générateur. Les identifiants dépassant la limite PostgreSQL sont raccourcis avec un suffixe de hachage stable.

## Limite importante : les tables existantes
`CREATE TABLE IF NOT EXISTS` ne met pas à niveau une table déjà créée. Il ne compare pas les colonnes, types, nullabilités, valeurs par défaut ou propriétés identity avec le contrat. La stratégie rend la génération rejouable, mais ne constitue pas une migration complète du modèle de tables.

Pour une évolution de colonnes, il faudra décider explicitement entre `ALTER TABLE` généré et suppression/recréation de la table. Le générateur ne fait aucun `DROP TABLE`, `DROP SEQUENCE` ou `DROP SCHEMA`.

## Ordre d'exécution
Exécuter les scripts dans l'ordre numérique, après revue :
1. `01_schemas.sql`
2. `02_sequences.sql`
3. `03_tables.sql`
4. `04_constraints.sql`
5. `05_foreign_keys_internal.sql`
6. `06_foreign_keys_external_review.sql` (uniquement après validation explicite)
7. `07_indexes.sql`
8. `08_comments.sql`
9. `09_security.sql`

Les scripts générés ne sont jamais exécutés par le générateur. Les privilèges par défaut restent actifs pour `ban_owner` sur Silver, Meta et Gold. Les changements de propriétaire restent commentés, aucun rôle n'est créé/modifié et aucun droit TRUNCATE n'est accordé.

## Vérifications réalisées ici
- Compilation syntaxique Python du générateur : OK.
- Test de génération isolé avec objets factices : vérification des `DROP CONSTRAINT` / `ADD CONSTRAINT`, des FK, des index et de `CREATE TABLE IF NOT EXISTS` : OK.
- La suite pytest complète du projet n'a pas été exécutée ici : le dépôt `scripts.ddl` et ses modèles ne font pas partie des deux fichiers transmis. Exécuter les tests dans le dépôt local.
