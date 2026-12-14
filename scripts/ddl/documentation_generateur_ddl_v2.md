# Générateur DDL V2 --- Documentation d'implémentation

**Projet :** BAN / Cadastre / BD TOPO\
**Base cible :** PostgreSQL `ban_geolocalisation`\
**Périmètre :** architecture du générateur DDL V2, mécanismes de
traitement, génération SQL, sécurité et commandes d'utilisation / de
test.

------------------------------------------------------------------------

## 1. Objectif et périmètre

Le générateur DDL V2 transforme les contrats de configuration des
domaines (notamment `dataset.yaml` et `ingestion.yaml`) en un modèle DDL
intermédiaire, puis en fichiers SQL PostgreSQL.

Il vise à mutualiser la génération entre plusieurs domaines ---
notamment Cadastre et BD TOPO --- sans mélanger leurs définitions
fonctionnelles. Les contrats décrivent les datasets, couches, structures
et dépendances ; le générateur consolide ces informations et produit les
artefacts SQL.

Cette documentation décrit les mécanismes établis dans l'implémentation
et les décisions validées dans les tests. Elle ne prétend pas décrire
des comportements qui ne sont pas couverts par le code ou les tests
connus.

## 2. Architecture fonctionnelle

Le traitement est organisé autour des étapes suivantes :

1.  **Chargement des contrats** : lecture des fichiers de configuration.
2.  **Normalisation** : conversion des contrats en modèle DDL
    intermédiaire commun.
3.  **Fusion** : regroupement de plusieurs modèles de domaines en un
    modèle consolidé.
4.  **Validation** : contrôles de cohérence du modèle.
5.  **Résolution des dépendances** : détermination de l'ordre nécessaire
    à la génération.
6.  **Génération SQL** : production des fichiers PostgreSQL et du
    manifeste.

Les principaux modules identifiés dans le package `scripts/ddl/` sont :

  -----------------------------------------------------------------------
  Module / composant                  Responsabilité
  ----------------------------------- -----------------------------------
  `contracts.loader`                  Chargement des contrats de
                                      configuration

  `normalizer.py`                     Normalisation des contrats en
                                      objets du modèle DDL

  `merger.py`                         Fusion de modèles ou de fichiers de
                                      configuration

  `models.py`                         Structures du modèle intermédiaire

  `validator.py`                      Validation du modèle

  `dependency_resolver.py`            Résolution des dépendances

  `database_generator.py`             Génération des fichiers SQL et du
                                      manifeste

  `__init__.py`                       Exposition de l'API publique du
                                      package
  -----------------------------------------------------------------------

L'API publique exposée dans `scripts/ddl/__init__.py` comprend notamment
:

-   `load_bundle`
-   `normalize_bundle`
-   `merge_models`
-   `merge_files`
-   `MergeError`

## 3. Modèle intermédiaire

Le générateur ne construit pas directement le SQL à partir de chaque
YAML. Les contrats sont d'abord convertis en objets intermédiaires,
notamment :

-   `DDLModel` : modèle consolidé ;
-   `DomainContext` : contexte d'un domaine et de ses schémas ;
-   `PhysicalObject` : objet physique à générer ;
-   `Column` : définition d'une colonne ;
-   `Constraint` : contrainte ;
-   `Index` : index ;
-   `Sequence` : séquence ;
-   `ExternalObject` et `LogicalRelationship` : références ou relations
    représentées dans le modèle ;
-   `Security` et `SecurityProfile` : politique de sécurité applicative.

Cette séparation permet de mutualiser les traitements entre domaines et
de limiter les dépendances directes entre la configuration métier et le
générateur SQL.

## 4. Chargement, normalisation et fusion

### 4.1 Chargement des contrats

Le point d'entrée de chargement est `load_bundle`. Il prend en charge
les contrats de configuration fournis au générateur.

Dans l'usage courant, les configurations d'un domaine sont fournies sous
forme de paire :

-   `dataset.yaml`
-   `ingestion.yaml`

Plusieurs paires peuvent être fournies afin de construire un modèle
multi-domaines.

### 4.2 Normalisation

`normalize_bundle` convertit les contrats chargés en modèle
intermédiaire.

La normalisation porte notamment sur le contexte du domaine, les objets
physiques, les colonnes, les contraintes, les index, les séquences, les
références et la sécurité.

La politique de sécurité applicative est construite par
`_application_security()` dans `normalizer.py`. Elle est ensuite portée
par `model.security`.

### 4.3 Fusion

`merge_models` et `merge_files` permettent de consolider plusieurs
configurations/domaines.

La fusion est réalisée dans `merger.py`. Le module retenu dans
l'implémentation est `merger.py` ; `fusion.py` n'est pas le module de
référence.

### 4.4 Validation et dépendances

Le modèle consolidé est soumis aux contrôles de validation. Le résolveur
de dépendances détermine les dépendances à prendre en compte pour
organiser la génération.

Il faut distinguer les notions suivantes :

-   **référence logique** : relation sémantique entre données ;
-   **dépendance de chargement** (`depends_on`) : ordre nécessaire au
    processus d'ingestion ;
