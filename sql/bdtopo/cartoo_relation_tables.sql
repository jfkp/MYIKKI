/* ============================================================
   PROJET     : BAN - GÉOLOCALISATION
   DOMAINE    : BD TOPO 3.5
   ÉTAPE      : AUDIT INTER-COUCHES
   CONTRÔLE   : RÉFÉRENCES BÂTIMENTS / RNB

   OBJECTIF :
     Identifier les références de bâtiments non résolues.

   PÉRIMÈTRE :
     bdt_batiment_rnb_lien_bdtopo vers bdt_batiment.

   MÉTHODE :
     Éclatement de liens_vers_batiment sur '/' puis
     rapprochement avec bdt_batiment.cleabs.

   IMPACT :
     Lecture seule. Aucune modification des données Silver.

   RÉSULTAT ATTENDU :
     Au maximum 100 références sans correspondance.
   ============================================================ */

WITH references_batiments AS (
    SELECT
        b.cleabs AS cleabs_lien,
        b.identifiant_rnb,
        trim(ref.cleabs_ref) AS cleabs_ref
    FROM silver.bdt_batiment_rnb_lien_bdtopo b
    CROSS JOIN LATERAL regexp_split_to_table(
        NULLIF(b.liens_vers_batiment, ''),
        '/'
    ) AS ref(cleabs_ref)
    WHERE b.liens_vers_batiment IS NOT NULL
      AND trim(ref.cleabs_ref) <> ''
)
SELECT
    r.cleabs_lien,
    r.identifiant_rnb,
    r.cleabs_ref
FROM references_batiments r
LEFT JOIN silver.bdt_batiment b
    ON b.cleabs = r.cleabs_ref
WHERE b.cleabs IS NULL
ORDER BY
    r.identifiant_rnb,
    r.cleabs_ref
LIMIT 100;

/* ============================================================
   PROJET     : BAN - GÉOLOCALISATION
   DOMAINE    : BD TOPO 3.5
   ÉTAPE      : AUDIT INTER-COUCHES
   CONTRÔLE   : ANALYSE DES RÉFÉRENCES RNB NON RÉSOLUES

   OBJECTIF :
     Examiner les enregistrements RNB contenant les références
     de bâtiments absentes de bdt_batiment.

   PÉRIMÈTRE :
     - silver.bdt_batiment_rnb_lien_bdtopo
     - silver.bdt_batiment

   MÉTHODE :
     1. Éclater les références de bâtiments.
     2. Identifier celles sans correspondance.
     3. Reconstituer la valeur complète de la relation source.

   RÉSULTAT ATTENDU :
     Une ligne par référence non résolue, avec le contenu
     intégral de l'enregistrement source.

   IMPACT :
     Lecture seule. Aucune modification des données Silver.
   ============================================================ */

WITH references_batiments AS (
    SELECT
        b.cleabs AS cleabs_lien,
        b.identifiant_rnb,
        b.liens_vers_batiment AS liens_vers_batiment_source,
        trim(ref.cleabs_ref) AS cleabs_ref
    FROM silver.bdt_batiment_rnb_lien_bdtopo b
    CROSS JOIN LATERAL regexp_split_to_table(
        NULLIF(b.liens_vers_batiment, ''),
        '/'
    ) AS ref(cleabs_ref)
    WHERE b.liens_vers_batiment IS NOT NULL
),
references_non_resolues AS (
    SELECT r.*
    FROM references_batiments r
    WHERE r.cleabs_ref <> ''
      AND NOT EXISTS (
          SELECT 1
          FROM silver.bdt_batiment b
          WHERE b.cleabs = r.cleabs_ref
      )
)
SELECT
    cleabs_lien,
    identifiant_rnb,
    cleabs_ref,
    liens_vers_batiment_source,
    length(cleabs_ref) AS longueur_reference
FROM references_non_resolues
ORDER BY identifiant_rnb, cleabs_ref;

/* ============================================================
   PROJET     : BAN - GÉOLOCALISATION
   DOMAINE    : BD TOPO 3.5
   ÉTAPE      : AUDIT INTER-COUCHES
   CONTRÔLE   : RECHERCHE DES RÉFÉRENCES RNB DANS LES COUCHES

   OBJECTIF :
     Vérifier si les six références non résolues dans
     bdt_batiment existent dans une autre couche BD TOPO.

   PÉRIMÈTRE :
     Toutes les tables silver.bdt_* disposant d'une colonne cleabs.

   MÉTHODE :
     Recherche des identifiants dans les colonnes cleabs
     des couches Silver.

   RÉSULTAT ATTENDU :
     Couche(s) contenant éventuellement les références.

   IMPACT :
     Lecture seule. Aucune modification des données Silver.
   ============================================================ */

WITH references_recherchees AS (
    SELECT unnest(ARRAY[
        'BATIMENT0000000351038596',
        'BATIMENT0000000351038260',
        'BATIMENT0000000207624519',
        'BATIMENT0000000351192971',
        'BATIMENT0000000225338192',
        'BATIMENT0000000351192974'
    ]) AS cleabs
)
SELECT
    r.cleabs,
    'bdt_batiment' AS couche,
    COUNT(b.cleabs) AS occurrences
FROM references_recherchees r
LEFT JOIN silver.bdt_batiment b
    ON b.cleabs = r.cleabs
GROUP BY r.cleabs

UNION ALL

SELECT
    r.cleabs,
    'bdt_batiment_rnb_lien_bdtopo' AS couche,
    COUNT(l.cleabs) AS occurrences
FROM references_recherchees r
LEFT JOIN silver.bdt_batiment_rnb_lien_bdtopo l
    ON l.cleabs = r.cleabs
GROUP BY r.cleabs

ORDER BY cleabs, couche;

/* ============================================================
   PROJET     : BAN - GÉOLOCALISATION
   DOMAINE    : BD TOPO 3.5
   ÉTAPE      : AUDIT INTER-COUCHES
   CONTRÔLE   : COHÉRENCE DES CORRESPONDANCES RNB

   OBJECTIF :
     Vérifier si les identifiants RNB concernés possèdent
     d'autres correspondances vers des bâtiments chargés.

   PÉRIMÈTRE :
     - silver.bdt_batiment_rnb_lien_bdtopo
     - silver.bdt_batiment

   MÉTHODE :
     Éclater les références de chaque relation RNB et
     distinguer les références retrouvées des références absentes.

   RÉSULTAT ATTENDU :
     Une ligne par référence, avec son statut de résolution.

   IMPACT :
     Lecture seule. Aucune modification des données Silver.
   ============================================================ */

WITH references_batiments AS (
    SELECT
        l.identifiant_rnb,
        l.cleabs AS cleabs_lien,
        trim(ref.cleabs_ref) AS cleabs_batiment
    FROM silver.bdt_batiment_rnb_lien_bdtopo l
    CROSS JOIN LATERAL regexp_split_to_table(
        NULLIF(l.liens_vers_batiment, ''),
        '/'
    ) AS ref(cleabs_ref)
    WHERE l.identifiant_rnb IN (
        '244Q57Q516TP',
        '7FCWAS76EVHD',
        'DPZY571EWNCW',
        'J59BJZAE93SQ',
        'RWNV2P1SCEF7',
        'S53VWQXA9T8P'
    )
)
SELECT
    r.identifiant_rnb,
    r.cleabs_lien,
    r.cleabs_batiment,
    CASE
        WHEN b.cleabs IS NOT NULL THEN 'PRESENT'
        ELSE 'ABSENT'
    END AS statut_reference
FROM references_batiments r
LEFT JOIN silver.bdt_batiment b
    ON b.cleabs = r.cleabs_batiment
ORDER BY
    r.identifiant_rnb,
    r.cleabs_batiment;

/* ============================================================
   PROJET     : BAN - GÉOLOCALISATION
   DOMAINE    : BD TOPO 3.5
   ÉTAPE      : AUDIT INTER-COUCHES
   CONTRÔLE   : LOCALISATION DES BÂTIMENTS RNB RETROUVÉS

   OBJECTIF :
     Localiser les bâtiments BD TOPO associés aux six
     identifiants RNB examinés.

   PÉRIMÈTRE :
     - silver.bdt_batiment_rnb_lien_bdtopo
     - silver.bdt_batiment

   MÉTHODE :
     1. Éclater les références de bâtiments.
     2. Conserver les références présentes dans Silver.
     3. Extraire leur centroïde et leurs coordonnées en EPSG:4326.

   RÉSULTAT ATTENDU :
     Une ligne par bâtiment retrouvé, avec ses coordonnées.

   IMPACT :
     Lecture seule. Aucune modification des données Silver.
   ============================================================ */

WITH references_batiments AS (
    SELECT
        l.identifiant_rnb,
        l.cleabs AS cleabs_lien,
        trim(ref.cleabs_ref) AS cleabs_batiment
    FROM silver.bdt_batiment_rnb_lien_bdtopo l
    CROSS JOIN LATERAL regexp_split_to_table(
        NULLIF(l.liens_vers_batiment, ''),
        '/'
    ) AS ref(cleabs_ref)
    WHERE l.identifiant_rnb IN (
        '244Q57Q516TP',
        '7FCWAS76EVHD',
        'DPZY571EWNCW',
        'J59BJZAE93SQ',
        'RWNV2P1SCEF7',
        'S53VWQXA9T8P'
    )
)
SELECT
    r.identifiant_rnb,
    r.cleabs_batiment,
    ST_X(
        ST_Transform(ST_Centroid(b.geom), 4326)
    ) AS longitude,
    ST_Y(
        ST_Transform(ST_Centroid(b.geom), 4326)
    ) AS latitude
FROM references_batiments r
JOIN silver.bdt_batiment b
    ON b.cleabs = r.cleabs_batiment
ORDER BY
    r.identifiant_rnb,
    r.cleabs_batiment;

/* ============================================================
   PROJET     : BAN - GÉOLOCALISATION
   DOMAINE    : BD TOPO 3.5
   ÉTAPE      : AUDIT INTER-COUCHES
   CONTRÔLE   : VOIES NOMMÉES -> TRONÇONS DE ROUTE

   OBJECTIF :
     Mesurer le taux de résolution des références de tronçons
     déclarées par les voies nommées.

   PÉRIMÈTRE :
     - silver.bdt_voie_nommee
     - silver.bdt_troncon_de_route

   MÉTHODE :
     1. Éclater les valeurs de liens_vers_supports sur '/'.
     2. Isoler les références de type TRONROUT.
     3. Rapprocher les références avec troncon_de_route.cleabs.
     4. Calculer les références présentes et absentes.

   RÉSULTAT ATTENDU :
     Nombre de références, références distinctes, références
     résolues, références non résolues et taux de résolution.

   IMPACT :
     Lecture seule. Aucune modification des données Silver.

   PRÉCAUTION :
     Les références non résolues ne sont pas automatiquement
     considérées comme des erreurs de données.
   ============================================================ */

