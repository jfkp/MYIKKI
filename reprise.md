# Point de reprise technique — Projet BAN / Cadastre / BD TOPO

**Date : 14 décembre 2026**  
**Projet local :** `C:\ban-geolocalisation`  
**Sujet en cours :** Finalisation du moteur d'acquisition Cadastre conforme aux contrats de configuration V2.

---

# 1. Contexte général du projet

Le projet `ban-geolocalisation` vise à construire une plateforme de données géographiques structurée autour de plusieurs domaines :

- BAN (Base Adresse Nationale).
- Cadastre Etalab.
- BD TOPO IGN.
- Autres domaines géographiques à intégrer ultérieurement.

L'architecture distingue les couches suivantes :

- **Bronze** : acquisition et conservation des sources originales.
- **Silver** : normalisation et préparation des données.
- **Gold** : données métier consolidées et publiées.
- **Integration** : vues et objets permettant de rapprocher les domaines.

La configuration et les mécanismes techniques doivent être mutualisés autant que possible entre les domaines.

Le Cadastre constitue le modèle de référence pour l'implémentation des futurs domaines, notamment BD TOPO.

# 2. Environnement technique

- Windows / PowerShell.
- Python avec environnement virtuel `.venv`.
- PostgreSQL 19.
- PostGIS 3.7.0.
- Projet : `C:\ban-geolocalisation`.
- Base PostgreSQL actuelle : `myikki`.
- Fichier `.env` comme source de vérité pour le nom de la base.

Configuration :
```env
DB_NAME=myikki
```

La connexion PostgreSQL est centralisée dans :

```text
scripts/common/database.py
```

La fonction `get_connection()` utilise les paramètres du `.env`.

**Décision importante :** aucun nom physique de base de données ne doit être figé dans les contrats YAML ou les générateurs DDL.

# 3. Organisation technique

Les principaux répertoires concernés :

```text
ban-geolocalisation/
│
├── config/
│   ├── cadastre/
│   │   ├── acquisition.yaml
│   │   ├── ingestion.yaml
│   │   └── dataset.yaml
│   │
│   ├── bdtopo/
│   │   ├── acquisition.yaml
│   │   ├── ingestion.yaml
│   │   └── dataset.yaml
│   │
│   └── metadata-core.yaml
│
├── scripts/
│   ├── common/
│   │   ├── config_bundle.py
│   │   ├── content_store.py
│   │   ├── database.py
│   │   ├── metadata.py
│   │   └── paths.py
│   │
│   ├── cadastre/
│   │   ├── acquire.py
│   │   ├── catalog.py
│   │   └── validate.py
│   │
│   ├── bdtopo/
│   └── ddl/
│
├── data/
│   └── bronze/
│       └── cadastre/
│
└── tests/
```

Cette arborescence est indicative : vérifier les fichiers réellement présents avant toute modification.

# 4. Architecture des contrats V2

Le projet a évolué vers des contrats de configuration V2.

Les fichiers YAML doivent être indépendants du nom physique de la base de données.

Les contrats concernés :

- `config/cadastre/acquisition.yaml`
- `config/cadastre/ingestion.yaml`
- `config/cadastre/dataset.yaml`
- `config/bdtopo/acquisition.yaml`
- `config/bdtopo/ingestion.yaml`
- `config/metadata-core.yaml`

Le chargement des contrats est mutualisé par :

```python
from scripts.common.config_bundle import load_config_bundle
```

Le moteur Cadastre utilise :

```python
bundle = load_config_bundle("cadastre")
```

Le bundle expose notamment :

- `bundle.acquisition`
- `bundle.dataset`
- `bundle.dataset_id`
- `bundle.domain`

Les contrats doivent rester cohérents entre eux : sélection des ressources, définition physique des fichiers, règles d'acquisition et paramètres de stockage.

# 5. État de la configuration Acquisition Cadastre

Le fichier `config/cadastre/acquisition.yaml` a été transmis et examiné.

Il est en version 2.0.

Configuration actuelle :

