PACK D'IMPLEMENTATION — INTEGRATION BAN / CADASTRE V2
====================================================

Contenu
-------
integration_ban_cadastre_v2.sql
    Installation initiale de la couche integration. Remplace la V1 non generique.
    Cree la configuration, les fonctions de validation, les vues de resolution
    des snapshots actifs, les quatre vues materialisees, les tables de decision/
    override et les vues de restitution effective.

refresh_integration_ban_cadastre.sql
    Rafraichissement coherent des quatre vues materialisees. La selection des
    snapshots est dynamique a partir des metadonnees Gold.

verify_integration_ban_cadastre.sql
    Controles en lecture seule : perimetres actifs, coherence des snapshots,
    couverture, statuts et historique des decisions/overrides.

regle_implementation_generique.md
    Regle d'architecture transversale pour les prochaines fonctionnalites.

Modele de perimetres V2
-----------------------
BAN :
  - plusieurs snapshots actifs autorises ;
  - scopes acceptes : department et department_set ;
  - les departements couverts par deux snapshots actifs ne doivent pas se
    chevaucher.

Cadastre :
  - plusieurs snapshots actifs autorises ;
  - un snapshot actif par departement, scope_type=department ;
  - un meme snapshot ne peut pas etre reference par plusieurs controles.

Les communes et adresses BAN sont associees au snapshot cadastral du departement
derive de leur code INSEE. Pour une parcelle BAN, le snapshot est d'abord determine
a partir du code INSEE inclus dans les cinq premiers caracteres de la reference
cadastrale ; si cette information n'est pas exploitable, le traitement utilise le
departement des communes associees uniquement lorsqu'il est unique. Les communes
BAN liees a la parcelle servent ensuite au controle de coherence.

Quand aucun snapshot cadastral actif n'est disponible pour le departement vise,
la ligne est conservee avec cadastre_snapshot_id=NULL et le statut
CADASTRE_SNAPSHOT_NOT_AVAILABLE. Un snapshot d'un autre departement n'est jamais
utilise comme substitut. Une reference pouvant pointer vers un autre departement
que la commune de l'adresse est ainsi testee dans le snapshot derive de sa propre
reference, ce qui permet de qualifier une incoherence communale.

Ajout d'un departement
----------------------
Pour ajouter le departement 40 sans modifier les scripts :
  1. publier la couverture BAN du 40 (scope department:40), ou remplacer un
     ancien scope BAN par un nouveau scope non chevauchant ;
  2. publier le Cadastre 40 (scope department:40) ;
  3. executer refresh_integration_ban_cadastre.sql ;
  4. executer verify_integration_ban_cadastre.sql.

Si un snapshot BAN consolide elargi (par exemple departments:13,30,34,40) est
publie alors que l'ancien scope departments:13,30,34 reste actif, le controle
central detecte le chevauchement et arrete le traitement. Il faut d'abord faire
basculer le pointeur actif de sorte que les departements ne soient couverts
qu'une seule fois.

Ordre d'installation
--------------------
1. Ne pas executer l'ancien integration_ban_cadastre_v1.sql.
2. Verifier que la V1 n'a pas deja ete installee. Si des objets integration
   existent, arreter et inspecter leur etat avant toute operation.
3. Executer integration_ban_cadastre_v2.sql une seule fois dans la base
   ban_geolocalisation avec un role proprietaire/administrateur.
4. Executer verify_integration_ban_cadastre.sql.
5. Apres toute nouvelle publication BAN ou Cadastre, executer le script de
   rafraichissement puis le script de verification.

Securite et limites
-------------------
- Le DDL ne modifie pas les schemas Gold ou les metadonnees Gold.
- Aucun DROP/TRUNCATE/UPDATE/DELETE n'est execute sur gold ou meta.
- Le DDL s'arrete si un objet cible existe deja ; il ne constitue pas un script
  de migration ou de mise a niveau.
- Les vues spatiales utilisent ST_Covers uniquement ; pas de rattachement par
  proximite dans cette version.
- Les tables de decisions et overrides conservent les references de snapshots.
- Les roles applicatifs et GRANT ne sont pas inclus ; ils seront configures
  lorsque les roles consommateurs seront identifies. En PostgreSQL 19, le role
  qui execute le rafraichissement concurrent doit notamment disposer du privilege
  MAINTAIN sur les vues materialisees (ou etre leur proprietaire/administrateur).
- La derivation INSEE -> departement est adaptee aux codes francais (metropole,
  Corse, prefixes 97x/98x). Un autre pays devra fournir son adaptateur de
  resolution geographique.

Validation
----------
Les scripts ont fait l'objet de controles statiques (equilibre lexical des
parentheses, verification des objets et absence de perimetres departementaux
codes en dur). Ils n'ont PAS ete executes contre la base PostgreSQL de
l'utilisateur et ne disposent pas d'une validation d'execution reelle a ce stade.
La validation finale doit etre effectuee dans PostgreSQL, et les premiers
messages ou erreurs renvoyes doivent etre conserves pour analyse.