WITH references_supports AS (
    SELECT
        v.cleabs AS cleabs_voie,
        trim(ref.reference) AS cleabs_support
    FROM silver.bdt_voie_nommee v
    CROSS JOIN LATERAL regexp_split_to_table(
        NULLIF(v.liens_vers_supports, ''),
        '/'
    ) AS ref(reference)
    WHERE v.liens_vers_supports IS NOT NULL
),
references_troncons AS (
    SELECT *
    FROM references_supports
    WHERE cleabs_support LIKE 'TRONROUT%'
),
resolution AS (
    SELECT
        r.cleabs_voie,
        r.cleabs_support,
        CASE
            WHEN t.cleabs IS NOT NULL THEN 'PRESENT'
            ELSE 'ABSENT'
        END AS statut
    FROM references_troncons r
    LEFT JOIN silver.bdt_troncon_de_route t
        ON t.cleabs = r.cleabs_support
)
SELECT
    COUNT(*) AS nb_references,
    COUNT(DISTINCT cleabs_support) AS nb_references_distinctes,
    COUNT(DISTINCT cleabs_voie) AS nb_voies_concernees,
    COUNT(*) FILTER (WHERE statut = 'PRESENT') AS nb_references_resolues,
    COUNT(*) FILTER (WHERE statut = 'ABSENT') AS nb_references_non_resolues,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE statut = 'PRESENT')
        / NULLIF(COUNT(*), 0),
        2
    ) AS taux_resolution_pct
FROM resolution;

/* ============================================================
   PROJET     : BAN - GÉOLOCALISATION
   DOMAINE    : BD TOPO 3.5
   ÉTAPE      : AUDIT INTER-COUCHES
   CONTRÔLE   : DÉTAIL DES RÉFÉRENCES ROUTIÈRES NON RÉSOLUES

   OBJECTIF :
     Identifier et caractériser les références de tronçons
     absentes de bdt_troncon_de_route.

   PÉRIMÈTRE :
     - silver.bdt_voie_nommee
     - silver.bdt_troncon_de_route

   MÉTHODE :
     1. Éclater liens_vers_supports.
     2. Filtrer les références TRONROUT.
     3. Identifier les références absentes.
     4. Regrouper les occurrences par identifiant de tronçon.

   RÉSULTAT ATTENDU :
     Une ligne par référence absente, avec le nombre
     d'occurrences et le nombre de voies concernées.

   IMPACT :
     Lecture seule. Aucune modification des données Silver.
   ============================================================ */

WITH references_troncons AS (
    SELECT
        v.cleabs AS cleabs_voie,
        trim(ref.reference) AS cleabs_troncon
    FROM silver.bdt_voie_nommee v
    CROSS JOIN LATERAL regexp_split_to_table(
        NULLIF(v.liens_vers_supports, ''),
        '/'
    ) AS ref(reference)
    WHERE v.liens_vers_supports IS NOT NULL
      AND trim(ref.reference) LIKE 'TRONROUT%'
),
references_absentes AS (
    SELECT
        r.cleabs_troncon,
        r.cleabs_voie
    FROM references_troncons r
    WHERE NOT EXISTS (
        SELECT 1
        FROM silver.bdt_troncon_de_route t
        WHERE t.cleabs = r.cleabs_troncon
    )
)
SELECT
    cleabs_troncon,
    COUNT(*) AS nb_occurrences,
    COUNT(DISTINCT cleabs_voie) AS nb_voies_concernees
FROM references_absentes
GROUP BY cleabs_troncon
ORDER BY nb_occurrences DESC, cleabs_troncon
LIMIT 100;

/* ============================================================================
   AUDIT BD TOPO 3.5 — HYDROGRAPHIE
   ETAPE 1 : INVENTAIRE DES COLONNES DES TABLES
             troncon_hydrographique et noeud_hydrographique

   OBJECTIF :
       Identifier précisément les colonnes, types, nullabilité et dimensions
       géométriques des deux tables.

   PERIMETRE :
       silver.bdt_troncon_hydrographique
       silver.bdt_noeud_hydrographique

   METHODE :
       Interrogation du catalogue PostgreSQL (information_schema).

   RESULTAT ATTENDU :
       Structure complète des deux tables, avec identification des colonnes
       de références et des clés techniques.

   IMPACT / PRECAUTIONS :
       Lecture seule. Aucune modification des données ou du schéma.
   ============================================================================ */

SELECT
    c.table_name,
    c.ordinal_position,
    c.column_name,
    c.data_type,
    c.udt_name,
    c.is_nullable,
    c.character_maximum_length,
    c.numeric_precision,
    c.numeric_scale
FROM information_schema.columns c
WHERE c.table_schema = 'silver'
  AND c.table_name IN (
      'bdt_troncon_hydrographique',
      'bdt_noeud_hydrographique'
  )
ORDER BY
    c.table_name,
    c.ordinal_position;

/* ============================================================================
   AUDIT BD TOPO 3.5 — HYDROGRAPHIE
   ETAPE 3 : RESOLUTION DES REFERENCES AUX NOEUDS HYDROGRAPHIQUES

   OBJECTIF :
       Mesurer la complétude et la résolution des références initiales et
       finales des tronçons hydrographiques vers les nœuds.

   PERIMETRE :
       silver.bdt_troncon_hydrographique
       silver.bdt_noeud_hydrographique

   METHODE :
       - Séparation logique des références initiales et finales.
       - Jointure sur cleabs.
       - Détection des cleabs dupliquées.
       - Comptage des références nulles, résolues et non résolues.

   RESULTAT ATTENDU :
       Une ligne par type d'extrémité avec les taux de résolution.

   IMPACT / PRECAUTIONS :
       Lecture seule. Aucune modification des données Silver.
   ============================================================================ */

WITH noeud_cleabs AS (
    SELECT
        cleabs,
        COUNT(*) AS nb_noeuds
    FROM silver.bdt_noeud_hydrographique
    WHERE cleabs IS NOT NULL
    GROUP BY cleabs
),
refs_hydro AS (
    SELECT
        'INITIAL' AS extremite,
        lien_vers_noeud_hydrographique_ini AS ref_noeud
    FROM silver.bdt_troncon_hydrographique

    UNION ALL

    SELECT
        'FINALE' AS extremite,
        lien_vers_noeud_hydrographique_fin AS ref_noeud
    FROM silver.bdt_troncon_hydrographique
),
controle AS (
    SELECT
        r.extremite,
        r.ref_noeud,
        n.nb_noeuds
    FROM refs_hydro r
    LEFT JOIN noeud_cleabs n
        ON n.cleabs = NULLIF(BTRIM(r.ref_noeud), '')
)
SELECT
    extremite,
    COUNT(*) AS nb_troncons,

    COUNT(*) FILTER (
        WHERE ref_noeud IS NULL OR BTRIM(ref_noeud) = ''
    ) AS nb_references_nulles,

    COUNT(*) FILTER (
        WHERE ref_noeud IS NOT NULL
          AND BTRIM(ref_noeud) <> ''
    ) AS nb_references_renseignees,

    COUNT(*) FILTER (
        WHERE nb_noeuds = 1
    ) AS nb_references_resolues,

    COUNT(*) FILTER (
        WHERE ref_noeud IS NOT NULL
          AND BTRIM(ref_noeud) <> ''
          AND nb_noeuds IS NULL
    ) AS nb_references_non_resolues,

    COUNT(*) FILTER (
        WHERE nb_noeuds > 1
    ) AS nb_references_vers_cleabs_dupliquee,

    COUNT(DISTINCT NULLIF(BTRIM(ref_noeud), '')) AS nb_identifiants_distincts,

    ROUND(
        100.0 * COUNT(*) FILTER (WHERE nb_noeuds = 1)
        / NULLIF(
            COUNT(*) FILTER (
                WHERE ref_noeud IS NOT NULL
                  AND BTRIM(ref_noeud) <> ''
            ),
            0
        ),
        2
    ) AS taux_resolution_pct

FROM controle
GROUP BY extremite
ORDER BY extremite;



/* ============================================================================
   AUDIT BD TOPO 3.5 — HYDROGRAPHIE
   ETAPE 5 : INVENTAIRE DES REFERENCES AUX NOEUDS NON RESOLUES

   OBJECTIF :
       Identifier les références initiales et finales qui ne trouvent
       aucune correspondance dans bdt_noeud_hydrographique.

   PERIMETRE :
       silver.bdt_troncon_hydrographique
       silver.bdt_noeud_hydrographique

   METHODE :
       Extraction des références initiales et finales, puis anti-jointure
       sur cleabs.

   RESULTAT ATTENDU :
       Liste des références absentes, leur fréquence et les tronçons concernés.

   IMPACT / PRECAUTIONS :
       Lecture seule. Aucune modification des données Silver.
   ============================================================================ */

WITH refs_hydro AS (
    SELECT
        cleabs AS cleabs_troncon,
        'INITIAL' AS extremite,
        NULLIF(BTRIM(lien_vers_noeud_hydrographique_ini), '') AS ref_noeud
    FROM silver.bdt_troncon_hydrographique

    UNION ALL

    SELECT
        cleabs AS cleabs_troncon,
        'FINALE' AS extremite,
        NULLIF(BTRIM(lien_vers_noeud_hydrographique_fin), '') AS ref_noeud
    FROM silver.bdt_troncon_hydrographique
)
SELECT
    r.extremite,
    r.ref_noeud,
    COUNT(*) AS nb_occurrences,
    ARRAY_AGG(r.cleabs_troncon ORDER BY r.cleabs_troncon)
        AS troncons_concernes
FROM refs_hydro r
WHERE r.ref_noeud IS NOT NULL
  AND NOT EXISTS (
      SELECT 1
      FROM silver.bdt_noeud_hydrographique n
      WHERE n.cleabs = r.ref_noeud
  )
GROUP BY
    r.extremite,
    r.ref_noeud
ORDER BY
    r.extremite,
    nb_occurrences DESC,
    r.ref_noeud;

/* ============================================================================
   AUDIT BD TOPO 3.5 — HYDROGRAPHIE
   ETAPE 7 : EXPORT DES IDENTIFIANTS DE NOEUDS NON RESOLUS

   OBJECTIF :
       Produire la liste distincte des 427 identifiants de nœuds absents
       de Silver pour contrôle dans le GeoPackage source.

   PERIMETRE :
       silver.bdt_troncon_hydrographique
       silver.bdt_noeud_hydrographique

   METHODE :
       Extraction des références initiales et finales, anti-jointure
       sur les noeuds Silver, dédoublonnage des identifiants.

   RESULTAT ATTENDU :
       427 identifiants distincts avec leur type d'extrémité.

   IMPACT / PRECAUTIONS :
       Lecture seule. Aucun changement dans Silver.
   ============================================================================ */

