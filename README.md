# Patch — Reprise des exécutions Silver abandonnées

## Fichiers
- `scripts/common/metadata.py` : expiration des exécutions RUNNING sans heartbeat et fonction `heartbeat_execution`.
- `scripts/ingestion/load_silver.py` : heartbeat initial puis après chaque lot écrit.
- `tests/test_ingestion_heartbeat.py` : tests unitaires du mécanisme de réservation et du heartbeat.
- `sql/001_ingestion_execution_heartbeat_index.sql` : index partiel à appliquer ; la colonne heartbeat_at existe déjà.

## Paramètre
Ajouter dans `.env` :

```dotenv
SILVER_STALE_EXECUTION_TIMEOUT_SECONDS=900
```

Valeur par défaut : 900 secondes (15 minutes). La valeur doit être un entier strictement positif.

## Fonctionnement
1. Le claim verrouille `meta.dataset_version` avec `FOR UPDATE`.
2. Dans cette section protégée, les exécutions RUNNING dont `heartbeat_at` dépasse le délai sont clôturées en FAILED.
3. Une exécution RUNNING encore récente bloque une nouvelle réservation.
4. Le chargement actualise le heartbeat dans une transaction autonome après chaque lot écrit.
5. Les INSERT Silver et le statut SUCCESS restent dans la même transaction, comme avant.

## Limites / précautions
- Le délai doit rester supérieur à la durée maximale habituelle d'un lot d'écriture.
- Une exécution abandonnée est conservée en historique, avec `records_loaded = 0`.
- La politique exponential backoff n'est pas incluse dans ce patch : elle sera définie séparément, notamment pour distinguer les erreurs techniques temporaires des erreurs fonctionnelles.
- Le générateur DDL devra intégrer `heartbeat_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP` ainsi que l'index partiel ci-dessus.
