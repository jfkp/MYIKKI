EVOLUTION DES CONTROLES BAN / CADASTRE - HISTORISATION
======================================================

Fichiers
--------
upgrade_integration_check_history.sql
    Migration idempotente a executer une seule fois apres l'installation V2.
    Cree deux tables generiques d'historique, deux vues de consultation, une
    fonction commune d'enregistrement d'etape et l'orchestrateur de verification
    BAN_CADASTRE.

verify_integration_ban_cadastre.sql
    Nouveau script de verification. Il appelle la fonction historisee et retourne
    les 11 controles de l'execution courante dans un seul resultat.

Ordre d'execution
-----------------
1. Executer upgrade_integration_check_history.sql une seule fois.
2. Executer verify_integration_ban_cadastre.sql a chaque verification.
3. Les resultats sont conserves dans integration.integration_check_run et
   integration.integration_check_step.

Tables creees
-------------
integration.integration_check_run
    Une ligne par execution du dispositif de controle. Conserve le statut global,
    la version de definition, l'utilisateur, le backend, les snapshots sources
    et la synthese.

integration.integration_check_step
    Une ligne par controle. Conserve le statut, la duree, le volume controle, le
    nombre d'anomalies, les metriques JSONB et les erreurs eventuelles.

Consultation de l'historique
----------------------------
Historique des executions :

SELECT *
FROM integration.v_integration_check_run_summary
WHERE integration_code = 'BAN_CADASTRE'
ORDER BY started_at DESC;

Detail d'une execution :

SELECT *
FROM integration.v_integration_check_step_detail
WHERE run_id = '<UUID_DU_RUN>'::UUID
ORDER BY step_order;

Statuts
-------
SUCCESS : controle execute et conforme selon sa regle technique.
WARNING : controle execute avec une anomalie technique a examiner.
ERROR   : controle impossible ou precondition technique non satisfaite.
INFO    : resultat diagnostique/statistique, non bloquant par nature.
SKIPPED : statut reserve aux controles non executes dans une evolution future.

Les controles 6 a 11 sont informatifs : les volumes de non-correspondance et
les decisions manuelles sont mesures, mais ne sont pas automatiquement classes
comme anomalies techniques.

Comportement transactionnel
----------------------------
La fonction de verification et ses insertions sont executees dans la transaction
qui porte l'appel SELECT. En cas d'erreur SQL non geree ou d'annulation de la
requete par le client, toute la transaction peut etre annulee. Les erreurs
fonctionnelles capturees au niveau de chaque etape sont, elles, enregistrees
comme ERROR et les controles suivants continuent lorsque cela est possible.

Le mecanisme de stockage est generique (integration_code, step_code, JSONB).
L'orchestrateur et les 11 requetes restent specifiques a BAN_CADASTRE. Une autre
integration pourra reutiliser les tables, les vues et la fonction log_check_step
avec son propre orchestrateur de controles.

Limites
-------
Les scripts ont ete controles statiquement dans l'environnement de preparation,
mais n'ont pas ete executes contre la base PostgreSQL de l'utilisateur.
La validation d'execution reste a effectuer dans ban_geolocalisation.
