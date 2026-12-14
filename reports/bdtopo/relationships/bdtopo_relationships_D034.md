# Rapport de contrôle des références BD TOPO

- Date UTC : 2026-12-14T05:31:37+00:00
- GeoPackage : `data\bronze\bdtopo\objects\sha256\4d\4dd23aa842a261fcd5ca798bea1699c6f3cceda81656e7c8c8445e206052e15b.gpkg`
- Contrat : `config\bdtopo\dataset.yaml`
- Références candidates analysées : **32**
- Occurrences de références résolues : **2003858**
- Occurrences non résolues ou non vérifiables : **3188**

> Contrôle exploratoire en lecture seule. Une référence non résolue ne signifie pas nécessairement une anomalie : la cible peut être hors périmètre, absente de la livraison ou le lien peut nécessiter une interprétation spécifique.

| Couche source | Champ | Cible(s) | Statut | Valeurs | Résolues | Non résolues |
|---|---|---|---|---:|---:|---:|
| `arrondissement` | `liens_vers_autorite_administrative` | `zone_d_activite_ou_d_interet` | UNRESOLVED_REFERENCES_FOUND | 9 | 3 | 6 |
| `bassin_versant_topographique` | `liens_vers_cours_d_eau_principal` | `cours_d_eau` | UNRESOLVED_REFERENCES_FOUND | 90 | 86 | 4 |
| `batiment_rnb_lien_bdtopo` | `liens_vers_batiment` | `batiment` | UNRESOLVED_REFERENCES_FOUND | 972417 | 972411 | 6 |
| `collectivite_territoriale` | `liens_vers_autorite_administrative` | `zone_d_activite_ou_d_interet` | UNRESOLVED_REFERENCES_FOUND | 5 | 1 | 4 |
| `commune` | `lien_vers_chef_lieu` | `zone_d_habitation` | UNRESOLVED_REFERENCES_FOUND | 463 | 423 | 40 |
| `commune` | `liens_vers_autorite_administrative` | `zone_d_activite_ou_d_interet` | UNRESOLVED_REFERENCES_FOUND | 463 | 417 | 46 |
| `commune_associee_ou_deleguee` | `lien_vers_chef_lieu` | `zone_d_habitation` | ALL_REFERENCES_RESOLVED | 4 | 4 | 0 |
| `commune_associee_ou_deleguee` | `liens_vers_autorite_administrative` | `zone_d_activite_ou_d_interet` | ALL_REFERENCES_RESOLVED | 4 | 4 | 0 |
| `departement` | `liens_vers_autorite_administrative` | `zone_d_activite_ou_d_interet` | UNRESOLVED_REFERENCES_FOUND | 5 | 1 | 4 |
| `epci` | `liens_vers_autorite_administrative` | `zone_d_activite_ou_d_interet` | UNRESOLVED_REFERENCES_FOUND | 31 | 20 | 11 |
| `erp` | `liens_vers_batiment` | `batiment` | NO_REFERENCE_VALUES | 0 | 0 | 0 |
| `erp` | `liens_vers_enceinte` | `zone_d_activite_ou_d_interet` | NO_REFERENCE_VALUES | 0 | 0 | 0 |
| `lien_adresse_vers_bdtopo` | `lien_vers_objet_support` | `troncon_de_route`, `zone_d_activite_ou_d_interet`, `zone_d_habitation`, `point_du_reseau`, `lieu_dit_non_habite`, `equipement_de_transport`, `detail_orographique`, `detail_hydrographique` | UNRESOLVED_REFERENCES_FOUND | 528991 | 528952 | 39 |
| `noeud_hydrographique` | `liens_vers_cours_d_eau_amont` | `cours_d_eau` | ALL_REFERENCES_RESOLVED | 24050 | 24050 | 0 |
| `noeud_hydrographique` | `liens_vers_cours_d_eau_aval` | `cours_d_eau` | ALL_REFERENCES_RESOLVED | 23902 | 23902 | 0 |
| `non_communication` | `lien_vers_troncon_entree` | `troncon_de_route` | ALL_REFERENCES_RESOLVED | 396 | 396 | 0 |
| `non_communication` | `liens_vers_troncon_sortie` | `troncon_de_route` | ALL_REFERENCES_RESOLVED | 401 | 401 | 0 |
| `point_de_repere` | `lien_vers_route_nommee` | `route_numerotee_ou_nommee` | UNRESOLVED_REFERENCES_FOUND | 15731 | 15282 | 449 |
| `region` | `liens_vers_autorite_administrative` | `zone_d_activite_ou_d_interet` | UNRESOLVED_REFERENCES_FOUND | 1 | 0 | 1 |
| `section_de_points_de_repere` | `lien_vers_route_nommee` | `route_numerotee_ou_nommee` | UNRESOLVED_REFERENCES_FOUND | 4954 | 4927 | 27 |
| `surface_hydrographique` | `lien_vers_entite_de_transition` | `entite_de_transition` | TARGET_INCOMPLETE | 0 | 0 | 0 |
| `surface_hydrographique` | `liens_vers_cours_d_eau` | `cours_d_eau` | NO_REFERENCE_VALUES | 0 | 0 | 0 |
| `surface_hydrographique` | `liens_vers_plan_d_eau` | `plan_d_eau` | ALL_REFERENCES_RESOLVED | 548 | 548 | 0 |
| `troncon_de_route` | `liens_vers_itineraire_autre` | `itineraire_autre` | ALL_REFERENCES_RESOLVED | 26226 | 26226 | 0 |
| `troncon_de_route` | `liens_vers_route_nommee` | `route_numerotee_ou_nommee` | ALL_REFERENCES_RESOLVED | 61396 | 61396 | 0 |
| `troncon_de_voie_ferree` | `liens_vers_voie_ferree_nommee` | `voie_ferree_nommee` | UNRESOLVED_REFERENCES_FOUND | 880 | 13 | 867 |
| `troncon_hydrographique` | `lien_vers_entite_de_transition` | `entite_de_transition` | TARGET_INCOMPLETE | 0 | 0 | 0 |
| `troncon_hydrographique` | `lien_vers_noeud_hydrographique_fin` | `noeud_hydrographique` | UNRESOLVED_REFERENCES_FOUND | 68987 | 68741 | 246 |
| `troncon_hydrographique` | `lien_vers_noeud_hydrographique_ini` | `noeud_hydrographique` | UNRESOLVED_REFERENCES_FOUND | 68987 | 68770 | 217 |
| `troncon_hydrographique` | `liens_vers_cours_d_eau` | `cours_d_eau` | ALL_REFERENCES_RESOLVED | 24346 | 24346 | 0 |
| `troncon_hydrographique` | `liens_vers_surface_hydrographique` | `surface_hydrographique` | ALL_REFERENCES_RESOLVED | 10097 | 10097 | 0 |
| `voie_nommee` | `liens_vers_supports` | `troncon_de_route` | UNRESOLVED_REFERENCES_FOUND | 173662 | 172441 | 1221 |

