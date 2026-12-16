# Patch d'implémentation BD TOPO V2 — première version

Ce patch est construit à partir des fichiers transmis dans la conversation. Il est destiné à être appliqué par superposition dans `C:\ban-geolocalisation`.

## Décisions implémentées

- `department` : un ou plusieurs départements explicites.
- `national` : couverture nationale matérialisée par une liste explicite de départements ; aucune découverte automatique dans cette version.
- Une demande d'acquisition globale possède un `acquisition_id` et conserve son `scope_type` global.
- Les ressources physiques `dataset_version` et `acquisition_dataset` restent enregistrées par département.
- L'ingestion Silver lit le périmètre réellement enregistré dans `meta.acquisition`, puis traite chaque département comme une unité indépendante.
- Le lecteur GeoPackage utilise SQLite en lecture seule et parcourt les lignes sans charger la couche entière en mémoire.
- Les géométries GeoPackage sont extraites en WKB brut ; aucune conversion Shapely/GeoJSON, reprojection ou réparation n'est effectuée.
- Le writer utilise `ST_GeomFromWKB` pour le GeoPackage et conserve `ST_GeomFromGeoJSON` pour le GeoJSON.
- `silver.loading.strategy: append` explicite la conservation des chargements Silver. La stratégie racine `loading.strategy: truncate_reload` reste inchangée et n'est pas interprétée par le loader Silver. Son exécution relève du processus Gold/snapshot, qui n'est pas implémenté dans ce patch.

## Fichiers

Les chemins dans l'archive sont relatifs à la racine du projet.

- `scripts/common/scope.py` : contrat commun de normalisation et expansion des périmètres.
- `scripts/common/acquisition_contract.py` : le national exige désormais une liste explicite.
- `scripts/common/metadata.py` : ajout de `get_acquisition_scope()`.
- `scripts/bdtopo/acquire.py` : acquisition départementale, multi-départementale et nationale par liste explicite.
- `scripts/ingestion/readers/geopackage_reader.py` : nouveau lecteur streaming.
- `scripts/ingestion/readers/__init__.py` : expose GeoJSONReader et GeoPackageReader.
- `scripts/ingestion/writers/postgres_writer.py` : support WKB.
- `scripts/ingestion/load_silver.py` : sélection du lecteur selon le contrat, expansion des scopes et lecture du périmètre réel en base.
- `config/bdtopo/ingestion.yaml` : séparation explicite de la stratégie Silver append et de la stratégie Gold truncate_reload.
- `tests/` : tests unitaires du lecteur, du périmètre et du writer WKB.

## Application

1. Faire une copie de sauvegarde des fichiers actuels.
2. Extraire l'archive à la racine `C:\ban-geolocalisation`, en conservant l'arborescence.
3. Vérifier les différences YAML avant remplacement, notamment les éventuels ajustements locaux.
4. Ne pas remplacer les autres contrats ou scripts non inclus dans le patch.

## Tests

Depuis la racine du projet :

```powershell
python -m pytest -q tests/test_geopackage_reader.py tests/test_scope.py tests/test_postgres_writer_wkb.py
python -m py_compile scripts/ingestion/load_silver.py scripts/ingestion/readers/geopackage_reader.py scripts/ingestion/writers/postgres_writer.py scripts/bdtopo/acquire.py scripts/common/scope.py scripts/common/metadata.py scripts/common/acquisition_contract.py
```

Le test writer est automatiquement ignoré si `psycopg` n'est pas installé dans l'environnement de test.

## Limites à valider avant le premier chargement

- Les types et dimensions WKB observés dans chaque couche réelle doivent correspondre au DatasetContract.
- La convention IGN de nommage des archives doit rester celle vérifiée par `resolve_ign_archive()`.
- Les tests fournis ne remplacent pas un dry-run complet sur le GeoPackage réel D034.
- La construction Gold et l'activation atomique des snapshots ne sont pas implémentées par ce patch.
