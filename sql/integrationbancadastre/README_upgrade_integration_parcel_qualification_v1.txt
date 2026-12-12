EVOLUTION BAN-CADASTRE - QUALIFICATION DES RAPPROCHEMENTS PARCELLAIRES
Version 1.0

OBJECTIF
- Distinguer la couverture cadastrale de la coherence administrative.
- Extraire le code commune (5 premiers caracteres) et le departement de la
  reference cadastrale.
- Comparer ces codes aux communes/departements des adresses BAN associees.
- Ne plus traiter comme AMBIGUOUS_COMMUNE une parcelle multi-commune lorsque
  la commune extraite de sa reference est presente parmi les communes associees.
- Signaler explicitement les conflits de departement ou de commune.

OBJETS RECONSTRUITS
- integration.mv_ban_cadastre_parcelle
- integration.mv_ban_cadastre_adresse_parcelle
- integration.v_ban_cadastre_parcelle_effective

OBJETS NON MODIFIES
- Toutes les tables et vues Gold BAN/Cadastre.
- Les snapshots et pointeurs de publication.
- Les tables de decisions et overrides.
- Les tables/fonctions/vues d'historisation des controles.
- Les vues materialisees de communes et d'adresses spatiales.

PRECAUTIONS
1. La migration est transactionnelle et prend le verrou utilise par le script
   de rafraichissement.
2. Elle n'utilise pas DROP ... CASCADE. Si une dependance non prevue existe,
   PostgreSQL refuse le DROP et la transaction est annulee.
3. L'execution reconstruit deux vues materialisees avec WITH DATA. Elle peut
   donc prendre du temps et consommer des ressources.
4. Ne pas lancer simultanement le script de refresh.
5. En cas d'erreur, ne pas relancer immediatement : transmettre l'erreur exacte.

NOUVELLES COLONNES DANS mv_ban_cadastre_parcelle
- reference_commune_code
- reference_department_code
- expected_commune_code
- ban_department_codes
- ban_department_count
- reference_commune_associated
- reference_department_consistent
- department_resolution_status
- coverage_status

STATUTS METIER AJOUTES
- REFERENCE_DEPARTMENT_CONFLICT
- REFERENCE_COMMUNE_NOT_ASSOCIATED

REGLE
Le departement extrait de la reference reste prioritaire pour selectionner le
snapshot cadastral a consulter. Mais sa coherence avec les communes BAN est
maintenant qualifiee explicitement. Un conflit n'est pas une correction de
source ni un rejet automatique : il signale un cas a examiner.

CAS IDENTIFIES AVANT MIGRATION
- Les quatre parcelles multi-communes du Gard ont une commune extraite de leur
  reference qui est presente dans ban_commune_codes. Elles ne doivent donc plus
  etre classees AMBIGUOUS_COMMUNE uniquement parce que plusieurs communes sont
  associees. Faute de snapshot Cadastre 30, elles resteront hors couverture.
- La reference 0302310000A345 fournit le code commune 03023 (departement 03),
  alors que l'adresse BAN associee est dans la commune 30231 (departement 30).
  Le nouveau resultat doit signaler REFERENCE_DEPARTMENT_CONFLICT, tout en
  conservant coverage_status=CADASTRE_SNAPSHOT_NOT_AVAILABLE pour le 03.

APRES MIGRATION
1. Lire la ligne de synthese produite en fin de script.
2. Executer le script existant verify_integration_ban_cadastre.sql.
3. Verifier le controle 7 (distribution des statuts parcellaires).
4. Examiner reference_department_conflict_count et unresolved_ambiguous_commune_count.
5. Comparer les volumes : 747413 parcelles BAN et 852882 associations explicites
   sont les volumes de reference connus avant cette evolution.

La migration n'a pas ete executee sur la base de l'utilisateur. Validation SQL
finale a realiser sur ban_geolocalisation.