## Détails des identifiants non résolus

### arrondissement.liens_vers_autorite_administrative

Échantillon (20 maximum) : `SURFACTI0000000051820734`, `SURFACTI0000000060437984`, `SURFACTI0000000079951911`, `SURFACTI0000000079951934`, `SURFACTI0000000095075115`, `SURFACTI0000000095078067`

### bassin_versant_topographique.liens_vers_cours_d_eau_principal

Échantillon (20 maximum) : `COURDEAU0000002000823837`, `COURDEAU0000002000829907`, `COURDEAU0000002000839647`, `COURDEAU0000002010769229`

### batiment_rnb_lien_bdtopo.liens_vers_batiment

Échantillon (20 maximum) : `BATIMENT0000000207624519`, `BATIMENT0000000225338192`, `BATIMENT0000000351038260`, `BATIMENT0000000351038596`, `BATIMENT0000000351192971`, `BATIMENT0000000351192974`

### collectivite_territoriale.liens_vers_autorite_administrative

Échantillon (20 maximum) : `SURFACTI0000000051820625`, `SURFACTI0000000060437945`, `SURFACTI0000000079951865`, `SURFACTI0000000129504305`

### commune.lien_vers_chef_lieu

Échantillon (20 maximum) : `PAIHABIT0000000051876952`, `PAIHABIT0000000051876965`, `PAIHABIT0000000051878738`, `PAIHABIT0000000051882349`, `PAIHABIT0000000051882598`, `PAIHABIT0000000060514878`, `PAIHABIT0000000060515418`, `PAIHABIT0000000060515978`, `PAIHABIT0000000060516838`, `PAIHABIT0000000060516978`, `PAIHABIT0000000080052736`, `PAIHABIT0000000080053187`, `PAIHABIT0000000080054069`, `PAIHABIT0000000080054794`, `PAIHABIT0000000080054837`, `PAIHABIT0000000080055088`, `PAIHABIT0000000080055113`, `PAIHABIT0000000080055375`, `PAIHABIT0000000080055378`, `PAIHABIT0000000080055386`

