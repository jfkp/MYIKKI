# Règle d'implémentation — Généricité et réutilisabilité

**Statut : règle d'architecture transversale du projet BAN Géolocalisation**

Toute nouvelle fonctionnalité doit être conçue pour être réutilisable et extensible. Une implémentation ne doit pas nécessiter une modification du code ou du SQL simplement parce qu'un département, un périmètre, une source ou une publication supplémentaire est ajouté.

## Principes obligatoires

1. **Aucun périmètre métier codé en dur** : ne pas inscrire directement dans le code des départements, identifiants de snapshots, listes d'objets, chemins locaux ou valeurs propres à un environnement lorsqu'ils relèvent de la configuration ou des métadonnées.
2. **Résolution par configuration et métadonnées** : sélectionner les sources, publications, périmètres et versions à partir des registres et configurations de référence. Les paramètres propres à l'environnement restent externalisés.
3. **Séparation générique / spécifique** : mutualiser les mécanismes techniques (sélection, validation, traçabilité, reprise, journalisation, publication, contrôle) et isoler les règles propres à un domaine dans une configuration ou un adaptateur clairement identifié.
4. **Pas de dépendance à un seul périmètre** : les traitements doivent accepter plusieurs snapshots actifs, sous réserve de règles explicites d'unicité et de non-chevauchement. Un périmètre ambigu doit provoquer une erreur explicite plutôt qu'un résultat arbitraire.
5. **Traçabilité systématique** : chaque résultat dérivé doit conserver les identifiants des sources et versions réellement utilisés. Une absence de source doit être représentée explicitement, et non masquée par un snapshot sans rapport.
6. **Idempotence et sécurité** : les scripts doivent vérifier leur état initial, détecter les collisions, éviter les suppressions destructrices et distinguer installation, rafraîchissement, publication et vérification.
7. **Historisation des décisions métier** : les décisions, validations, rejets et corrections manuelles doivent être traçables. Les données sources Gold ne sont pas modifiées pour corriger un rapprochement transverse.
8. **Échec contrôlé** : vérifier les préconditions, les scopes, l'unicité des pointeurs, les chevauchements, les dépendances et les droits avant les traitements coûteux. Ne jamais choisir silencieusement entre plusieurs sources incompatibles.
9. **Extension sans réécriture** : ajouter un nouveau département ou un nouveau périmètre doit principalement consister à publier les données et métadonnées correspondantes, puis relancer le processus générique.
10. **Documentation exploitable** : chaque fonctionnalité décrit ses paramètres, ses entrées/sorties, ses dépendances, ses contrôles, ses statuts, ses limites et sa procédure d'exploitation.

## Critères d'acceptation d'une nouvelle fonctionnalité

Une fonctionnalité est considérée comme suffisamment générique lorsque :

- l'ajout d'un périmètre couvert ne nécessite pas de modifier le SQL/Python applicatif ;
- les paramètres métier sont déclarés dans la configuration ou les métadonnées ;
- les périmètres actifs concurrents sont détectés et validés ;
- les résultats conservent leur provenance et leurs versions sources ;
- les cas hors couverture, non résolus et ambigus sont explicitement qualifiés ;
- un contrôle en lecture seule permet de vérifier le résultat ;
- le traitement peut être relancé sans dégrader les données déjà publiées.

## Application immédiate à l'intégration BAN–Cadastre

- BAN : plusieurs snapshots actifs sont autorisés pour des scopes `department` ou `department_set`, à condition que leurs départements ne se chevauchent pas.
- Cadastre : plusieurs snapshots actifs sont autorisés, avec un seul snapshot actif par département (`scope_type = department`).
- Chaque ligne d'intégration est rapprochée du snapshot cadastral correspondant à son code départemental INSEE.
- Si aucun snapshot cadastral actif n'est disponible pour un département, la ligne est conservée avec `cadastre_snapshot_id = NULL` et un statut `CADASTRE_SNAPSHOT_NOT_AVAILABLE`.
- Un chevauchement de scopes BAN, plusieurs snapshots Cadastre actifs pour un même département, ou un même snapshot référencé par plusieurs contrôles provoquent un arrêt explicite.
- L'ajout d'un département doit se faire dans les métadonnées et les publications, sans édition des trois scripts SQL d'intégration.

## Réserve de conception

La fonction actuelle de dérivation du département depuis le code INSEE est adaptée aux codes français (métropole, Corse, codes commençant par 97 ou 98). Pour réutiliser le même moteur avec un autre pays ou un autre référentiel géographique, cette règle devra être remplacée ou configurée par un adaptateur de résolution géographique, sans modifier le mécanisme générique de sélection et de traçabilité des snapshots.
