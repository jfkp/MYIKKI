LOAD SILVER V2 - CHARGEMENT MULTI-SCOPE

Fichier cible : scripts/ingestion/load_silver.py

Prérequis :
- scripts/common/config_bundle.py et contrats V2 présents dans le projet ;
- scripts/common/metadata.py avec get_acquired_dataset(), claim_dataset_execution(),
  complete_execution() et fail_execution() ;
- acquisition_dataset/dataset_version/ingestion_execution portent les dimensions
  génériques resource_name, country_code, scope_type et scope_code ;
- acquisition.yaml décrit le scope réellement acquis ;
- ingestion.yaml déclare loading.strategy: append.

Exemples PowerShell depuis C:\ban-geolocalisation :

1) Un département (le code configuré dans acquisition.yaml) :
   python -m scripts.ingestion.load_silver --acquisition-id <UUID> --domain cadastre --layer parcelles --dry-run

2) Plusieurs départements (ils doivent tous être déclarés dans acquisition.yaml) :
   python -m scripts.ingestion.load_silver --acquisition-id <UUID> --domain cadastre --scope-code 30 --scope-code 34 --layer parcelles --dry-run

3) Toutes les couches configurées, sur tous les scopes configurés :
   python -m scripts.ingestion.load_silver --acquisition-id <UUID> --domain cadastre --all-layers --dry-run

4) Scope national : acquisition.yaml doit déclarer :
   selection:
     scope:
       type: national
       codes: [FR]   # codes peut aussi être omis ; FR est alors utilisé

   Puis :
   python -m scripts.ingestion.load_silver --acquisition-id <UUID> --domain cadastre --all-layers --dry-run

5) Chargement réel : retirer --dry-run.

Règles :
- Le contrat Acquisition reste la source de vérité : --scope-code ne peut que restreindre
  les codes configurés, jamais ajouter un périmètre absent de l'acquisition.
- Chaque couple scope/ressource est traité indépendamment. Une erreur sur un couple
  n'annule pas les couples déjà validés et le traitement continue sur les suivants.
- Chaque unité conserve sa réservation et sa transaction Silver/SUCCESS propres.
- Le chargement reste append-only ; aucune opération TRUNCATE ni publication Gold.
- Le loader accepte actuellement les scopes department et national et le reader GeoJSON
  déclaré dans le contrat. Les formats supplémentaires nécessitent leur reader dédié.
- Convention nationale retenue par ce loader : country_code=FR, scope_type=national,
  scope_code=FR.

Compatibilité CLI : --department reste accepté comme alias de --scope-code pour les
anciens appels mono-département.