-   **clé étrangère physique** (`foreign_key`) : contrainte
    relationnelle effectivement matérialisée en base.

Ces notions ne sont pas interchangeables. Une référence logique ne doit
pas être transformée automatiquement en clé étrangère physique.

## 5. Génération des fichiers SQL

Le générateur SQL est implémenté dans
`scripts/ddl/database_generator.py`, avec comme point d'entrée
`generate_sql_files()`.

Les fichiers générés sont numérotés par étape. Les fichiers rencontrés
dans l'implémentation comprennent notamment :

  Fichier              Contenu
  -------------------- ---------------------------------------------
  `01_schemas.sql`     Création des schémas
  `02_sequences.sql`   Séquences explicites
  `03_tables.sql`      Tables et colonnes
  `08_comments.sql`    Commentaires SQL
  `09_security.sql`    Droits applicatifs et privilèges par défaut

Le générateur produit également un manifeste décrivant le résultat de
génération, avec notamment des informations de base, de stockage, de
rôles et des compteurs d'objets.

La génération peut également produire d'autres fichiers selon les objets
et fonctionnalités présents dans le modèle. La liste ci-dessus n'est
donc pas une spécification exhaustive de tous les artefacts possibles.

## 6. Politique de sécurité PostgreSQL validée

### 6.1 Rôles

La politique distingue :

-   `ban_owner` : rôle propriétaire et rôle attendu pour créer les
    objets ;
-   `ban_app` : rôle applicatif utilisé pour accéder aux données.

Le générateur ne crée ni ne modifie les rôles PostgreSQL. Les commandes
de changement de propriétaire restent commentées dans les fichiers de
création concernés.

Les mots de passe et la création effective des rôles sont gérés
séparément.

### 6.2 Schémas concernés

Le rôle `ban_app` reçoit des droits sur les trois schémas :

-   `silver`
-   `meta`
-   `gold`

Le générateur construit la liste à partir du `DomainContext` :
`silver_schema`, `metadata_schema` et `gold_schema`. Pour un modèle sans
contexte de domaine, il utilise les schémas des objets présents dans le
modèle, sans exclusion arbitraire de `gold`.

### 6.3 Droits sur les objets existants

Pour chacun des trois schémas, le fichier `09_security.sql` contient les
droits suivants :

  Cible                  Privilèges
  ---------------------- ----------------------------------
  Schéma                 `USAGE`
  Tables existantes      `SELECT, INSERT, UPDATE, DELETE`
  Séquences existantes   `USAGE, SELECT`

Aucun droit `TRUNCATE` n'est accordé à `ban_app`.

Exemple pour `gold` :

``` sql
GRANT USAGE ON SCHEMA "gold" TO "ban_app";
GRANT SELECT, INSERT, UPDATE, DELETE
ON ALL TABLES IN SCHEMA "gold" TO "ban_app";
GRANT USAGE, SELECT
ON ALL SEQUENCES IN SCHEMA "gold" TO "ban_app";
```

Les mêmes commandes sont produites pour `silver` et `meta`.

### 6.4 Privilèges par défaut pour les futurs objets

Les commandes `ALTER DEFAULT PRIVILEGES` sont désormais générées comme
des instructions SQL actives, et non comme des commentaires.

Pour les tables :

``` sql
ALTER DEFAULT PRIVILEGES FOR ROLE "ban_owner"
IN SCHEMA "gold"
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO "ban_app";
```

Pour les séquences :

``` sql
ALTER DEFAULT PRIVILEGES FOR ROLE "ban_owner"
IN SCHEMA "gold"
GRANT USAGE, SELECT ON SEQUENCES TO "ban_app";
```

Deux commandes sont générées par schéma, soit six commandes pour
`silver`, `meta` et `gold`.

**Condition d'application :** les privilèges par défaut définis
`FOR ROLE "ban_owner"` s'appliquent aux objets futurs créés par ce rôle.
Si les objets sont créés par un autre rôle, ces privilèges par défaut ne
s'appliquent pas à ces objets. Le rôle exécutant ces commandes doit
également être autorisé à modifier les privilèges par défaut de
`ban_owner` (par exemple en étant membre de ce rôle ou
superutilisateur).

### 6.5 Propriétaires et rôles

Les commandes de changement de propriétaire restent commentées,
notamment :

-   `ALTER SCHEMA ... OWNER TO ...`
-   `ALTER TABLE ... OWNER TO ...`
-   `ALTER SEQUENCE ... OWNER TO ...`

Les commandes de création ou de modification de rôles ne sont pas
générées comme instructions actives. La génération des droits
applicatifs ne doit donc pas être confondue avec la création préalable
des rôles et la mise en place effective du propriétaire.

## 7. Commandes de génération

Depuis la racine du dépôt :

``` powershell
cd C:\ban-geolocalisation
```

Activer l'environnement virtuel si nécessaire :

``` powershell
.\.venv\Scripts\Activate.ps1
```

### 7.1 Génération multi-domaines Cadastre + BD TOPO

Commande utilisée pour fournir les deux paires de contrats :