WITH refs_hydro AS (
    SELECT
        'INITIAL' AS extremite,
        NULLIF(BTRIM(lien_vers_noeud_hydrographique_ini), '') AS ref_noeud
    FROM silver.bdt_troncon_hydrographique

    UNION ALL

    SELECT
        'FINALE' AS extremite,
        NULLIF(BTRIM(lien_vers_noeud_hydrographique_fin), '') AS ref_noeud
    FROM silver.bdt_troncon_hydrographique
)
SELECT
    ref_noeud,
    STRING_AGG(DISTINCT extremite, ', ' ORDER BY extremite) AS extremites
FROM refs_hydro r
WHERE ref_noeud IS NOT NULL
  AND NOT EXISTS (
      SELECT 1
      FROM silver.bdt_noeud_hydrographique n
      WHERE n.cleabs = r.ref_noeud
  )
GROUP BY ref_noeud
ORDER BY ref_noeud;


/*
===============================================================================
AUDIT BD TOPO 3.5
RELATION : troncon_hydrographique -> cours_d_eau

OBJECTIF
    Mesurer la résolution des références portées par
    troncon_hydrographique.liens_vers_cours_d_eau.

PERIMETRE
    Département 34 : données actuellement chargées dans Silver.

METHODE
    - Décomposer les références multiples séparées par "/".
    - Nettoyer les espaces.
    - Comparer les références avec cours_d_eau.cleabs.
    - Détecter les références absentes et les cleabs dupliquées.

RESULTAT ATTENDU
    Nombre de références, taux de résolution, références absentes
    et éventuelles ambiguïtés.

IMPACT / PRECAUTIONS
    SELECT uniquement.
    Aucune modification des données Silver.
===============================================================================
*/

WITH references_extraites AS (
    SELECT
        th.silver_id AS troncon_silver_id,
        th.cleabs AS cleabs_troncon,
        NULLIF(BTRIM(ref.reference), '') AS cleabs_cours_eau
    FROM silver.bdt_troncon_hydrographique th
    CROSS JOIN LATERAL REGEXP_SPLIT_TO_TABLE(
        COALESCE(th.liens_vers_cours_d_eau, ''),
        '/'
    ) AS ref(reference)
    WHERE NULLIF(BTRIM(ref.reference), '') IS NOT NULL
),
cours_eau_comptes AS (
    SELECT
        cleabs,
        COUNT(*) AS nb_cours_eau
    FROM silver.bdt_cours_d_eau
    WHERE cleabs IS NOT NULL
    GROUP BY cleabs
),
references_qualifiees AS (
    SELECT
        r.troncon_silver_id,
        r.cleabs_troncon,
        r.cleabs_cours_eau,
        COALESCE(c.nb_cours_eau, 0) AS nb_cours_eau
    FROM references_extraites r
    LEFT JOIN cours_eau_comptes c
        ON c.cleabs = r.cleabs_cours_eau
)
SELECT
    COUNT(*) AS nb_references,
    COUNT(DISTINCT cleabs_cours_eau) AS nb_references_distinctes,
    COUNT(DISTINCT cleabs_troncon) AS nb_troncons_concernes,

    COUNT(*) FILTER (
        WHERE nb_cours_eau = 0
    ) AS nb_references_non_resolues,

    COUNT(*) FILTER (
        WHERE nb_cours_eau = 1
    ) AS nb_references_resolues,

    COUNT(*) FILTER (
        WHERE nb_cours_eau > 1
    ) AS nb_references_ambigues,

    ROUND(
        100.0 * COUNT(*) FILTER (WHERE nb_cours_eau = 1)
        / NULLIF(COUNT(*), 0),
        2
    ) AS taux_resolution_pct,

    COUNT(DISTINCT cleabs_cours_eau) FILTER (
        WHERE nb_cours_eau = 0
    ) AS nb_identifiants_absents_distincts,

    COUNT(DISTINCT cleabs_cours_eau) FILTER (
        WHERE nb_cours_eau > 1
    ) AS nb_identifiants_ambigus_distincts

FROM references_qualifiees;

/*
===============================================================================
AUDIT BD TOPO 3.5
CARDINALITE troncon_hydrographique -> cours_d_eau

OBJECTIF
    Mesurer le nombre de cours d'eau référencés par tronçon.

PERIMETRE
    Ensemble des tronçons hydrographiques chargés dans Silver.

METHODE
    Décomposer les références multiples séparées par "/",
    puis compter les références distinctes par tronçon.

RESULTAT ATTENDU
    Distribution des tronçons selon leur nombre de cours d'eau associés.

IMPACT / PRECAUTIONS
    SELECT uniquement. Aucune modification des données Silver.
===============================================================================
*/

WITH references_extraites AS (
    SELECT
        th.silver_id,
        th.cleabs AS cleabs_troncon,
        NULLIF(BTRIM(ref.reference), '') AS cleabs_cours_eau
    FROM silver.bdt_troncon_hydrographique th
    CROSS JOIN LATERAL REGEXP_SPLIT_TO_TABLE(
        COALESCE(th.liens_vers_cours_d_eau, ''),
        '/'
    ) AS ref(reference)
    WHERE NULLIF(BTRIM(ref.reference), '') IS NOT NULL
),
cardinalite AS (
    SELECT
        silver_id,
        cleabs_troncon,
        COUNT(DISTINCT cleabs_cours_eau) AS nb_cours_eau
    FROM references_extraites
    GROUP BY silver_id, cleabs_troncon
)
SELECT
    nb_cours_eau,
    COUNT(*) AS nb_troncons,
    ROUND(
        100.0 * COUNT(*) / SUM(COUNT(*)) OVER (),
        2
    ) AS pourcentage_troncons
FROM cardinalite
GROUP BY nb_cours_eau
ORDER BY nb_cours_eau;


/*
===============================================================================
AUDIT BD TOPO 3.5
RELATION : troncon_hydrographique -> surface_hydrographique

OBJECTIF
    Mesurer la résolution des références vers les surfaces hydrographiques.

PERIMETRE
    Ensemble des tronçons hydrographiques et surfaces hydrographiques
    chargés dans Silver.

METHODE
    - Décomposer les références multiples séparées par "/".
    - Nettoyer les espaces.
    - Comparer avec silver.bdt_surface_hydrographique.cleabs.
    - Détecter les références absentes et ambiguës.

RESULTAT ATTENDU
    Nombre de références, taux de résolution, références absentes
    et éventuelles ambiguïtés.

IMPACT / PRECAUTIONS
    SELECT uniquement.
    Aucune modification des données Silver.
===============================================================================
*/

WITH references_extraites AS (
    SELECT
        th.silver_id AS troncon_silver_id,
        th.cleabs AS cleabs_troncon,
        NULLIF(BTRIM(ref.reference), '') AS cleabs_surface
    FROM silver.bdt_troncon_hydrographique th
    CROSS JOIN LATERAL REGEXP_SPLIT_TO_TABLE(
        COALESCE(th.liens_vers_surface_hydrographique, ''),
        '/'
    ) AS ref(reference)
    WHERE NULLIF(BTRIM(ref.reference), '') IS NOT NULL
),
surfaces_comptes AS (
    SELECT
        cleabs,
        COUNT(*) AS nb_surfaces
    FROM silver.bdt_surface_hydrographique
    WHERE cleabs IS NOT NULL
    GROUP BY cleabs
),
references_qualifiees AS (
    SELECT
        r.troncon_silver_id,
        r.cleabs_troncon,
        r.cleabs_surface,
        COALESCE(s.nb_surfaces, 0) AS nb_surfaces
    FROM references_extraites r
    LEFT JOIN surfaces_comptes s
        ON s.cleabs = r.cleabs_surface
)
SELECT
    COUNT(*) AS nb_references,
    COUNT(DISTINCT cleabs_surface) AS nb_references_distinctes,
    COUNT(DISTINCT cleabs_troncon) AS nb_troncons_concernes,

    COUNT(*) FILTER (
        WHERE nb_surfaces = 0
    ) AS nb_references_non_resolues,

    COUNT(*) FILTER (
        WHERE nb_surfaces = 1
    ) AS nb_references_resolues,

    COUNT(*) FILTER (
        WHERE nb_surfaces > 1
    ) AS nb_references_ambigues,

    ROUND(
        100.0 * COUNT(*) FILTER (WHERE nb_surfaces = 1)
        / NULLIF(COUNT(*), 0),
        2
    ) AS taux_resolution_pct,

    COUNT(DISTINCT cleabs_surface) FILTER (
        WHERE nb_surfaces = 0
    ) AS nb_identifiants_absents_distincts,

    COUNT(DISTINCT cleabs_surface) FILTER (
        WHERE nb_surfaces > 1
    ) AS nb_identifiants_ambigus_distincts

FROM references_qualifiees;


/*
===============================================================================
AUDIT BD TOPO 3.5
CARDINALITE troncon_hydrographique -> surface_hydrographique

OBJECTIF
    Mesurer le nombre de surfaces hydrographiques référencées par tronçon.

PERIMETRE
    Ensemble des tronçons hydrographiques chargés dans Silver.

METHODE
    Décomposer les références multiples séparées par "/",
    puis compter les références distinctes par tronçon.

RESULTAT ATTENDU
    Distribution des tronçons selon leur nombre de surfaces associées.

IMPACT / PRECAUTIONS
    SELECT uniquement. Aucune modification des données Silver.
===============================================================================
*/

WITH references_extraites AS (
    SELECT
        th.silver_id,
        th.cleabs AS cleabs_troncon,
        NULLIF(BTRIM(ref.reference), '') AS cleabs_surface
    FROM silver.bdt_troncon_hydrographique th
    CROSS JOIN LATERAL REGEXP_SPLIT_TO_TABLE(
        COALESCE(th.liens_vers_surface_hydrographique, ''),
        '/'
    ) AS ref(reference)
    WHERE NULLIF(BTRIM(ref.reference), '') IS NOT NULL
),
cardinalite AS (
    SELECT
        silver_id,
        cleabs_troncon,
        COUNT(DISTINCT cleabs_surface) AS nb_surfaces
    FROM references_extraites
    GROUP BY silver_id, cleabs_troncon
)
SELECT
    nb_surfaces,
    COUNT(*) AS nb_troncons,
    ROUND(
        100.0 * COUNT(*) / SUM(COUNT(*)) OVER (),
        2
    ) AS pourcentage_troncons
