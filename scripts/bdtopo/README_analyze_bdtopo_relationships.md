# Contrôle des références logiques BD TOPO 3.5

## Objectif
Analyser en lecture seule les champs de liens identifiés dans le contrat BD TOPO et comparer leurs identifiants aux `cleabs` des couches cibles du GeoPackage D034.

Le script :
- lit les couches et attributs depuis `dataset.yaml` ;
- vérifie 32 champs candidats de référence ;
- découpe les valeurs multiples sur `/` ;
- traite `lien_vers_objet_support` comme une référence polymorphe vers les classes candidates déclarées ;
- distingue les cibles absentes du GeoPackage ;
- produit des rapports JSON, CSV et Markdown ;
- ne modifie ni le GeoPackage ni le YAML.

## Prérequis
Python 3.10+ recommandé. Dépendance :
```powershell
python -m pip install PyYAML
```
`sqlite3` est inclus dans Python. Aucune dépendance GeoPandas/Fiona/Shapely n'est nécessaire.

## Installation dans le projet
Copier `analyze_bdtopo_relationships.py` dans :
```text
scripts/bdtopo/analyze_relationships.py
```

## Exécution depuis la racine du projet
Adapter uniquement le chemin du GeoPackage si nécessaire :
```powershell
python scripts/bdtopo/analyze_relationships.py `
  --gpkg "data/bronze/bdtopo/objects/sha256/4d/4dd23aa842a261fcd5ca798bea1699c6f3cceda81656e7c8c8445e206052e15b.gpkg" `
  --dataset "config/bdtopo/dataset.yaml" `
  --output-dir "reports/bdtopo/relationships"
```

Si le fichier est stocké ailleurs, fournir son chemin réel à `--gpkg`.

## Fichiers produits
Dans `reports/bdtopo/relationships/` :
- `bdtopo_relationships_D034.json` : résultats détaillés, cibles et échantillons d'identifiants non résolus ;
- `bdtopo_relationships_D034.csv` : tableau exploitable dans Excel ;
- `bdtopo_relationships_D034.md` : synthèse lisible.

## Interprétation
- `ALL_REFERENCES_RESOLVED` : toutes les occurrences non nulles ont été retrouvées dans au moins une couche cible.
- `UNRESOLVED_REFERENCES_FOUND` : certaines occurrences n'ont pas été retrouvées. Il faut examiner les échantillons avant de conclure à une anomalie.
- `TARGET_INCOMPLETE` : une couche cible est absente du GeoPackage ou ne possède pas `cleabs`. Les valeurs ne sont pas déclarées invalides : elles ne sont pas vérifiables dans cette livraison.
- `TO_CONFIRM_TARGET` : cible à confirmer.
- `NO_REFERENCE_VALUES` : aucun identifiant non nul dans le champ.
- `SOURCE_LAYER_ABSENT` / `SOURCE_FIELD_ABSENT` : écart entre contrat et GeoPackage.

## Limites importantes
1. Le contrôle compare les identifiants textuels exacts après suppression des espaces en bordure. Il ne normalise pas la casse ni les formats.
2. Les champs multiples sont découpés sur `/`, conformément aux conventions IGN documentées pour les champs concernés.
3. Pour les liens polymorphes, le script recherche l'identifiant dans toutes les couches candidates. Il ne déduit pas la classe cible à partir de la seule valeur.
4. Le script ne vérifie pas les règles métier plus fines (nature de l'objet cible, appartenance administrative, cohérence topologique, cardinalité fonctionnelle).
5. Les couches cibles absentes du GeoPackage D034 sont signalées comme non vérifiables dans ce périmètre.
6. Ce rapport est exploratoire. Il ne crée aucune FK et ne modifie pas `relationships.references` dans `dataset.yaml`.

## Validation
Le script a été vérifié syntaxiquement et exécuté sur un GeoPackage SQLite miniature de test, avec des références valides, invalides et nulles. Il reste à l'exécuter sur le GeoPackage réel D034 dans l'environnement local du projet.
