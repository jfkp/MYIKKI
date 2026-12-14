# Correctif acquisition Cadastre — contrats V2

## Fichiers

- `acquire.py` : remplacement de `scripts/cadastre/acquire.py`

## Fonctionnalités

- Département unique : `selection.scope.type: department`, avec un ou plusieurs codes.
- Multi-départements : même configuration `department`, avec plusieurs codes.
- National : `selection.scope.type: national`, avec une liste explicite de codes départementaux.
- `--dry-run` : résolution du périmètre et du millésime, lecture seule des métadonnées de réutilisation, prévalidation HTTP des fichiers à télécharger, sans téléchargement, écriture Bronze, création de manifeste ni écriture PostgreSQL.

Le périmètre national n'effectue aucune découverte automatique : il conserve la sémantique de l'ancien script et doit être matérialisé par la liste explicite des départements.

## Exemple multi-départements

```yaml
selection:
  scope:
    type: department
    codes: ['30', '34', '66']
```

## Exemple national

```yaml
selection:
  scope:
    type: national
    codes: ['01', '02', '...']
```

La validation V2 est ajustée pour autoriser et exiger `codes` également pour `national`.

## Surcharges CLI

Les paramètres CLI remplacent uniquement les dimensions précisées. Sans surcharge, les valeurs du YAML sont utilisées. Le correctif ne nécessite aucune modification supplémentaire de `scripts/common/acquisition_contract.py` : conserve la version locale qui passe les 44 tests.

```powershell
# Configuration YAML par défaut
python -m scripts.cadastre.acquire --dry-run --layers parcelles

# Un département
python -m scripts.cadastre.acquire --departments 34 --dry-run --layers parcelles

# Plusieurs départements
python -m scripts.cadastre.acquire --departments 30 34 66 --dry-run --layers parcelles

# Périmètre national explicite
python -m scripts.cadastre.acquire --scope national --departments 01 02 30 34 75 --dry-run --layers parcelles

# Acquisition réelle multi-départements (sans --dry-run)
python -m scripts.cadastre.acquire --departments 30 34 66 --layers parcelles
```

Priorité : `--scope` remplace `selection.scope.type`, `--departments` remplace `selection.scope.codes`, `--layers` remplace les couches sélectionnées selon les règles du contrat. Si `--scope national` est utilisé sans `--departments`, les codes YAML sont utilisés s'ils existent ; sinon l'exécution est refusée clairement. Aucune découverte automatique nationale n'est effectuée.

## Commandes de validation

```powershell
python -m py_compile scripts/cadastre/acquire.py
python -m pytest -q tests/test_acquisition_contract.py tests/test_config_bundle.py
python -m scripts.cadastre.acquire --departments 30 34 66 --dry-run --layers parcelles
```

## Limites de validation

Les deux fichiers ont passé une compilation Python et des tests unitaires ciblés du résolveur de périmètre dans l'environnement de génération. Aucune exécution réelle contre le catalogue Etalab ni transaction PostgreSQL n'a été effectuée.