FROM cardinalite
GROUP BY nb_surfaces
ORDER BY nb_surfaces;


/*
===============================================================================
DIAGNOSTIC BD TOPO 3.5
RECHERCHE DE LA COUCHE ENTITE DE TRANSITION

OBJECTIF
    Identifier les tables Silver susceptibles de contenir les entités
    de transition.

PERIMETRE
    Schéma silver.

METHODE
    Recherche des noms de tables contenant transition ou entite.

RESULTAT ATTENDU
    Liste des tables candidates et de leur nombre de lignes.

IMPACT / PRECAUTIONS
    SELECT uniquement. Aucune modification des données.
===============================================================================
*/

SELECT
    table_schema,
    table_name
FROM information_schema.tables
WHERE table_schema = 'silver'
  AND table_type = 'BASE TABLE'
  AND (
      table_name ILIKE '%transition%'
      OR table_name ILIKE '%entite%'
  )
ORDER BY table_name;


/*
===============================================================================
AUDIT BD TOPO 3.5
RELATION : noeud_hydrographique -> cours_d_eau

OBJECTIF
    Mesurer la résolution des références amont et aval des nœuds
    hydrographiques vers les cours d'eau.

PERIMETRE
    Données Silver du département 34.

METHODE
    - Décomposer les références multiples séparées par "/".
    - Distinguer les liens AMONT et AVAL.
    - Comparer les références avec bdt_cours_d_eau.cleabs.
    - Détecter les références absentes et ambiguës.

RESULTAT ATTENDU
    Bilan de résolution séparé pour les liens amont et aval.

IMPACT / PRECAUTIONS
    SELECT uniquement.
    Aucune modification des données Silver.
===============================================================================
*/

WITH references_brutes AS (
    SELECT
        nh.silver_id,
        nh.cleabs AS cleabs_noeud,
        'AMONT' AS extremite,
        nh.liens_vers_cours_d_eau_amont AS liens
    FROM silver.bdt_noeud_hydrographique nh

    UNION ALL

    SELECT
        nh.silver_id,
        nh.cleabs AS cleabs_noeud,
        'AVAL' AS extremite,
        nh.liens_vers_cours_d_eau_aval AS liens
    FROM silver.bdt_noeud_hydrographique nh
),
references_extraites AS (
    SELECT
        r.silver_id,
        r.cleabs_noeud,
        r.extremite,
        NULLIF(BTRIM(ref.reference), '') AS cleabs_cours_eau
    FROM references_brutes r
    CROSS JOIN LATERAL REGEXP_SPLIT_TO_TABLE(
        COALESCE(r.liens, ''),
        '/'
    ) AS ref(reference)
    WHERE NULLIF(BTRIM(ref.reference), '') IS NOT NULL
),
cours_eau_comptes AS (
    SELECT
        cleabs,
        COUNT(*) AS nb_cours_eau
    FROM silver.bdt_cours_d_eau
    WHERE cleabs IS NOT NULL
    GROUP BY cleabs
),
references_qualifiees AS (
    SELECT
        r.*,
        COALESCE(c.nb_cours_eau, 0) AS nb_cours_eau
    FROM references_extraites r
    LEFT JOIN cours_eau_comptes c
        ON c.cleabs = r.cleabs_cours_eau
)
SELECT
    extremite,
    COUNT(*) AS nb_references,
    COUNT(DISTINCT cleabs_cours_eau) AS nb_references_distinctes,
    COUNT(DISTINCT cleabs_noeud) AS nb_noeuds_concernes,

    COUNT(*) FILTER (
        WHERE nb_cours_eau = 0
    ) AS nb_references_non_resolues,

    COUNT(*) FILTER (
        WHERE nb_cours_eau = 1
    ) AS nb_references_resolues,

    COUNT(*) FILTER (
        WHERE nb_cours_eau > 1
    ) AS nb_references_ambigues,

    ROUND(
        100.0 * COUNT(*) FILTER (WHERE nb_cours_eau = 1)
        / NULLIF(COUNT(*), 0),
        2
    ) AS taux_resolution_pct

FROM references_qualifiees
GROUP BY extremite
ORDER BY extremite;



/*
===============================================================================
AUDIT BD TOPO 3.5
HYDROGRAPHIE - INVENTAIRE GEOMETRIQUE DES TRONCONS ET DES NOEUDS

OBJECTIF
    Vérifier les caractéristiques géométriques réellement stockées
    dans Silver avant le contrôle topologique.

PERIMETRE
    - silver.bdt_troncon_hydrographique
    - silver.bdt_noeud_hydrographique

METHODE
    Mesurer :
    - le nombre total d'objets ;
    - les géométries NULL et vides ;
    - les types géométriques ;
    - les SRID ;
    - les dimensions ;
    - le drapeau Z/M.

RESULTAT ATTENDU
    Tronçons : LINESTRING, SRID 2154, 3 dimensions (XYZ).
    Nœuds : POINT, SRID 2154, 3 dimensions (XYZ).

IMPACT / PRECAUTIONS
    SELECT uniquement.
    Aucune transformation ni modification des géométries.
===============================================================================
*/

WITH geometries AS (
    SELECT
        'TRONCON_HYDROGRAPHIQUE' AS couche,
        geom
    FROM silver.bdt_troncon_hydrographique

    UNION ALL

    SELECT
        'NOEUD_HYDROGRAPHIQUE' AS couche,
        geom
    FROM silver.bdt_noeud_hydrographique
),
diagnostic AS (
    SELECT
        couche,
        geom,
        CASE
            WHEN geom IS NULL THEN 'GEOMETRIE_NULL'
            WHEN ST_IsEmpty(geom) THEN 'GEOMETRIE_VIDE'
            ELSE ST_GeometryType(geom)
        END AS type_geometrie,
        CASE
            WHEN geom IS NOT NULL THEN ST_SRID(geom)
        END AS srid,
        CASE
            WHEN geom IS NOT NULL THEN ST_NDims(geom)
        END AS dimensions,
        CASE
            WHEN geom IS NOT NULL THEN ST_Zmflag(geom)
        END AS indicateur_zm
    FROM geometries
)
SELECT
    couche,
    COUNT(*) AS nb_objets,

    COUNT(*) FILTER (
        WHERE geom IS NULL
    ) AS nb_geometries_null,

    COUNT(*) FILTER (
        WHERE geom IS NOT NULL AND ST_IsEmpty(geom)
    ) AS nb_geometries_vides,

    COUNT(*) FILTER (
        WHERE geom IS NOT NULL AND NOT ST_IsEmpty(geom)
    ) AS nb_geometries_exploitables,

    type_geometrie,
    srid,
    dimensions,
    indicateur_zm,

    COUNT(*) AS nb_occurrences

FROM diagnostic
GROUP BY
    couche,
    type_geometrie,
    srid,
    dimensions,
    indicateur_zm
ORDER BY couche, type_geometrie, srid, dimensions, indicateur_zm;



/*
===============================================================================
AUDIT BD TOPO 3.5
HYDROGRAPHIE - DISTANCE ENTRE EXTREMITES DES TRONCONS ET NOEUDS

OBJECTIF
    Vérifier la cohérence planimétrique entre les extrémités des tronçons
    hydrographiques et les nœuds désignés par les références initiale et finale.

PERIMETRE
    - silver.bdt_troncon_hydrographique
    - silver.bdt_noeud_hydrographique
    - Références initiales et finales résolues dans Silver.

METHODE
    - Rapprocher les références ini/fin avec noeud.cleabs.
    - Comparer ST_StartPoint avec le nœud initial.
    - Comparer ST_EndPoint avec le nœud final.
    - Calculer ST_Distance en 2D dans EPSG:2154.
    - Produire des statistiques et classes de distance.

RESULTAT ATTENDU
    Distribution des écarts planimétriques en mètres,
    séparément pour les extrémités initiales et finales.

IMPACT / PRECAUTIONS
    SELECT uniquement.
    Aucune modification ni réparation des géométries.
    Les références non résolues sont exclues du calcul.
===============================================================================
*/

WITH correspondances AS (
    SELECT
        th.cleabs AS cleabs_troncon,
        'INITIALE' AS extremite,
        th.lien_vers_noeud_hydrographique_ini AS ref_noeud,
        ST_Force2D(ST_StartPoint(th.geom)) AS point_extremite,
        ST_Force2D(nh.geom) AS point_noeud
    FROM silver.bdt_troncon_hydrographique th
    INNER JOIN silver.bdt_noeud_hydrographique nh
        ON nh.cleabs = th.lien_vers_noeud_hydrographique_ini

    UNION ALL

    SELECT
        th.cleabs AS cleabs_troncon,
        'FINALE' AS extremite,
        th.lien_vers_noeud_hydrographique_fin AS ref_noeud,
        ST_Force2D(ST_EndPoint(th.geom)) AS point_extremite,
        ST_Force2D(nh.geom) AS point_noeud
    FROM silver.bdt_troncon_hydrographique th
    INNER JOIN silver.bdt_noeud_hydrographique nh
        ON nh.cleabs = th.lien_vers_noeud_hydrographique_fin
),
distances AS (
    SELECT
        cleabs_troncon,
        extremite,
        ref_noeud,
        ST_Distance(point_extremite, point_noeud) AS distance_metres
    FROM correspondances
)
SELECT
    extremite,
    COUNT(*) AS nb_correspondances,

    COUNT(*) FILTER (
        WHERE distance_metres <= 0.01
    ) AS ecart_inferieur_ou_egal_1cm,

    COUNT(*) FILTER (
        WHERE distance_metres > 0.01
          AND distance_metres <= 0.10
    ) AS ecart_entre_1cm_et_10cm,

    COUNT(*) FILTER (
        WHERE distance_metres > 0.10
          AND distance_metres <= 1
    ) AS ecart_entre_10cm_et_1m,

    COUNT(*) FILTER (
        WHERE distance_metres > 1
          AND distance_metres <= 5
    ) AS ecart_entre_1m_et_5m,

    COUNT(*) FILTER (
        WHERE distance_metres > 5
    ) AS ecart_superieur_5m,

    ROUND(MIN(distance_metres)::numeric, 4) AS distance_min_m,
    ROUND(
        PERCENTILE_CONT(0.50)
        WITHIN GROUP (ORDER BY distance_metres)::numeric,
        4
    ) AS distance_mediane_m,
    ROUND(
        PERCENTILE_CONT(0.95)
        WITHIN GROUP (ORDER BY distance_metres)::numeric,
        4
    ) AS distance_p95_m,
    ROUND(MAX(distance_metres)::numeric, 4) AS distance_max_m,
    ROUND(AVG(distance_metres)::numeric, 4) AS distance_moyenne_m