```yaml
contract:
  name: acquisition
  version: '2.0'

dataset_ref: cadastre_etalab

source:
  type: http
  endpoint: https://cadastre.data.gouv.fr/data/etalab-cadastre
  adapter: cadastre_etalab
  url_resolution:
    adapter: cadastre_etalab
    rule: resolve_from_dataset_vintage_scope_and_layer
    url_pattern: null
    note: Ne pas figer un motif d'URL non validé ; l'adaptateur existant porte la résolution exacte.

selection:
  scope:
    type: department
    codes:
    - '34'
  vintage: latest
  layers:
  - parcelles
  - communes
  - sections
  - prefixes_sections
  - feuilles
  - batiments
  - lieux_dits
  - subdivisions_fiscales
  require_all_configured_layers: false
  allow_layer_override: true

execution:
  timeout_seconds: 300
  retries: 3
  chunk_size_bytes: 1048576
  resolve_vintage_before_download: true
  validate_http_status: true
  write_manifest: true
  validate_package: true
  compute_sha256: true

storage:
  bronze_root: data/bronze/cadastre
  content_addressable: true
  object_store: objects/sha256
  manifest_path: acquisitions/{acquisition_id}/manifest.json
  preserve_source_files: true
  acquisition_layout:
    objects: objects/sha256
    acquisitions: acquisitions/{acquisition_id}
    manifest: acquisitions/{acquisition_id}/manifest.json

distribution:
  package_format: gzip
  preserve_archive: true
  extract: false
  artifact_format: geojson

manifest:
  record_configured_vintage: true
  record_resolved_vintage: true
  record_scope: true
  record_selected_layers: true
  record_each_artifact:
  - layer
  - department_code
  - source_url
  - source_filename
  - stored_path
  - file_size_bytes
  - sha256
  - download_status
  - validation_status
  - acquired_at
  record_expected_and_actual_artifact_counts: true
```

## Paramètres de l'acquisition cible

- Source : Cadastre Etalab.
- Département : 34.
- Millésime configuré : `latest`.
- Couches : les huit couches ci-dessus.
- Format : GeoJSON.
- Compression : GZIP.
- Conservation de l'archive source : oui.
- Extraction : non.
- Stockage Bronze : adressé par contenu SHA-256.
- Manifeste : JSON.
- Persistance des métadonnées : PostgreSQL `myikki`.

# 6. Fichiers d'acquisition déjà transmis et examinés

Quatre fichiers ont été fournis le 14 décembre 2026.

## 6.1 `scripts/cadastre/acquire.py`

Fichier complet examiné : environ 1 094 lignes.

Il utilise :

```python
from scripts.common.config_bundle import load_config_bundle
from scripts.common.content_store import calculate_sha256, publish_content
from scripts.common.metadata import (
    complete_acquisition,
    create_acquisition,
    find_reusable_dataset,
    register_acquisition_dataset,
    register_content_object,
    register_dataset_version,
)
from scripts.common.paths import PROJECT_ROOT

from scripts.cadastre.catalog import build_layer_url, check_url, resolve_vintage
from scripts.cadastre.validate import validate_dataset
```

Il s'agit bien d'une version déjà adaptée au contrat V2, et non de l'ancienne version qui utilisait les clés `dataset`, `scope`, `acquisition` et `storage.bronze_dir`.

Fonctionnalités présentes :

- Résolution du périmètre départemental ou national.
- Surcharge des départements et des couches par CLI.
- Résolution du millésime.
- Vérification des définitions physiques des couches dans Dataset V2.
- Préparation des candidats réutilisables.
- Vérification de leur taille et de leur SHA-256.
- Prévalidation HTTP.
- Téléchargement avec retries.
- Validation GZIP et GeoJSON.
- Publication dans le Content Store.
- Enregistrement des métadonnées PostgreSQL.
- Génération d'un manifeste.
- Mode `--dry-run`.

## 6.2 `scripts/cadastre/catalog.py`

Fichier examiné : environ 271 lignes.

Fonctions principales :

```python
build_layer_url(...)
check_url(...)
discover_department(...)
resolve_vintage(...)
```

L'URL des ressources est construite selon le modèle :

```text
https://cadastre.data.gouv.fr/data/etalab-cadastre/
{vintage}/geojson/departements/{department}/
cadastre-{department}-{layer}.json.gz
```

Le contrôle de disponibilité utilise :

1. Requête HTTP HEAD.
2. GET avec Range en cas de réponse HEAD non concluante.

La résolution du millésime `latest` s'appuie sur les redirections HTTP.

Point à vérifier : si le serveur conserve `latest`, la fonction retourne `latest` et ne fournit pas de date réelle.

## 6.3 `scripts/cadastre/content_store.py`

Le fichier transmis est une façade de compatibilité :

```python
from scripts.common.content_store import (
    CHUNK_SIZE,
    DEFAULT_CONTENT_SUFFIX,
    calculate_sha256,
    publish_content,
    validate_sha256,
)
```