### commune.liens_vers_autorite_administrative

Échantillon (20 maximum) : `SURFACTI0000000051820678`, `SURFACTI0000000051820680`, `SURFACTI0000000051820804`, `SURFACTI0000000079951695`, `SURFACTI0000000079951726`, `SURFACTI0000000079951761`, `SURFACTI0000000079951801`, `SURFACTI0000000079951808`, `SURFACTI0000000079951820`, `SURFACTI0000000079951823`, `SURFACTI0000000079951833`, `SURFACTI0000000079951856`, `SURFACTI0000000079951857`, `SURFACTI0000000079951860`, `SURFACTI0000000079951877`, `SURFACTI0000000079951879`, `SURFACTI0000000079951893`, `SURFACTI0000000079951897`, `SURFACTI0000000079951951`, `SURFACTI0000000089807589`

### departement.liens_vers_autorite_administrative

Échantillon (20 maximum) : `SURFACTI0000000051820623`, `SURFACTI0000000060437948`, `SURFACTI0000000079951911`, `SURFACTI0000000095075115`

### epci.liens_vers_autorite_administrative

Échantillon (20 maximum) : `SURFACTI0000000129504395`, `SURFACTI0000000301314404`, `SURFACTI0000000324033078`, `SURFACTI0000000324757138`, `SURFACTI0000000338474036`, `SURFACTI0000000338474039`, `SURFACTI0000002000623536`, `SURFACTI0000002000623546`, `SURFACTI0000002000921629`, `SURFACTI0000002000921632`, `SURFACTI0000002223240591`

### lien_adresse_vers_bdtopo.lien_vers_objet_support

Échantillon (20 maximum) : `EQ_RESEA0000000207179274`, `PAIHABIT0000000051879558`, `PAIHABIT0000000224678894`, `PAIHABIT0000000225493573`, `PAIHABIT0000002216154932`, `PAIOROGR0000000095073350`, `TRONROUT0000000027917906`, `TRONROUT0000000027943907`, `TRONROUT0000000027969532`, `TRONROUT0000000027977790`, `TRONROUT0000000052133541`, `TRONROUT0000000060905796`, `TRONROUT0000000080232169`, `TRONROUT0000000080259480`, `TRONROUT0000000220027307`, `TRONROUT0000000297822878`, `TRONROUT0000002007007050`, `TRONROUT0000002334046627`

- **lien_adresse_vers_bdtopo.lien_vers_objet_support** : Référence polymorphe : correspondance recherchée dans toutes les cibles candidates.
### point_de_repere.lien_vers_route_nommee

Échantillon (20 maximum) : `ROUTNOMM0000000005210265`, `ROUTNOMM0000000080383123`, `ROUTNOMM0000000099572769`

### region.liens_vers_autorite_administrative

Échantillon (20 maximum) : `SURFACTI0000000073017994`

### section_de_points_de_repere.lien_vers_route_nommee