FROM distances
GROUP BY extremite
ORDER BY extremite;

/*
===============================================================================
OBJECTIF
    Vérifier la concordance altimétrique (Z) entre les extrémités des tronçons
    hydrographiques et les nœuds hydrographiques référencés.

PERIMETRE
    silver.bdt_troncon_hydrographique
    silver.bdt_noeud_hydrographique
    Département 34 (chargement actuel).

METHODE
    - Comparaison du Z du point de départ avec le nœud initial.
    - Comparaison du Z du point d'arrivée avec le nœud final.
    - Calcul de l'écart absolu en mètres.
    - Statistiques et répartition par classes d'écart.

RESULTAT ATTENDU
    Nombre de correspondances, écarts nuls, écarts par classe,
    minimum, médiane, P95 et maximum.

IMPACT / PRECAUTIONS
    SELECT uniquement : aucune modification des données Silver.
    Les références de nœuds non résolues sont exclues.
===============================================================================
*/

WITH correspondances AS (
    SELECT
        'INITIALE' AS extremite,
        ST_Z(ST_StartPoint(th.geom)) AS z_troncon,
        ST_Z(nh.geom) AS z_noeud
    FROM silver.bdt_troncon_hydrographique th
    INNER JOIN silver.bdt_noeud_hydrographique nh
        ON nh.cleabs = th.lien_vers_noeud_hydrographique_ini
    WHERE th.geom IS NOT NULL
      AND nh.geom IS NOT NULL

    UNION ALL

    SELECT
        'FINALE' AS extremite,
        ST_Z(ST_EndPoint(th.geom)) AS z_troncon,
        ST_Z(nh.geom) AS z_noeud
    FROM silver.bdt_troncon_hydrographique th
    INNER JOIN silver.bdt_noeud_hydrographique nh
        ON nh.cleabs = th.lien_vers_noeud_hydrographique_fin
    WHERE th.geom IS NOT NULL
      AND nh.geom IS NOT NULL
),
ecarts AS (
    SELECT
        extremite,
        ABS(z_troncon - z_noeud) AS ecart_z_m
    FROM correspondances
    WHERE z_troncon IS NOT NULL
      AND z_noeud IS NOT NULL
)
SELECT
    extremite,
    COUNT(*) AS nb_correspondances,

    COUNT(*) FILTER (
        WHERE ecart_z_m = 0
    ) AS ecart_z_nul,

    COUNT(*) FILTER (
        WHERE ecart_z_m > 0 AND ecart_z_m <= 0.01
    ) AS ecart_inferieur_ou_egal_1cm,

    COUNT(*) FILTER (
        WHERE ecart_z_m > 0.01 AND ecart_z_m <= 0.10
    ) AS ecart_entre_1cm_et_10cm,

    COUNT(*) FILTER (
        WHERE ecart_z_m > 0.10 AND ecart_z_m <= 1
    ) AS ecart_entre_10cm_et_1m,

    COUNT(*) FILTER (
        WHERE ecart_z_m > 1 AND ecart_z_m <= 5
    ) AS ecart_entre_1m_et_5m,

    COUNT(*) FILTER (
        WHERE ecart_z_m > 5
    ) AS ecart_superieur_5m,

    ROUND(MIN(ecart_z_m)::numeric, 4) AS ecart_min_m,

    ROUND(
        PERCENTILE_CONT(0.50)
        WITHIN GROUP (ORDER BY ecart_z_m)::numeric,
        4
    ) AS ecart_mediane_m,

    ROUND(
        PERCENTILE_CONT(0.95)
        WITHIN GROUP (ORDER BY ecart_z_m)::numeric,
        4
    ) AS ecart_p95_m,

    ROUND(MAX(ecart_z_m)::numeric, 4) AS ecart_max_m,

    ROUND(AVG(ecart_z_m)::numeric, 4) AS ecart_moyen_m

FROM ecarts
GROUP BY extremite
ORDER BY extremite;
/*
===============================================================================
OBJECTIF
    Vérifier la concordance altimétrique (Z) entre les extrémités des tronçons
    hydrographiques et les nœuds hydrographiques référencés.

PERIMETRE
    silver.bdt_troncon_hydrographique
    silver.bdt_noeud_hydrographique
    Département 34 (chargement actuel).

METHODE
    - Comparaison du Z du point de départ avec le nœud initial.
    - Comparaison du Z du point d'arrivée avec le nœud final.
    - Calcul de l'écart absolu en mètres.
    - Statistiques et répartition par classes d'écart.

RESULTAT ATTENDU
    Nombre de correspondances, écarts nuls, écarts par classe,
    minimum, médiane, P95 et maximum.

IMPACT / PRECAUTIONS
    SELECT uniquement : aucune modification des données Silver.
    Les références de nœuds non résolues sont exclues.
===============================================================================
*/

WITH correspondances AS (
    SELECT
        'INITIALE' AS extremite,
        ST_Z(ST_StartPoint(th.geom)) AS z_troncon,
        ST_Z(nh.geom) AS z_noeud
    FROM silver.bdt_troncon_hydrographique th
    INNER JOIN silver.bdt_noeud_hydrographique nh
        ON nh.cleabs = th.lien_vers_noeud_hydrographique_ini
    WHERE th.geom IS NOT NULL
      AND nh.geom IS NOT NULL

    UNION ALL

    SELECT
        'FINALE' AS extremite,
        ST_Z(ST_EndPoint(th.geom)) AS z_troncon,
        ST_Z(nh.geom) AS z_noeud
    FROM silver.bdt_troncon_hydrographique th
    INNER JOIN silver.bdt_noeud_hydrographique nh
        ON nh.cleabs = th.lien_vers_noeud_hydrographique_fin
    WHERE th.geom IS NOT NULL
      AND nh.geom IS NOT NULL
),
ecarts AS (
    SELECT
        extremite,
        ABS(z_troncon - z_noeud) AS ecart_z_m
    FROM correspondances
    WHERE z_troncon IS NOT NULL
      AND z_noeud IS NOT NULL
)
SELECT
    extremite,
    COUNT(*) AS nb_correspondances,

    COUNT(*) FILTER (
        WHERE ecart_z_m = 0
    ) AS ecart_z_nul,

    COUNT(*) FILTER (
        WHERE ecart_z_m > 0 AND ecart_z_m <= 0.01
    ) AS ecart_inferieur_ou_egal_1cm,

    COUNT(*) FILTER (
        WHERE ecart_z_m > 0.01 AND ecart_z_m <= 0.10
    ) AS ecart_entre_1cm_et_10cm,

    COUNT(*) FILTER (
        WHERE ecart_z_m > 0.10 AND ecart_z_m <= 1
    ) AS ecart_entre_10cm_et_1m,

    COUNT(*) FILTER (
        WHERE ecart_z_m > 1 AND ecart_z_m <= 5
    ) AS ecart_entre_1m_et_5m,

    COUNT(*) FILTER (
        WHERE ecart_z_m > 5
    ) AS ecart_superieur_5m,

    ROUND(MIN(ecart_z_m)::numeric, 4) AS ecart_min_m,

    ROUND(
        PERCENTILE_CONT(0.50)
        WITHIN GROUP (ORDER BY ecart_z_m)::numeric,
        4
    ) AS ecart_mediane_m,

    ROUND(
        PERCENTILE_CONT(0.95)
        WITHIN GROUP (ORDER BY ecart_z_m)::numeric,
        4
    ) AS ecart_p95_m,

    ROUND(MAX(ecart_z_m)::numeric, 4) AS ecart_max_m,

    ROUND(AVG(ecart_z_m)::numeric, 4) AS ecart_moyen_m

FROM ecarts
GROUP BY extremite
ORDER BY extremite;

/*
===============================================================================
OBJECTIF
    Identifier les 100 plus grands écarts altimétriques entre les extrémités
    des tronçons hydrographiques et les nœuds hydrographiques référencés.

PERIMETRE
    Département 34 - couches hydrographiques Silver.

METHODE
    Comparaison des Z des extrémités et des nœuds référencés.
    Tri décroissant sur l'écart absolu.
    Conservation des 100 écarts les plus importants.

RESULTAT ATTENDU
    Liste des écarts avec identifiants, altitudes, coordonnées XY et Z.

IMPACT / PRECAUTIONS
    SELECT uniquement.
    Aucune modification des géométries ou des données Silver.
===============================================================================
*/

WITH correspondances AS (
    SELECT
        'INITIALE' AS extremite,
        th.cleabs AS cleabs_troncon,
        th.lien_vers_noeud_hydrographique_ini AS cleabs_noeud,
        ST_X(ST_StartPoint(th.geom)) AS x_troncon,
        ST_Y(ST_StartPoint(th.geom)) AS y_troncon,
        ST_Z(ST_StartPoint(th.geom)) AS z_troncon,
        ST_X(nh.geom) AS x_noeud,
        ST_Y(nh.geom) AS y_noeud,
        ST_Z(nh.geom) AS z_noeud
    FROM silver.bdt_troncon_hydrographique th
    INNER JOIN silver.bdt_noeud_hydrographique nh
        ON nh.cleabs = th.lien_vers_noeud_hydrographique_ini

    UNION ALL

    SELECT
        'FINALE',
        th.cleabs,
        th.lien_vers_noeud_hydrographique_fin,
        ST_X(ST_EndPoint(th.geom)),
        ST_Y(ST_EndPoint(th.geom)),
        ST_Z(ST_EndPoint(th.geom)),
        ST_X(nh.geom),
        ST_Y(nh.geom),
        ST_Z(nh.geom)
    FROM silver.bdt_troncon_hydrographique th
    INNER JOIN silver.bdt_noeud_hydrographique nh
        ON nh.cleabs = th.lien_vers_noeud_hydrographique_fin
),
ecarts AS (
    SELECT
        *,
        ABS(z_troncon - z_noeud) AS ecart_z_m
    FROM correspondances
    WHERE z_troncon IS NOT NULL
      AND z_noeud IS NOT NULL
)
SELECT
    extremite,
    cleabs_troncon,
    cleabs_noeud,
    ROUND(z_troncon::numeric, 3) AS z_troncon_m,
    ROUND(z_noeud::numeric, 3) AS z_noeud_m,
    ROUND(ecart_z_m::numeric, 3) AS ecart_z_m,
    ROUND(x_troncon::numeric, 3) AS x_troncon,
    ROUND(y_troncon::numeric, 3) AS y_troncon,
    ROUND(x_noeud::numeric, 3) AS x_noeud,
    ROUND(y_noeud::numeric, 3) AS y_noeud
