# Diagnostic des références BD TOPO non résolues

- Date UTC : 2026-12-14T05:43:50.993245+00:00
- Couches parcourues : 56
- Recherche exacte des identifiants dans toutes les colonnes `cleabs` des couches du GeoPackage D034.
- `NOT_FOUND_IN_D034_GPKG` ne signifie pas automatiquement hors département : une référence externe doit être vérifiée avec une livraison couvrant son territoire.

| Couche.champ | Occurrences | Identifiants distincts | Trouvées dans autre couche | Absentes de D034 | Préfixes dominants |
|---|---:|---:|---:|---:|---|
| `arrondissement.liens_vers_autorite_administrative` | 6 | 6 | 0 | 6 | SURFACTI:6 |
| `bassin_versant_topographique.liens_vers_cours_d_eau_principal` | 4 | 4 | 0 | 4 | COURDEAU:4 |
| `batiment_rnb_lien_bdtopo.liens_vers_batiment` | 6 | 6 | 0 | 6 | BATIMENT:6 |
| `collectivite_territoriale.liens_vers_autorite_administrative` | 4 | 4 | 0 | 4 | SURFACTI:4 |
| `commune.lien_vers_chef_lieu` | 40 | 40 | 0 | 40 | PAIHABIT:40 |
| `commune.liens_vers_autorite_administrative` | 46 | 46 | 0 | 46 | SURFACTI:46 |
| `departement.liens_vers_autorite_administrative` | 4 | 4 | 0 | 4 | SURFACTI:4 |
| `epci.liens_vers_autorite_administrative` | 11 | 11 | 0 | 11 | SURFACTI:11 |
| `lien_adresse_vers_bdtopo.lien_vers_objet_support` | 39 | 18 | 0 | 39 | TRONROUT:29 | PAIHABIT:8 | PAIOROGR:1 | EQ_RESEA:1 |
| `point_de_repere.lien_vers_route_nommee` | 449 | 3 | 0 | 449 | ROUTNOMM:449 |
| `region.liens_vers_autorite_administrative` | 1 | 1 | 0 | 1 | SURFACTI:1 |
| `section_de_points_de_repere.lien_vers_route_nommee` | 27 | 2 | 0 | 27 | ROUTNOMM:27 |
| `troncon_de_voie_ferree.liens_vers_voie_ferree_nommee` | 867 | 15 | 0 | 867 | VOIEFERR:867 |
| `troncon_hydrographique.lien_vers_noeud_hydrographique_fin` | 246 | 213 | 0 | 246 | NOEUDHYD:246 |
| `troncon_hydrographique.lien_vers_noeud_hydrographique_ini` | 217 | 214 | 0 | 217 | NOEUDHYD:217 |
| `voie_nommee.liens_vers_supports` | 1221 | 1221 | 0 | 1221 | TRONROUT:1221 |

## Interprétation

- `FOUND_IN_OTHER_LAYER` : l’identifiant existe dans le GeoPackage mais dans une classe différente de la cible déclarée ; vérifier le mapping IGN.
- `NOT_FOUND_IN_D034_GPKG` : l’identifiant est absent de toutes les couches indexées ; il peut être hors périmètre, absent de la livraison ou erroné. Le GeoPackage départemental seul ne permet pas de trancher.
- `FOUND_IN_EXPECTED_TARGET` : l’identifiant est présent dans une cible attendue ; si le premier rapport le signalait non résolu, vérifier les différences de normalisation ou de traitement.

## Détail des identifiants

Le CSV `bdtopo_unresolved_diagnostic_D034_identifiants.csv` contient les identifiants distincts, leur nombre d’occurrences, leur préfixe, les couches où ils sont retrouvés et quelques FID sources.