Échantillon (20 maximum) : `ROUTNOMM0000000080383123`, `ROUTNOMM0000000099572769`

- **surface_hydrographique.lien_vers_entite_de_transition** : Au moins une couche cible est absente ou ne possède pas de champ cleabs. Cibles hors livraison GeoPackage : entite_de_transition
### troncon_de_voie_ferree.liens_vers_voie_ferree_nommee

Échantillon (20 maximum) : `VOIEFERR0000002206229050`, `VOIEFERR0000002206229418`, `VOIEFERR0000002206229482`, `VOIEFERR0000002206229550`, `VOIEFERR0000002206229556`, `VOIEFERR0000002206229559`, `VOIEFERR0000002206229574`, `VOIEFERR0000002206229611`, `VOIEFERR0000002206229624`, `VOIEFERR0000002206229639`, `VOIEFERR0000002206229682`, `VOIEFERR0000002206229698`, `VOIEFERR0000002206229707`, `VOIEFERR0000002206229743`, `VOIEFERR0000002206229770`

- **troncon_hydrographique.lien_vers_entite_de_transition** : Au moins une couche cible est absente ou ne possède pas de champ cleabs. Cibles hors livraison GeoPackage : entite_de_transition
### troncon_hydrographique.lien_vers_noeud_hydrographique_fin

Échantillon (20 maximum) : `NOEUDHYD0000002484202080`, `NOEUDHYD0000002484205378`, `NOEUDHYD0000002484214982`, `NOEUDHYD0000002484233747`, `NOEUDHYD0000002484236239`, `NOEUDHYD0000002484241373`, `NOEUDHYD0000002484253314`, `NOEUDHYD0000002484340426`, `NOEUDHYD0000002484366284`, `NOEUDHYD0000002484371848`, `NOEUDHYD0000002484397915`, `NOEUDHYD0000002484402527`, `NOEUDHYD0000002484442466`, `NOEUDHYD0000002484453178`, `NOEUDHYD0000002484455883`, `NOEUDHYD0000002484486675`, `NOEUDHYD0000002484501673`, `NOEUDHYD0000002484522876`, `NOEUDHYD0000002484526301`, `NOEUDHYD0000002484594206`

### troncon_hydrographique.lien_vers_noeud_hydrographique_ini

Échantillon (20 maximum) : `NOEUDHYD0000002484195484`, `NOEUDHYD0000002484238470`, `NOEUDHYD0000002484241373`, `NOEUDHYD0000002484247703`, `NOEUDHYD0000002484287599`, `NOEUDHYD0000002484292241`, `NOEUDHYD0000002484318083`, `NOEUDHYD0000002484336573`, `NOEUDHYD0000002484342859`, `NOEUDHYD0000002484377493`, `NOEUDHYD0000002484381262`, `NOEUDHYD0000002484382770`, `NOEUDHYD0000002484431879`, `NOEUDHYD0000002484443857`, `NOEUDHYD0000002484501882`, `NOEUDHYD0000002484512248`, `NOEUDHYD0000002484519148`, `NOEUDHYD0000002484522876`, `NOEUDHYD0000002484528786`, `NOEUDHYD0000002484545521`

### voie_nommee.liens_vers_supports

Échantillon (20 maximum) : `TRONROUT0000000027849033`, `TRONROUT0000000027852009`, `TRONROUT0000000027852010`, `TRONROUT0000000027852021`, `TRONROUT0000000027854927`, `TRONROUT0000000027854930`, `TRONROUT0000000027854983`, `TRONROUT0000000027854991`, `TRONROUT0000000027854993`, `TRONROUT0000000027855014`, `TRONROUT0000000027855074`, `TRONROUT0000000027855087`, `TRONROUT0000000027858145`, `TRONROUT0000000027858146`, `TRONROUT0000000027858147`, `TRONROUT0000000027858224`, `TRONROUT0000000027858225`, `TRONROUT0000000027858226`, `TRONROUT0000000027858232`, `TRONROUT0000000027858240`