FROM ecarts
WHERE ecart_z_m > 0
ORDER BY ecart_z_m DESC
LIMIT 100;

/*
===============================================================================
OBJECTIF
    Quantifier les valeurs Z égales à -1000 aux extrémités des tronçons
    hydrographiques et les comparer aux altitudes des nœuds référencés.

PERIMETRE
    silver.bdt_troncon_hydrographique
    silver.bdt_noeud_hydrographique

METHODE
    Analyse séparée des extrémités initiales et finales.
    Distinction des valeurs -1000 et des autres altitudes.

RESULTAT ATTENDU
    Quantification des valeurs -1000 et des écarts Z associés.

IMPACT / PRECAUTIONS
    SELECT uniquement.
    Aucune modification des données Silver.
===============================================================================
*/

WITH correspondances AS (
    SELECT
        'INITIALE' AS extremite,
        th.cleabs AS cleabs_troncon,
        nh.cleabs AS cleabs_noeud,
        ST_Z(ST_StartPoint(th.geom)) AS z_troncon,
        ST_Z(nh.geom) AS z_noeud
    FROM silver.bdt_troncon_hydrographique th
    JOIN silver.bdt_noeud_hydrographique nh
      ON nh.cleabs = th.lien_vers_noeud_hydrographique_ini

    UNION ALL

    SELECT
        'FINALE',
        th.cleabs,
        nh.cleabs,
        ST_Z(ST_EndPoint(th.geom)),
        ST_Z(nh.geom)
    FROM silver.bdt_troncon_hydrographique th
    JOIN silver.bdt_noeud_hydrographique nh
      ON nh.cleabs = th.lien_vers_noeud_hydrographique_fin
),

donnees_analyse AS (
    SELECT
        *,
        ABS(z_troncon - z_noeud) AS ecart_z
    FROM correspondances
    WHERE z_troncon IS NOT NULL
      AND z_noeud IS NOT NULL
)

SELECT
    extremite,
    COUNT(*) AS nb_correspondances,

    COUNT(*) FILTER (
        WHERE z_troncon = -1000
    ) AS nb_z_troncon_moins_1000,

    COUNT(*) FILTER (
        WHERE z_troncon <> -1000
    ) AS nb_z_troncon_different_moins_1000,

    COUNT(*) FILTER (
        WHERE z_noeud = -1000
    ) AS nb_z_noeud_moins_1000,

    COUNT(*) FILTER (
        WHERE z_troncon = -1000
          AND z_noeud <> -1000
    ) AS nb_troncon_moins_1000_noeud_autre,

    COUNT(*) FILTER (
        WHERE z_troncon <> -1000
          AND z_noeud <> -1000
          AND ecart_z > 0
    ) AS nb_ecarts_hors_moins_1000,

    COUNT(*) FILTER (
        WHERE ecart_z = 0
    ) AS nb_z_identiques,

    ROUND(MIN(z_troncon)::numeric, 3) AS z_troncon_min,
    ROUND(MAX(z_troncon)::numeric, 3) AS z_troncon_max,
    ROUND(MIN(z_noeud)::numeric, 3) AS z_noeud_min,
    ROUND(MAX(z_noeud)::numeric, 3) AS z_noeud_max

FROM donnees_analyse
GROUP BY extremite
ORDER BY extremite;

/*
===============================================================================
OBJECTIF
    Mesurer la cohérence altimétrique réelle entre les tronçons et les nœuds
    hydrographiques, en excluant la valeur Z = -1000.

PERIMETRE
    silver.bdt_troncon_hydrographique
    silver.bdt_noeud_hydrographique
    Département 34.

METHODE
    - Comparaison des extrémités initiales et finales.
    - Exclusion des correspondances dont l'un des deux Z vaut -1000.
    - Calcul des écarts absolus et de leur distribution.
    - Calcul des statistiques descriptives.

RESULTAT ATTENDU
    Taux de concordance exacte et distribution des écarts Z
    sur les seules altitudes exploitables.

IMPACT / PRECAUTIONS
    SELECT uniquement.
    Aucune modification des données Silver.
    -1000 est traité ici comme une valeur à exclure du calcul,
    sans préjuger encore de sa signification officielle dans la source IGN.
===============================================================================
*/

WITH correspondances AS (
    SELECT
        'INITIALE' AS extremite,
        ST_Z(ST_StartPoint(th.geom)) AS z_troncon,
        ST_Z(nh.geom) AS z_noeud
    FROM silver.bdt_troncon_hydrographique th
    JOIN silver.bdt_noeud_hydrographique nh
      ON nh.cleabs = th.lien_vers_noeud_hydrographique_ini

    UNION ALL

    SELECT
        'FINALE',
        ST_Z(ST_EndPoint(th.geom)),
        ST_Z(nh.geom)
    FROM silver.bdt_troncon_hydrographique th
    JOIN silver.bdt_noeud_hydrographique nh
      ON nh.cleabs = th.lien_vers_noeud_hydrographique_fin
),

altitudes_exploitables AS (
    SELECT
        extremite,
        z_troncon,
        z_noeud,
        ABS(z_troncon - z_noeud) AS ecart_z
    FROM correspondances
    WHERE z_troncon IS NOT NULL
      AND z_noeud IS NOT NULL
      AND z_troncon <> -1000
      AND z_noeud <> -1000
)

SELECT
    extremite,
    COUNT(*) AS nb_correspondances_exploitables,

    COUNT(*) FILTER (
        WHERE ecart_z = 0
    ) AS nb_z_identiques,

    COUNT(*) FILTER (
        WHERE ecart_z > 0
    ) AS nb_z_differents,

    ROUND(
        100.0 * COUNT(*) FILTER (WHERE ecart_z = 0)
        / NULLIF(COUNT(*), 0),
        2
    ) AS taux_concordance_pct,

    COUNT(*) FILTER (
        WHERE ecart_z > 0 AND ecart_z <= 0.01
    ) AS ecart_inferieur_ou_egal_1cm,

    COUNT(*) FILTER (
        WHERE ecart_z > 0.01 AND ecart_z <= 0.10
    ) AS ecart_entre_1cm_et_10cm,

    COUNT(*) FILTER (
        WHERE ecart_z > 0.10 AND ecart_z <= 1
    ) AS ecart_entre_10cm_et_1m,

    COUNT(*) FILTER (
        WHERE ecart_z > 1 AND ecart_z <= 5
    ) AS ecart_entre_1m_et_5m,

    COUNT(*) FILTER (
        WHERE ecart_z > 5
    ) AS ecart_superieur_5m,

    ROUND(MIN(ecart_z)::numeric, 3) AS ecart_min_m,

    ROUND(
        PERCENTILE_CONT(0.50)
        WITHIN GROUP (ORDER BY ecart_z)::numeric,
        3
    ) AS ecart_mediane_m,

    ROUND(
        PERCENTILE_CONT(0.95)
        WITHIN GROUP (ORDER BY ecart_z)::numeric,
        3
    ) AS ecart_p95_m,

    ROUND(MAX(ecart_z)::numeric, 3) AS ecart_max_m,

    ROUND(AVG(ecart_z)::numeric, 3) AS ecart_moyen_m

FROM altitudes_exploitables
GROUP BY extremite
ORDER BY extremite;

/*
===============================================================================
OBJECTIF
    Identifier les écarts altimétriques supérieurs à 5 mètres entre les
    extrémités des tronçons hydrographiques et les nœuds référencés.

PERIMETRE
    silver.bdt_troncon_hydrographique
    silver.bdt_noeud_hydrographique

METHODE
    Comparaison des Z initiaux et finaux.
    Exclusion des valeurs Z égales à -1000.
    Extraction des écarts strictement supérieurs à 5 mètres.

RESULTAT ATTENDU
    Liste des correspondances présentant les écarts les plus importants,
    avec leurs identifiants, altitudes et coordonnées.

IMPACT / PRECAUTIONS
    SELECT uniquement.
    Aucune modification des données Silver.
===============================================================================
*/

WITH correspondances AS (
    SELECT
        'INITIALE' AS extremite,
        th.cleabs AS cleabs_troncon,
        nh.cleabs AS cleabs_noeud,
        ST_Z(ST_StartPoint(th.geom)) AS z_troncon,
        ST_Z(nh.geom) AS z_noeud,
        ST_X(ST_StartPoint(th.geom)) AS x,
        ST_Y(ST_StartPoint(th.geom)) AS y
    FROM silver.bdt_troncon_hydrographique th
    JOIN silver.bdt_noeud_hydrographique nh
      ON nh.cleabs = th.lien_vers_noeud_hydrographique_ini

    UNION ALL

    SELECT
        'FINALE',
        th.cleabs,
        nh.cleabs,
        ST_Z(ST_EndPoint(th.geom)),
        ST_Z(nh.geom),
        ST_X(ST_EndPoint(th.geom)),
        ST_Y(ST_EndPoint(th.geom))
    FROM silver.bdt_troncon_hydrographique th
    JOIN silver.bdt_noeud_hydrographique nh
      ON nh.cleabs = th.lien_vers_noeud_hydrographique_fin
)
SELECT
    extremite,
    cleabs_troncon,
    cleabs_noeud,
    ROUND(z_troncon::numeric, 3) AS z_troncon_m,
    ROUND(z_noeud::numeric, 3) AS z_noeud_m,
    ROUND(ABS(z_troncon - z_noeud)::numeric, 3) AS ecart_z_m,
    ROUND(x::numeric, 3) AS x_l93,
    ROUND(y::numeric, 3) AS y_l93
FROM correspondances
WHERE z_troncon IS NOT NULL
  AND z_noeud IS NOT NULL
  AND z_troncon <> -1000
  AND z_noeud <> -1000
  AND ABS(z_troncon - z_noeud) > 5
ORDER BY ABS(z_troncon - z_noeud) DESC;

/*
===============================================================================
OBJECTIF
    Quantifier les valeurs Z égales à zéro dans les couches hydrographiques
    et identifier leur présence aux extrémités des tronçons.

PERIMETRE
    silver.bdt_troncon_hydrographique
    silver.bdt_noeud_hydrographique

METHODE
    Comptage des Z égaux à zéro et à -1000 :
      - sur les géométries des nœuds ;
      - sur les points de départ et d'arrivée des tronçons ;
      - sur les correspondances attributaires entre les deux couches.

RESULTAT ATTENDU
    Fréquence des valeurs Z égales à zéro et -1000 pour chaque catégorie.

IMPACT / PRECAUTIONS
    SELECT uniquement.
    Aucune modification des données Silver.
    Ne pas assimiler automatiquement Z = 0 à une altitude inconnue.
===============================================================================
*/

