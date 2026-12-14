# Proposition de configuration Cadastre — V1

## Contrats
- `dataset.yaml` : identité du produit et modèle logique source, avec les huit couches.
- `acquisition.yaml` : résolution du millésime, sélection du périmètre et des couches, téléchargement, stockage Bronze et manifeste.
- `ingestion.yaml` : cibles PostgreSQL, mappings Silver, objets Gold, contrôles et publication snapshot.

## Principes
- Les couches logiques ne sont pas confondues avec les artefacts physiques téléchargés.
- Les types et propriétés source sont définis une seule fois dans `dataset.yaml`.
- Les mappings PostgreSQL Silver et Gold restent dans `ingestion.yaml`.
- Les tables de métadonnées et de snapshot sont mutualisées ; le domaine les référence sans redéfinir leur DDL.
- Le cycle de chargement est distinct du cycle de publication.
- Les références entre couches ne deviennent pas des contraintes SQL sans cardinalité et règle métier validées.

## Compatibilité et sécurité
- Les chargeurs actuels consomment encore l'ancien YAML monolithique. Un adaptateur de configuration est requis avant bascule.
- Aucun script de chargement n'est exécuté par cette proposition.
- Aucune donnée PostgreSQL ni aucun snapshot actif n'est modifié.
- Le motif exact de résolution des URL reste délégué à l'adaptateur Cadastre existant ; aucun motif non vérifié n'est figé.