``` powershell
python -m scripts.ddl.generate `
  --config "config/cadastre/dataset.yaml,config/cadastre/ingestion.yaml" `
  --config "config/bdtopo/dataset.yaml,config/bdtopo/ingestion.yaml" `
  --output "generated/ddl" `
  --owner ban_owner `
  --app-role ban_app
```

Paramètres :

  -----------------------------------------------------------------------
  Paramètre                           Rôle
  ----------------------------------- -----------------------------------
  `--config`                          Paire de contrats
                                      `dataset.yaml,ingestion.yaml` ;
                                      répétable pour plusieurs domaines

  `--output`                          Répertoire de sortie des artefacts

  `--owner`                           Nom du rôle propriétaire utilisé
                                      dans les commandes générées

  `--app-role`                        Nom du rôle applicatif destinataire
                                      des droits
  -----------------------------------------------------------------------

Les chemins sont relatifs à la racine du dépôt dans cet exemple.

### 7.2 Vérifier les fichiers générés

Après génération, examiner notamment :

``` powershell
Get-ChildItem generated/ddl
Get-Content generated/ddl/09_security.sql
```

Contrôler dans `09_security.sql` :

1.  la présence des `GRANT` pour `silver`, `meta` et `gold` ;
2.  les droits `SELECT, INSERT, UPDATE, DELETE` sur les tables ;
3.  les droits `USAGE, SELECT` sur les séquences ;
4.  les six commandes `ALTER DEFAULT PRIVILEGES` actives ;
5.  l'absence de `TRUNCATE` ;
6.  l'absence de commandes actives `CREATE ROLE` et `ALTER ROLE`.

La génération SQL ne prouve pas que les commandes ont été exécutées dans
PostgreSQL. Une vérification en base est nécessaire après exécution.

## 8. Commandes de tests

Les tests sont exécutés depuis la racine du dépôt avec `pytest`.

### 8.1 Tests ciblés du résolveur et du générateur SQL

``` powershell
python -m pytest -q `
  tests/test_ddl_dependency_resolver.py `
  tests/test_ddl_database_generator.py
```

Résultat validé lors de la dernière exécution :

``` text
13 passed
```

### 8.2 Cinq suites DDL

``` powershell
python -m pytest -q `
  tests/test_ddl_normalizer.py `
  tests/test_ddl_merger.py `
  tests/test_ddl_validator.py `
  tests/test_ddl_dependency_resolver.py `
  tests/test_ddl_database_generator.py
```

Résultat validé lors de la dernière exécution :

``` text
37 passed
```

Ces 37 tests couvrent les cinq suites listées. Ils ne constituent pas
une affirmation selon laquelle l'intégralité des tests du dépôt a été
exécutée.

### 8.3 Tests séparés déjà utilisés

Normalisation :

``` powershell
python -m pytest -q tests/test_ddl_normalizer.py
```

Fusion et validation :

``` powershell
python -m pytest -q `
  tests/test_ddl_merger.py `
  tests/test_ddl_validator.py
```

Résolution des dépendances et génération SQL :

``` powershell
python -m pytest -q `
  tests/test_ddl_dependency_resolver.py `
  tests/test_ddl_database_generator.py
```

## 9. État de validation et limites

### Validé

-   Normalisation des contrats dans le modèle intermédiaire.
-   Fusion de modèles multi-domaines.
-   Validation du modèle.
-   Résolution des dépendances.
-   Génération SQL PostgreSQL.
-   Droits applicatifs sur `silver`, `meta` et `gold`.
-   Privilèges par défaut actifs pour les tables et séquences futures
    créées par `ban_owner`.
-   Maintien des commandes de changement de propriétaire en
    commentaires.
-   Absence de droit `TRUNCATE` pour `ban_app`.
-   Cinq suites DDL : **37 tests réussis**.

### À ne pas déduire des tests

Les tests automatisés cités vérifient le modèle et les fichiers SQL
générés. Ils ne démontrent pas à eux seuls :

-   que les rôles `ban_owner` et `ban_app` existent dans l'instance
    PostgreSQL ;
-   que le script SQL a été exécuté ;
-   que l'utilisateur exécutant les `ALTER DEFAULT PRIVILEGES` dispose
    des autorisations nécessaires ;
-   que les futurs objets seront effectivement créés par `ban_owner` ;
-   que les privilèges effectifs en base correspondent aux fichiers
    générés après exécution.

Ces points nécessitent une vérification opérationnelle dans PostgreSQL.

## 10. Synthèse

Le générateur DDL V2 repose sur une chaîne de traitement en plusieurs
étapes : chargement des contrats, normalisation, fusion, validation,
résolution des dépendances et génération SQL.

La politique de sécurité générée est homogène sur les trois schémas
`silver`, `meta` et `gold`. Elle couvre les objets existants avec des
`GRANT` et les futurs objets avec des `ALTER DEFAULT PRIVILEGES` actifs.
Le rôle applicatif `ban_app` reçoit les droits de lecture et d'écriture
retenus, sans droit `TRUNCATE`.

La dernière validation connue des cinq suites DDL est de **37 tests
réussis**.