WITH valeurs_z AS (

    SELECT
        'NOEUD' AS couche,
        'GEOMETRIE' AS position,
        ST_Z(geom) AS z
    FROM silver.bdt_noeud_hydrographique
    WHERE geom IS NOT NULL

    UNION ALL

    SELECT
        'TRONCON',
        'INITIALE',
        ST_Z(ST_StartPoint(geom))
    FROM silver.bdt_troncon_hydrographique
    WHERE geom IS NOT NULL

    UNION ALL

    SELECT
        'TRONCON',
        'FINALE',
        ST_Z(ST_EndPoint(geom))
    FROM silver.bdt_troncon_hydrographique
    WHERE geom IS NOT NULL
)

SELECT
    couche,
    position,
    COUNT(*) AS nb_objets,

    COUNT(*) FILTER (
        WHERE z = 0
    ) AS nb_z_zero,

    COUNT(*) FILTER (
        WHERE z = -1000
    ) AS nb_z_moins_1000,

    COUNT(*) FILTER (
        WHERE z IS NOT NULL
          AND z NOT IN (0, -1000)
    ) AS nb_z_autres,

    COUNT(*) FILTER (
        WHERE z IS NULL
    ) AS nb_z_null,

    ROUND(
        100.0 * COUNT(*) FILTER (WHERE z = 0)
        / NULLIF(COUNT(*), 0),
        2
    ) AS taux_z_zero_pct,

    ROUND(MIN(z)::numeric, 3) AS z_min,
    ROUND(MAX(z)::numeric, 3) AS z_max

FROM valeurs_z
GROUP BY couche, position
ORDER BY couche, position;
/*
===============================================================================
OBJECTIF
    Quantifier les valeurs Z égales à zéro dans les couches hydrographiques
    et identifier leur présence aux extrémités des tronçons.

PERIMETRE
    silver.bdt_troncon_hydrographique
    silver.bdt_noeud_hydrographique

METHODE
    Comptage des Z égaux à zéro et à -1000 :
      - sur les géométries des nœuds ;
      - sur les points de départ et d'arrivée des tronçons ;
      - sur les correspondances attributaires entre les deux couches.

RESULTAT ATTENDU
    Fréquence des valeurs Z égales à zéro et -1000 pour chaque catégorie.

IMPACT / PRECAUTIONS
    SELECT uniquement.
    Aucune modification des données Silver.
    Ne pas assimiler automatiquement Z = 0 à une altitude inconnue.
===============================================================================
*/

WITH valeurs_z AS (

    SELECT
        'NOEUD' AS couche,
        'GEOMETRIE' AS position,
        ST_Z(geom) AS z
    FROM silver.bdt_noeud_hydrographique
    WHERE geom IS NOT NULL

    UNION ALL

    SELECT
        'TRONCON',
        'INITIALE',
        ST_Z(ST_StartPoint(geom))
    FROM silver.bdt_troncon_hydrographique
    WHERE geom IS NOT NULL

    UNION ALL

    SELECT
        'TRONCON',
        'FINALE',
        ST_Z(ST_EndPoint(geom))
    FROM silver.bdt_troncon_hydrographique
    WHERE geom IS NOT NULL
)

SELECT
    couche,
    position,
    COUNT(*) AS nb_objets,

    COUNT(*) FILTER (
        WHERE z = 0
    ) AS nb_z_zero,

    COUNT(*) FILTER (
        WHERE z = -1000
    ) AS nb_z_moins_1000,

    COUNT(*) FILTER (
        WHERE z IS NOT NULL
          AND z NOT IN (0, -1000)
    ) AS nb_z_autres,

    COUNT(*) FILTER (
        WHERE z IS NULL
    ) AS nb_z_null,

    ROUND(
        100.0 * COUNT(*) FILTER (WHERE z = 0)
        / NULLIF(COUNT(*), 0),
        2
    ) AS taux_z_zero_pct,

    ROUND(MIN(z)::numeric, 3) AS z_min,
    ROUND(MAX(z)::numeric, 3) AS z_max

FROM valeurs_z
GROUP BY couche, position
ORDER BY couche, position;

/*
===============================================================================
OBJECTIF
    Vérifier la cohérence des valeurs Z égales à zéro entre les tronçons
    hydrographiques et les nœuds référencés.

PERIMETRE
    silver.bdt_troncon_hydrographique
    silver.bdt_noeud_hydrographique

METHODE
    Comparaison des valeurs Z aux extrémités initiales et finales.
    Classification des couples selon la présence de Z = 0 et Z = -1000.

RESULTAT ATTENDU
    Nombre de correspondances pour chaque combinaison de valeurs Z.

IMPACT / PRECAUTIONS
    SELECT uniquement.
    Aucune modification des données Silver.
    Z = 0 et Z = -1000 sont conservés comme valeurs sources.
===============================================================================
*/

WITH correspondances AS (
    SELECT
        'INITIALE' AS extremite,
        ST_Z(ST_StartPoint(th.geom)) AS z_troncon,
        ST_Z(nh.geom) AS z_noeud
    FROM silver.bdt_troncon_hydrographique th
    JOIN silver.bdt_noeud_hydrographique nh
      ON nh.cleabs = th.lien_vers_noeud_hydrographique_ini

    UNION ALL

    SELECT
        'FINALE',
        ST_Z(ST_EndPoint(th.geom)),
        ST_Z(nh.geom)
    FROM silver.bdt_troncon_hydrographique th
    JOIN silver.bdt_noeud_hydrographique nh
      ON nh.cleabs = th.lien_vers_noeud_hydrographique_fin
),

classification AS (
    SELECT
        extremite,
        CASE
            WHEN z_troncon = 0 AND z_noeud = 0
                THEN 'ZERO_DES_DEUX_COTES'
            WHEN z_troncon = 0 AND z_noeud <> 0
                THEN 'ZERO_COTE_TRONCON'
            WHEN z_troncon <> 0 AND z_noeud = 0
                THEN 'ZERO_COTE_NOEUD'
            ELSE 'AUCUN_ZERO'
        END AS situation,

        CASE
            WHEN z_troncon = -1000 AND z_noeud = -1000
                THEN 'MOINS_1000_DES_DEUX_COTES'
            WHEN z_troncon = -1000 OR z_noeud = -1000
                THEN 'MOINS_1000_UN_COTE'
            ELSE 'AUCUN_MOINS_1000'
        END AS situation_moins_1000

    FROM correspondances
    WHERE z_troncon IS NOT NULL
      AND z_noeud IS NOT NULL
)

SELECT
    extremite,
    situation,
    situation_moins_1000,
    COUNT(*) AS nb_correspondances
FROM classification
GROUP BY
    extremite,
    situation,
    situation_moins_1000
ORDER BY
    extremite,
    situation,
    situation_moins_1000;

/*
===============================================================================
OBJECTIF
    Extraire les correspondances où le Z du tronçon vaut zéro alors que
    le Z du nœud référencé est différent de zéro et de -1000.

PERIMETRE
    silver.bdt_troncon_hydrographique
    silver.bdt_noeud_hydrographique

METHODE
    Comparaison des Z aux extrémités initiales et finales.
    Sélection des cas Z tronçon = 0 et Z nœud différent de 0 et -1000.

RESULTAT ATTENDU
    Identification des 41 correspondances concernées.

IMPACT / PRECAUTIONS
    SELECT uniquement.
    Aucune modification des données Silver.
===============================================================================
*/

WITH correspondances AS (
    SELECT
        'INITIALE' AS extremite,
        th.cleabs AS cleabs_troncon,
        nh.cleabs AS cleabs_noeud,
        ST_Z(ST_StartPoint(th.geom)) AS z_troncon,
        ST_Z(nh.geom) AS z_noeud,
        ST_X(ST_StartPoint(th.geom)) AS x,
        ST_Y(ST_StartPoint(th.geom)) AS y
    FROM silver.bdt_troncon_hydrographique th
    JOIN silver.bdt_noeud_hydrographique nh
      ON nh.cleabs = th.lien_vers_noeud_hydrographique_ini

    UNION ALL

    SELECT
        'FINALE',
        th.cleabs,
        nh.cleabs,
        ST_Z(ST_EndPoint(th.geom)),
        ST_Z(nh.geom),
        ST_X(ST_EndPoint(th.geom)),
        ST_Y(ST_EndPoint(th.geom))
    FROM silver.bdt_troncon_hydrographique th
    JOIN silver.bdt_noeud_hydrographique nh
      ON nh.cleabs = th.lien_vers_noeud_hydrographique_fin
)
SELECT
    extremite,
    cleabs_troncon,
    cleabs_noeud,
    z_troncon,
    z_noeud,
    ABS(z_troncon - z_noeud) AS ecart_z_m,
    ROUND(x::numeric, 3) AS x_l93,
    ROUND(y::numeric, 3) AS y_l93
FROM correspondances
WHERE z_troncon = 0
  AND z_noeud <> 0
  AND z_noeud <> -1000
ORDER BY ABS(z_troncon - z_noeud) DESC;

/*
===============================================================================
OBJECTIF
    Constituer la liste des correspondances présentant un Z tronçon égal à
    zéro et un Z nœud différent de zéro et de -1000.

PERIMETRE
    Tronçons et nœuds hydrographiques du département 34.

METHODE
    Comparaison des Z des extrémités et des nœuds référencés.
    Conservation des identifiants nécessaires au contrôle dans le GeoPackage.

RESULTAT ATTENDU
    41 lignes contenant extremite, cleabs_troncon et cleabs_noeud.

IMPACT / PRECAUTIONS
    SELECT uniquement. Aucune modification de Silver.
===============================================================================
*/

WITH correspondances AS (
    SELECT
        'INITIALE' AS extremite,
        th.cleabs AS cleabs_troncon,
        nh.cleabs AS cleabs_noeud,
        ST_Z(ST_StartPoint(th.geom)) AS z_troncon,
        ST_Z(nh.geom) AS z_noeud
    FROM silver.bdt_troncon_hydrographique th
    JOIN silver.bdt_noeud_hydrographique nh
      ON nh.cleabs = th.lien_vers_noeud_hydrographique_ini

    UNION ALL

    SELECT
        'FINALE',
        th.cleabs,
        nh.cleabs,
        ST_Z(ST_EndPoint(th.geom)),
        ST_Z(nh.geom)
    FROM silver.bdt_troncon_hydrographique th
    JOIN silver.bdt_noeud_hydrographique nh
      ON nh.cleabs = th.lien_vers_noeud_hydrographique_fin
)
SELECT
    extremite,
    cleabs_troncon,
    cleabs_noeud,
    z_troncon,
    z_noeud
