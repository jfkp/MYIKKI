# Correctif DDL Generator V2 — génération non destructive

## Fichiers à remplacer

- `scripts/ddl/database_generator.py`
- `tests/test_ddl_database_generator.py`

Le modèle intermédiaire (`models.py`), le normaliseur et les contrats de domaines ne sont pas remplacés par ce correctif.

## Changements

1. PK, UNIQUE et CHECK : le générateur n'émet plus de `DROP CONSTRAINT`. Il ajoute une contrainte dans un bloc `DO` uniquement si ce nom de contrainte n'existe pas déjà sur cette table.
2. FK internes et externes incluses : même stratégie non destructive ; aucune FK existante n'est supprimée.
3. Index : génération avec `CREATE INDEX IF NOT EXISTS`, sans `DROP INDEX` préalable.
4. IDENTITY : `ALWAYS` et `BY DEFAULT` sont conservés explicitement. La valeur ambiguë `IDENTITY` est désormais refusée : le contrat doit indiquer le mode attendu.
5. Manifeste : la stratégie générée précise qu'il n'y a pas de réconciliation des définitions déjà présentes.
6. Sécurité : aucune modification des droits. Les GRANT de `ban_app` sur le périmètre généré restent inchangés.

## Important : mode de fonctionnement

Ce correctif rend la génération réexécutable sans supprimer les contraintes/index existants. Il ne transforme pas le générateur en outil de migration différentielle :

- `CREATE TABLE IF NOT EXISTS` ne modifie pas les colonnes d'une table déjà présente ;
- si une contrainte de même nom existe, elle est conservée ;
- si un index de même nom existe, il est conservé.

Une divergence de définition doit faire l'objet d'une migration dédiée et revue, pas d'un DROP automatique.

## Mode IDENTITY dans `config/metadata-core.yaml`

Pour les deux colonnes de la base actuellement en `GENERATED ALWAYS AS IDENTITY`, définir explicitement :

```yaml
generation: ALWAYS
```

Il s'agit de `meta.acquisition_dataset.acquisition_dataset_id` et `meta.dataset_version.dataset_version_id`.

Ne pas utiliser `generation: IDENTITY`, désormais rejeté car il ne distingue pas `ALWAYS` de `BY DEFAULT`.

## Application depuis PowerShell

Depuis `C:\ban-geolocalisation`, extraire l'archive à la racine du dépôt en conservant les chemins. Puis lancer :

```powershell
python -m pytest -q tests/test_ddl_database_generator.py
python -m pytest -q tests/test_metadata_core.py
```

Puis régénérer dans un nouveau répertoire afin de conserver la génération précédente pour comparaison :

```powershell
python -m scripts.ddl.generate `
  --metadata-core config/metadata-core.yaml `
  --config config/cadastre/dataset.yaml,config/cadastre/ingestion.yaml `
  --config config/bdtopo/dataset.yaml,config/bdtopo/ingestion.yaml `
  --output generated/ddl_all_v2
```

Contrôles attendus dans les nouveaux SQL :

- aucun `DROP CONSTRAINT` dans `04_constraints.sql` ni `05_foreign_keys_internal.sql` ;
- aucun `DROP INDEX` dans `07_indexes.sql` ;
- `CREATE INDEX IF NOT EXISTS` pour chaque index ;
- blocs `DO $ddl$` pour les contraintes ;
- `GENERATED ALWAYS AS IDENTITY` pour les deux colonnes Meta indiquées.

Ne pas exécuter les SQL avant revue de la nouvelle génération.