L'implémentation réelle se trouve donc dans :

```text
scripts/common/content_store.py
```

Ce dernier fichier doit encore être examiné.

## 6.4 `scripts/cadastre/validate.py`

Fichier examiné : environ 295 lignes.

Le validateur effectue :

- Vérification de l'existence du fichier.
- Vérification de sa taille non nulle.
- Vérification complète du flux GZIP.
- Vérification de la structure GeoJSON.
- Vérification du type `FeatureCollection`.
- Vérification du tableau `features`.
- Vérification individuelle des features.
- Vérification de la présence des propriétés et géométries.
- Comptage des features et des géométries nulles.
- Calcul du SHA-256.

Il utilise `ijson` pour parcourir les données en flux, ce qui évite de charger un GeoJSON volumineux intégralement en mémoire.

# 7. Anomalies déjà identifiées dans acquire.py

Ces points doivent être corrigés ou validés avant toute acquisition réelle.

## 7.1 Défaut de construction du répertoire d'acquisition

Le YAML prévoit :

```yaml
manifest_path: acquisitions/{acquisition_id}/manifest.json
```

Le code fait :

```python
manifest_relative_template = _safe_relative_path(
    manifest_template.format(acquisition_id="__ACQUISITION_ID__"),
    "storage.manifest_path",
)
acquisition_relative = manifest_relative_template.parent
```

Puis :

```python
acquisition_dir = bronze_root / acquisition_relative / acquisition_id_str
```

Cela ajoute une deuxième fois l'identifiant de l'acquisition au chemin.

Le résultat est incorrect :

```text
data/bronze/cadastre/
└── acquisitions/
    └── __ACQUISITION_ID__/
        └── <UUID>/
```

Alors que le manifeste est écrit ici :

```text
data/bronze/cadastre/
└── acquisitions/
    └── <UUID>/
        └── manifest.json
```

**Correction nécessaire :** construire le répertoire d'acquisition à partir du chemin du manifeste résolu avec le véritable UUID, sans ajouter une seconde fois l'identifiant.

## 7.2 Résolution du millésime `latest`

Le code appelle :

```python
vintage = resolve_vintage(...)
parse_vintage(vintage)
```

Or `resolve_vintage()` peut légitimement retourner `latest` si le serveur ne redirige pas vers une date.

`parse_vintage()` refuse cette valeur et exige une date ISO.

Il faut conserver l'exigence d'un millésime réel pour le versionnement logique, mais traiter explicitement le cas où le catalogue ne révèle pas la date.

Ne pas inventer de date et ne pas enregistrer arbitrairement `latest` comme millésime réel.

## 7.3 Traçabilité des réutilisations dans le manifeste

Le code distingue :

- `DOWNLOADED`
- `REUSED`

Mais le champ `download_status` peut indiquer `SUCCESS` pour un dataset réutilisé alors qu'aucun téléchargement n'a été effectué.

Il faut distinguer clairement :

- `DOWNLOADED`
- `REUSED`
- `FAILED`

La traçabilité doit permettre de savoir si le contenu a été téléchargé ou simplement réutilisé.

## 7.4 Paramètres déclaratifs V2 pas tous exploités

Le code utilise plusieurs paramètres V2 correctement :

- `source.endpoint`
- `execution.timeout_seconds`
- `execution.retries`
- `execution.chunk_size_bytes`
- `storage.bronze_root`
- `storage.object_store`

Cependant, plusieurs paramètres semblent être ignorés ou partiellement utilisés :

- `distribution.artifact_format`
- `manifest.record_each_artifact`
- `manifest.record_expected_and_actual_artifact_counts`
- `storage.acquisition_layout`

Il faudra décider si ces éléments doivent réellement piloter le moteur ou rester des déclarations contractuelles.

Ne pas ajouter de complexité inutile : conserver une implémentation simple et cohérente avec le contrat V2.

## 7.5 Gestion des erreurs et des statuts

Vérifier également :

- L'enregistrement de l'acquisition avant le téléchargement.
- La cohérence entre le statut du manifeste et celui de PostgreSQL.
- Le comportement si `create_acquisition()` échoue.
- Le comportement si `register_*()` échoue après publication du contenu.
- La gestion d'une acquisition partielle.
- L'absence de doublons lors d'une réexécution.

# 8. Fichiers encore attendus pour finaliser la revue

L'utilisateur est en train de transmettre les fichiers nécessaires.

Les quatre fichiers prioritaires :