FROM correspondances
WHERE z_troncon = 0
  AND z_noeud <> 0
  AND z_noeud <> -1000
ORDER BY extremite, cleabs_troncon;


/*
OBJECTIF :
    Inventorier les classes d'objets référencées par la toponymie.

PERIMETRE :
    silver.bdt_toponymie.

METHODE :
    Regroupement par classe_de_l_objet.
    Comptage des références et des identifiants distincts.
    Identification des valeurs nulles ou vides.

RESULTAT ATTENDU :
    Liste des classes référencées, avec leur volumétrie.

IMPACT/PRECAUTIONS :
    Lecture seule. Aucune modification des données Silver.
*/

SELECT
    classe_de_l_objet,
    COUNT(*) AS nb_toponymes,
    COUNT(cleabs_de_l_objet) AS nb_references_renseignees,
    COUNT(DISTINCT cleabs_de_l_objet) AS nb_objets_distincts,
    COUNT(*) FILTER (
        WHERE cleabs_de_l_objet IS NULL
           OR BTRIM(cleabs_de_l_objet) = ''
    ) AS nb_references_absentes
FROM silver.bdt_toponymie
GROUP BY classe_de_l_objet
ORDER BY nb_toponymes DESC;

/*
OBJECTIF :
    Recenser les tables Silver BD TOPO disponibles pour l'audit
    des références de la toponymie.

PERIMETRE :
    Schéma silver, tables préfixées bdt_.

METHODE :
    Lecture du catalogue PostgreSQL.

RESULTAT ATTENDU :
    Liste des tables cibles potentielles pour les 21 classes
    de la table bdt_toponymie.

IMPACT/PRECAUTIONS :
    Lecture seule. Aucune modification du schéma ou des données.
*/

SELECT
    table_name
FROM information_schema.tables
WHERE table_schema = 'silver'
  AND table_type = 'BASE TABLE'
  AND table_name LIKE 'bdt_%'
ORDER BY table_name;



-- ============================================================
-- BD TOPO - INSPECTION DU MODELE DE PUBLICATION GOLD
-- Objectif :
--   1. Examiner les colonnes et types
--   2. Examiner les contraintes PK, FK, UNIQUE et CHECK
--   3. Préparer l'alignement du Gold BD TOPO
-- Schema : meta
-- ============================================================

-- 1. Colonnes
SELECT
    c.table_name,
    c.ordinal_position,
    c.column_name,
    c.data_type,
    c.udt_name,
    c.character_maximum_length,
    c.is_nullable,
    c.column_default
FROM information_schema.columns c
WHERE c.table_schema = 'meta'
  AND c.table_name IN (
      'gold_snapshot',
      'gold_snapshot_control',
      'gold_snapshot_object',
      'gold_snapshot_source',
      'ingestion_execution'
  )
ORDER BY c.table_name, c.ordinal_position;


-- 2. Contraintes
SELECT
    tc.table_name,
    tc.constraint_name,
    tc.constraint_type,
    kcu.column_name,
    ccu.table_name AS referenced_table,
    ccu.column_name AS referenced_column,
    rc.update_rule,
    rc.delete_rule
FROM information_schema.table_constraints tc
LEFT JOIN information_schema.key_column_usage kcu
       ON tc.constraint_schema = kcu.constraint_schema
      AND tc.constraint_name = kcu.constraint_name
      AND tc.table_name = kcu.table_name
LEFT JOIN information_schema.constraint_column_usage ccu
       ON tc.constraint_schema = ccu.constraint_schema
      AND tc.constraint_name = ccu.constraint_name
LEFT JOIN information_schema.referential_constraints rc
       ON tc.constraint_schema = rc.constraint_schema
      AND tc.constraint_name = rc.constraint_name
WHERE tc.constraint_schema = 'meta'
  AND tc.table_name IN (
      'gold_snapshot',
      'gold_snapshot_control',
      'gold_snapshot_object',
      'gold_snapshot_source',
      'ingestion_execution'
  )
ORDER BY tc.table_name, tc.constraint_type, tc.constraint_name;


-- 3. Index
SELECT
    schemaname,
    tablename,
    indexname,
    indexdef
FROM pg_indexes
WHERE schemaname = 'meta'
  AND tablename IN (
      'gold_snapshot',
      'gold_snapshot_control',
      'gold_snapshot_object',
      'gold_snapshot_source',
      'ingestion_execution'
  )
ORDER BY tablename, indexname;


-- ============================================================
-- PROJET : BAN GEOLOCALISATION / BD TOPO
-- OBJET   : Inspection des contraintes du mécanisme Gold
-- BASE    : ban_geolocalisation
-- SCHEMA  : meta
--
-- OBJECTIFS :
--   1. Identifier les clés primaires (PRIMARY KEY).
--   2. Identifier les clés étrangères (FOREIGN KEY).
--   3. Identifier les contraintes d'unicité (UNIQUE).
--   4. Identifier les contraintes de contrôle (CHECK).
--   5. Vérifier les colonnes concernées et les références.
--
-- TABLES EXAMINEES :
--   meta.gold_snapshot
--   meta.gold_snapshot_control
--   meta.gold_snapshot_object
--   meta.gold_snapshot_source
--   meta.ingestion_execution
--
-- IMPACT :
--   Requête strictement en lecture seule.
--   Aucune création, modification ou suppression.
-- ============================================================


SELECT
    tc.table_schema,
    tc.table_name,
    tc.constraint_name,
    tc.constraint_type,

    -- Colonne portant la contrainte
    kcu.column_name,

    -- Position de la colonne dans la contrainte
    kcu.ordinal_position,

    -- Table référencée en cas de clé étrangère
    ccu.table_schema AS referenced_schema,
    ccu.table_name AS referenced_table,
    ccu.column_name AS referenced_column,

    -- Règles de mise à jour et suppression
    rc.update_rule,
    rc.delete_rule

FROM information_schema.table_constraints tc

-- Association entre contrainte et colonnes locales
LEFT JOIN information_schema.key_column_usage kcu
    ON tc.constraint_schema = kcu.constraint_schema
   AND tc.constraint_name = kcu.constraint_name
   AND tc.table_name = kcu.table_name

-- Identification des colonnes référencées
LEFT JOIN information_schema.constraint_column_usage ccu
    ON tc.constraint_schema = ccu.constraint_schema
   AND tc.constraint_name = ccu.constraint_name

-- Règles propres aux clés étrangères
LEFT JOIN information_schema.referential_constraints rc
    ON tc.constraint_schema = rc.constraint_schema
   AND tc.constraint_name = rc.constraint_name

WHERE tc.constraint_schema = 'meta'

  -- Périmètre des tables à examiner
  AND tc.table_name IN (
      'gold_snapshot',
      'gold_snapshot_control',
      'gold_snapshot_object',
      'gold_snapshot_source',
      'ingestion_execution'
  )

ORDER BY
    tc.table_name,
    tc.constraint_type,
    tc.constraint_name,
    kcu.ordinal_position;

-- ============================================================
-- FIN DE L'INSPECTION
-- ============================================================

-- ============================================================
-- AUDIT DU MODELE POSTGRESQL D'ACQUISITION
-- Schéma : meta
--
-- Objectif :
--   1. Relever les colonnes et leurs propriétés.
--   2. Relever les contraintes PK, FK, UNIQUE et CHECK.
--   3. Relever les index.
--   4. Récupérer les commentaires des tables et colonnes.
--
-- Tables :
--   meta.acquisition
--   meta.content_object
--   meta.dataset_version
--   meta.acquisition_dataset
--
-- Cette requête est strictement en lecture seule.
-- ============================================================


-- ============================================================
-- 1. COLONNES
-- ============================================================

SELECT
    c.table_name,
    c.ordinal_position,
    c.column_name,
    c.data_type,
    c.udt_name,
    c.character_maximum_length,
    c.numeric_precision,
    c.numeric_scale,
    c.is_nullable,
    c.column_default,
    col_description(
        format('%I.%I', c.table_schema, c.table_name)::regclass,
        c.ordinal_position
    ) AS column_description
FROM information_schema.columns c
WHERE c.table_schema = 'meta'
  AND c.table_name IN (
      'acquisition',
      'content_object',
      'dataset_version',
      'acquisition_dataset'
  )
ORDER BY
    c.table_name,
    c.ordinal_position;


-- ============================================================
-- 2. CONTRAINTES
-- ============================================================

SELECT
    t.relname AS table_name,
    con.conname AS constraint_name,
    CASE con.contype
        WHEN 'p' THEN 'PRIMARY KEY'
        WHEN 'f' THEN 'FOREIGN KEY'
        WHEN 'u' THEN 'UNIQUE'
        WHEN 'c' THEN 'CHECK'
        WHEN 'x' THEN 'EXCLUSION'
        ELSE con.contype::text
    END AS constraint_type,
    pg_get_constraintdef(con.oid, true) AS definition,
    con.convalidated AS is_validated
FROM pg_constraint con
JOIN pg_class t
    ON t.oid = con.conrelid
JOIN pg_namespace n
    ON n.oid = t.relnamespace
WHERE n.nspname = 'meta'
  AND t.relname IN (
      'acquisition',
      'content_object',
      'dataset_version',
      'acquisition_dataset'
  )
ORDER BY
    t.relname,
    con.contype,
    con.conname;


-- ============================================================
-- 3. INDEX
-- ============================================================

SELECT
    tablename AS table_name,
    indexname AS index_name,
    indexdef AS index_definition
FROM pg_indexes
WHERE schemaname = 'meta'
  AND tablename IN (
      'acquisition',
      'content_object',
      'dataset_version',
      'acquisition_dataset'
  )
ORDER BY
    tablename,
    indexname;


-- ============================================================
-- 4. COMMENTAIRES DES TABLES
-- ============================================================

SELECT
    t.relname AS table_name,
    obj_description(t.oid, 'pg_class') AS table_description
FROM pg_class t
JOIN pg_namespace n
    ON n.oid = t.relnamespace
WHERE n.nspname = 'meta'
  AND t.relkind IN ('r', 'p')
  AND t.relname IN (
      'acquisition',
      'content_object',
      'dataset_version',
      'acquisition_dataset'
  )
ORDER BY t.relname;

-- ============================================================
-- Audit interne des colonnes de meta.dataset_version
-- Identification des éventuelles colonnes supprimées
-- ============================================================

SELECT
    attnum AS position_interne,
    attname AS nom_colonne,
    format_type(atttypid, atttypmod) AS type_colonne,
    attisdropped AS colonne_supprimee
FROM pg_attribute
WHERE attrelid = 'meta.dataset_version'::regclass
  AND attnum > 0
ORDER BY attnum;
