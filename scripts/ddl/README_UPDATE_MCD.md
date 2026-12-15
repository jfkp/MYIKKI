# Évolutions du modèle de données — Ingestion V2

**Statut :** À reporter dans le générateur DDL  
**Périmètre :** PostgreSQL — schéma `meta`  
**Objet :** Gestion des exécutions Silver, reprise après incident et politique de nouvelle tentative.

## 1. État constaté de `meta.ingestion_execution`

La structure actuellement présente en base est la suivante :

| Colonne | Type | Null | Défaut |
|---|---|---|---|
| execution_id | uuid | NO | — |
| acquisition_dataset_id | bigint | YES | — |
| source_url | text | NO | — |
| source_filename | varchar | NO | — |
| source_sha256 | character | NO | — |
| file_size_bytes | bigint | NO | — |
| started_at | timestamptz | NO | — |
| completed_at | timestamptz | YES | — |
| records_read | bigint | NO | 0 |
| records_loaded | bigint | NO | 0 |
| status | varchar | NO | RUNNING |
| error_message | text | YES | — |
| heartbeat_at | timestamptz | NO | CURRENT_TIMESTAMP |

**Constat :** `heartbeat_at` est déjà présent. Aucune migration d'ajout de colonne n'est nécessaire sur la base actuelle.

## 2. Évolution à intégrer dans le générateur DDL

Le générateur devra obligatoirement intégrer la colonne :

```sql
heartbeat_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
```

Cette colonne permet de connaître la dernière activité déclarée par un processus d'ingestion.

Prévoir également un index partiel :

```sql
CREATE INDEX IF NOT EXISTS idx_ingestion_execution_running_heartbeat
ON meta.ingestion_execution (heartbeat_at)
WHERE status = 'RUNNING';
```

Cet index facilite l'identification des exécutions encore actives et potentiellement abandonnées.

## 3. Gestion des exécutions abandonnées

Le mécanisme de réservation d'un dataset doit distinguer trois situations :

- `SUCCESS` : le dataset a déjà été chargé, aucune nouvelle réservation.
- `RUNNING` avec heartbeat récent : une exécution est toujours active, aucune nouvelle réservation.
- `RUNNING` avec heartbeat expiré : l'exécution est considérée comme abandonnée et doit être clôturée en `FAILED` avant une nouvelle réservation.

La réservation reste protégée par le verrouillage de `meta.dataset_version` avec `SELECT ... FOR UPDATE`.

Une exécution abandonnée doit conserver son historique :
- statut `FAILED` ;
- date de fin renseignée ;
- compteur de lignes chargées cohérent avec le rollback ;
- message d'erreur explicite, par exemple `Execution abandoned: heartbeat timeout`.

Le délai d'expiration doit être configurable et ne doit pas être codé en dur dans le SQL.

## 4. Heartbeat

Le mécanisme applicatif doit actualiser `heartbeat_at` pendant le chargement.

Règle proposée :
- actualisation après chaque lot écrit en Silver ;
- actualisation par une transaction indépendante de la transaction d'écriture Silver ;
- aucune modification du heartbeat ne doit être annulée par le rollback d'un lot ou du chargement.

La fonction technique à prévoir dans `metadata.py` est :

```python
heartbeat_execution(execution_id)
```

Elle doit mettre à jour `heartbeat_at` uniquement pour une exécution encore au statut `RUNNING`.

## 5. Politique de retry — Exponential Backoff

Prévoir une politique de nouvelle tentative après échec.

Le délai avant une nouvelle tentative augmente progressivement :

\[
delay(n) = \min(delay_{initial} \times 2^{n-1}, delay_{max})
\]

Exemple de configuration indicative :

| Tentative | Délai |
|---|---:|
| 1 | 1 minute |
| 2 | 2 minutes |
| 3 | 4 minutes |
| 4 | 8 minutes |
| 5 | 16 minutes |
| 6 et suivantes | 30 minutes maximum |

Ajouter une composante de jitter (variation aléatoire du délai) pour éviter que plusieurs traitements repartent simultanément.

**Important :** le retry ne doit pas être déclenché automatiquement pour toutes les erreurs. Les erreurs de configuration, de validation ou d'intégrité Bronze doivent être distinguées des erreurs techniques temporaires.

## 6. Évolutions de structure à arbitrer pour le générateur

Les éléments suivants sont des évolutions potentielles, non encore présentes dans la structure constatée :

| Élément | Proposition | Statut |
|---|---|---|
| heartbeat_at | Colonne existante à intégrer au DDL | Confirmé |
| Index heartbeat | Index partiel sur les exécutions RUNNING | À intégrer |
| retry_count | Compteur de tentatives | À arbitrer |
| next_retry_at | Date de prochaine tentative autorisée | À arbitrer |
| retry_policy | Paramétrage des délais et du nombre maximal de tentatives | À définir |
| stale_execution_timeout | Délai d'expiration du heartbeat | À définir |

Ne pas ajouter ces colonnes sans décision sur la responsabilité du mécanisme de retry : base de données, Engine ou orchestrateur.

## 7. Contraintes de conception à préserver

- Conserver le verrouillage de `dataset_version` pour garantir l'unicité de réservation.
- Conserver l'historique des exécutions.
- Ne jamais supprimer une exécution `FAILED`.
- Maintenir l'atomicité entre les insertions Silver et le statut `SUCCESS`.
- En cas d'échec, effectuer le rollback avant de déclarer l'exécution `FAILED`.
- Ne pas modifier le modèle Gold ni les snapshots actifs dans le cadre de cette évolution.
- Conserver la séparation entre acquisition Bronze et chargement Silver.

## 8. Travaux à reporter dans le générateur

1. Vérifier que le DDL de `meta.ingestion_execution` inclut `heartbeat_at`.
2. Ajouter l'index partiel sur les exécutions `RUNNING`.
3. Définir les paramètres de heartbeat et d'expiration.
4. Arbitrer le stockage du compteur de tentatives et de la prochaine date de reprise.
5. Intégrer la politique exponential backoff dans l'Engine ou l'orchestrateur.
6. Ajouter les tests de génération DDL et de reprise après incident.

**Principe :** le générateur DDL doit rester la source de vérité de la structure physique. Les paramètres opérationnels de retry et de heartbeat doivent être configurables et documentés, sans multiplier inutilement les colonnes techniques.