```text
scripts/common/config_bundle.py
scripts/common/metadata.py
scripts/common/content_store.py
config/cadastre/dataset.yaml
```

Ces fichiers sont indispensables pour vérifier :

| Fichier | Contrôles à effectuer |
|---|---|
| `config_bundle.py` | Interface du bundle, cohérence des propriétés utilisées par acquire.py, validation des contrats |
| `metadata.py` | Insertions PostgreSQL, statuts, relations, critères de réutilisation, transactions |
| `content_store.py` | Publication atomique, calcul SHA-256, collisions, réutilisation physique |
| `dataset.yaml` | Définition des huit couches, formats, compression, noms de fichiers, source |

Ne pas redemander les quatre premiers fichiers déjà reçus.

# 9. État de la base PostgreSQL et du DDL

La base de développement est maintenant :

```text
myikki
```

Le générateur DDL V2 a été adapté pour ne plus dépendre d'un nom de base physique.

Dernier résultat connu :

- 137 objets.
- 2 888 colonnes.
- 445 contraintes.
- 452 index.
- 138 clés étrangères internes.
- 0 clé étrangère externe.
- Rapport de validation : `valid=true`.
- 0 erreur.
- 0 avertissement.

Les fichiers SQL générés se trouvent dans :

```text
generated/ddl_v2_external_db/
```

Fichiers :

```text
01_schemas.sql
02_sequences.sql
03_tables.sql
04_constraints.sql
05_foreign_keys_internal.sql
06_foreign_keys_external_review.sql
07_indexes.sql
08_comments.sql
09_security.sql
```

Les tests ciblés DDL ont donné :

```text
46 passed in 2.94s
```

La suite complète avait précédemment échoué à la collecte sur deux problèmes distincts :

- Import de `scripts.cadastre.metadata` introuvable dans un test ancien.
- Import de `fuse_models` dans `tests/test_model.py`, alors que l'API du package expose notamment `merge_models`.

Ne pas confondre ces problèmes avec les tests spécifiques de l'acquisition Cadastre.

**Important :** ne pas supposer que les scripts DDL ont été exécutés dans PostgreSQL. Vérifier l'état réel avant de les lancer.

# 10. État Gold Cadastre à préserver

Le snapshot Gold Cadastre actif à préserver est :

```text
66c070f8-2aab-4eb3-9307-921928992670
```

Domaine :

```text
cadastre
```

Périmètre :

```text
department:34
```

État connu :

- 1 332 715 parcelles.
- 1 332 715 identifiants distincts.
- Aucun identifiant manquant.
- Aucun doublon d'identifiant.
- Aucune commune manquante.
- Aucune section manquante.
- Six géométries invalides réparées en Gold.
- Géométries finales de type MultiPolygon.

Ne pas toucher à Gold pendant la finalisation de l'acquisition Cadastre.

# 11. BD TOPO : contexte utile pour la suite

L'acquisition BD TOPO a déjà fait l'objet d'une exploration.

Source IGN :

```text
BDTOPO_3-5_TOUSTHEMES_GPKG_LAMB93_D034_2026-09-15
```

Format :

- Archive `.7z`.
- GeoPackage.
- Projection Lambert 93 (EPSG:2154).

Un téléchargement brut a été réalisé, avec conservation de l'archive et génération d'un manifeste.

Le GeoPackage contient notamment :

- `batiment` : 958 488 objets.
- `batiment_rnb_lien_bdtopo` : 873 232 objets.
- `adresse_ban` : 533 280 objets.

Le domaine BD TOPO comporte 56 couches déclarées.

L'acquisition Cadastre doit être finalisée et validée avant de transposer son architecture à BD TOPO.

# 12. Plan de reprise opérationnel

L'ordre de travail à respecter est le suivant.

## Étape 1 — Recevoir les fichiers manquants

Examiner les quatre fichiers mentionnés au chapitre 8.

Ne pas modifier de code avant d'avoir compris les interfaces et les contrats.

## Étape 2 — Audit de cohérence

Vérifier les correspondances entre :

- `acquisition.yaml`
- `dataset.yaml`
- `config_bundle.py`
- `acquire.py`
- `metadata.py`
- `content_store.py`
- `catalog.py`
- `validate.py`

L'objectif est de corriger les défauts réellement constatés sans reconstruire toute l'architecture.

## Étape 3 — Corriger le moteur

Fournir le code complet des fichiers qui nécessitent une correction.

Priorités :

1. Chemin d'acquisition et du manifeste.
2. Résolution du millésime.
3. Traçabilité des téléchargements et réutilisations.
4. Cohérence du manifeste V2.
5. Gestion des erreurs et des statuts PostgreSQL.
6. Publication atomique dans Bronze.

Ne pas modifier BAN, BD TOPO ou Gold dans cette étape.

## Étape 4 — Tests automatisés

Créer ou adapter les tests ciblés pour couvrir les comportements corrigés.

Lancer au minimum :

```powershell
python -m pytest -q tests/test_config_bundle.py
```

Puis les tests d'acquisition et de validation disponibles.

Ne pas annoncer de tests réussis sans disposer de leur résultat réel.

## Étape 5 — Dry-run Cadastre

Commande cible :

```powershell
python -m scripts.cadastre.acquire --dry-run
```

Le résultat attendu doit confirmer :

- Millésime résolu.
- Département 34.
- Huit couches sélectionnées.
- Nombre de datasets attendu : 8.
- Disponibilité des URL pour les datasets à télécharger.
- Nombre de réutilisations possibles.
- Nombre de téléchargements prévus.
- Aucune écriture en base.
- Aucun téléchargement.
- Aucune écriture Bronze.

Si le catalogue ne résout pas le millésime, ne pas passer à l'acquisition réelle avant d'avoir traité ce point.

## Étape 6 — Acquisition réelle

Uniquement après validation du dry-run :

```powershell
python -m scripts.cadastre.acquire
```

Contrôler ensuite :

- Statut global.
- Nombre de datasets réussis et échoués.
- Nombre de réutilisations.
- Nombre de téléchargements.
- Manifeste JSON.
- Fichiers physiques dans Bronze.
- SHA-256.
- Enregistrements dans les tables `meta`.

## Étape 7 — Préparer ensuite le chargement Silver

Ne pas mélanger acquisition et chargement Silver.

La prochaine étape fonctionnelle sera la validation de la chaîne Bronze vers Silver, en conservant la séparation des responsabilités.

---

# 13. Décisions et règles à respecter

1. Le contrat V2 est la référence : ne pas revenir à l'ancien format YAML.
2. Le nom de la base est défini dans `.env`, jamais dans les contrats.
3. Le Content Store commun est utilisé pour les objets adressés par contenu.
4. Le SHA-256 est la référence d'identité physique des fichiers.
5. Les données sources Bronze doivent être conservées sans transformation.
6. La validation des fichiers doit intervenir avant leur publication.
7. Le manifeste doit assurer une traçabilité complète des acquisitions.
8. Les métadonnées techniques sont mutualisées.
9. Le Cadastre reste le modèle de référence pour BD TOPO.
10. Ne pas modifier le Gold Cadastre actif pendant ce chantier.
11. Ne pas lancer l'acquisition réelle avant validation du dry-run.
12. Privilégier des corrections ciblées plutôt qu'une refonte non nécessaire.

---

# 14. Message à utiliser pour reprendre dans un nouveau chat

Nous reprenons le projet `C:\ban-geolocalisation`, sur la finalisation de l'acquisition Cadastre Etalab.

Le contexte technique complet figure dans ce document.

Nous travaillons avec les contrats V2. La configuration Acquisition Cadastre est déjà en V2 et cible le département 34, le millésime `latest` et huit couches : parcelles, communes, sections, prefixes_sections, feuilles, batiments, lieux_dits et subdivisions_fiscales.

J'ai déjà transmis les fichiers `scripts/cadastre/acquire.py`, `catalog.py`, `content_store.py` (façade) et `validate.py`. Ils ont été examinés.

Trois anomalies principales ont été identifiées dans `acquire.py` :
- Construction incorrecte du répertoire d'acquisition, avec duplication possible de l'identifiant.
- Gestion incomplète du cas où le catalogue conserve le millésime `latest`.
- Champ `download_status` incorrect pour les datasets réutilisés.

Il reste à examiner les fichiers suivants, que je suis en train de transmettre :
- `scripts/common/config_bundle.py`
- `scripts/common/metadata.py`
- `scripts/common/content_store.py`
- `config/cadastre/dataset.yaml`

Commence par examiner ces fichiers, puis réalise l'audit de cohérence complet avant de proposer les corrections.

Je souhaite recevoir les fichiers corrigés complets et les tests associés. Ensuite, nous effectuerons un dry-run sur les huit couches du département 34, avant de lancer l'acquisition réelle.

Ne touche pas à Gold Cadastre, BAN ou BD TOPO pendant cette étape. Préserve le contrat V2 et l'architecture mutualisée.
