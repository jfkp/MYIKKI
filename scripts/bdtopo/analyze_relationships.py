#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Contrôle exploratoire des références logiques BD TOPO 3.5 dans un GeoPackage.

- Lecture seule du GeoPackage et du contrat dataset.yaml.
- Ne modifie aucune donnée.
- Compare les valeurs de champs de lien aux cleabs des couches cibles.
- Les champs multiples sont découpés sur "/" conformément aux conventions IGN.
- Les références polymorphes sont recherchées dans toutes les classes candidates.
- Produit CSV, JSON et Markdown.

Dépendance : PyYAML (sqlite3 est fourni avec Python).
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sqlite3
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:
    raise SystemExit("PyYAML manquant. Installer avec : python -m pip install PyYAML")


# Relation documentée : (couche source, champ source) -> couche(s) cible(s).
# Les cibles multiples correspondent à des liens polymorphes documentés ou à confirmer.
# None = champ repéré dans le contrat mais cible non établie dans ce mapping.
RELATION_TARGETS: dict[tuple[str, str], list[str] | None] = {
    ("batiment_rnb_lien_bdtopo", "liens_vers_batiment"): ["batiment"],
    ("lien_adresse_vers_bdtopo", "lien_vers_objet_support"): [
        "troncon_de_route", "zone_d_activite_ou_d_interet", "zone_d_habitation",
        "point_du_reseau", "lieu_dit_non_habite", "equipement_de_transport",
        "detail_orographique", "detail_hydrographique",
    ],
    ("commune", "lien_vers_chef_lieu"): ["zone_d_habitation"],
    ("commune", "liens_vers_autorite_administrative"): ["zone_d_activite_ou_d_interet"],
    ("commune_associee_ou_deleguee", "lien_vers_chef_lieu"): ["zone_d_habitation"],
    ("commune_associee_ou_deleguee", "liens_vers_autorite_administrative"): ["zone_d_activite_ou_d_interet"],
    ("arrondissement", "liens_vers_autorite_administrative"): ["zone_d_activite_ou_d_interet"],
    ("epci", "liens_vers_autorite_administrative"): ["zone_d_activite_ou_d_interet"],
    ("departement", "liens_vers_autorite_administrative"): ["zone_d_activite_ou_d_interet"],
    ("region", "liens_vers_autorite_administrative"): ["zone_d_activite_ou_d_interet"],
    ("collectivite_territoriale", "liens_vers_autorite_administrative"): ["zone_d_activite_ou_d_interet"],
    ("voie_nommee", "liens_vers_supports"): ["troncon_de_route"],
    ("troncon_de_route", "liens_vers_route_nommee"): ["route_numerotee_ou_nommee"],
    ("troncon_de_route", "liens_vers_itineraire_autre"): ["itineraire_autre"],
    ("troncon_hydrographique", "liens_vers_cours_d_eau"): ["cours_d_eau"],
    ("troncon_hydrographique", "lien_vers_noeud_hydrographique_ini"): ["noeud_hydrographique"],
    ("troncon_hydrographique", "lien_vers_noeud_hydrographique_fin"): ["noeud_hydrographique"],
    ("troncon_hydrographique", "liens_vers_surface_hydrographique"): ["surface_hydrographique"],
    ("troncon_hydrographique", "lien_vers_entite_de_transition"): ["entite_de_transition"],
    ("noeud_hydrographique", "liens_vers_cours_d_eau_amont"): ["cours_d_eau"],
    ("noeud_hydrographique", "liens_vers_cours_d_eau_aval"): ["cours_d_eau"],
    ("surface_hydrographique", "liens_vers_plan_d_eau"): ["plan_d_eau"],
    ("surface_hydrographique", "liens_vers_cours_d_eau"): ["cours_d_eau"],
    ("surface_hydrographique", "lien_vers_entite_de_transition"): ["entite_de_transition"],
    ("bassin_versant_topographique", "liens_vers_cours_d_eau_principal"): ["cours_d_eau"],
    ("erp", "liens_vers_batiment"): ["batiment"],
    ("erp", "liens_vers_enceinte"): ["zone_d_activite_ou_d_interet"],
    ("non_communication", "lien_vers_troncon_entree"): ["troncon_de_route"],
    ("non_communication", "liens_vers_troncon_sortie"): ["troncon_de_route"],
    ("point_de_repere", "lien_vers_route_nommee"): ["route_numerotee_ou_nommee"],
    ("section_de_points_de_repere", "lien_vers_route_nommee"): ["route_numerotee_ou_nommee"],
    ("troncon_de_voie_ferree", "liens_vers_voie_ferree_nommee"): ["voie_ferree_nommee"],
}

# Ces attributs sont des métadonnées du lien et non des identifiants à résoudre.
NON_REFERENCE_FIELDS = {
    ("lien_adresse_vers_bdtopo", "type_lien"),
}

def qident(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'

def normalize_id(value: Any) -> str:
    return str(value).strip() if value is not None else ""

def split_references(value: Any) -> list[str]:
    """Les champs IGN multi-références sont concaténés avec '/'."""
    raw = normalize_id(value)
    if not raw:
        return []
    return [part.strip() for part in raw.split("/") if part.strip()]

def table_columns(conn: sqlite3.Connection, table: str) -> set[str]:
    return {row[1] for row in conn.execute(f"PRAGMA table_info({qident(table)})")}

def load_contract(path: Path) -> dict:
    with path.open("r", encoding="utf-8-sig") as stream:
        data = yaml.safe_load(stream)
    layers = data.get("dataset", {}).get("layers", {})
    if not isinstance(layers, dict):
        raise ValueError("Structure inattendue : dataset.layers doit être un dictionnaire.")
    return layers

def get_gpkg_layers(conn: sqlite3.Connection) -> set[str]:
    try:
        return {r[0] for r in conn.execute(
            "SELECT table_name FROM gpkg_contents WHERE data_type IN ('features','attributes')"
        )}
    except sqlite3.Error as exc:
        raise RuntimeError(f"Le fichier ne semble pas être un GeoPackage valide : {exc}")

def load_target_ids(conn: sqlite3.Connection, layer: str, available: set[str]) -> tuple[set[str], str]:
    if layer not in available:
        return set(), "TARGET_LAYER_ABSENT"
    cols = table_columns(conn, layer)
    if "cleabs" not in cols:
        return set(), "TARGET_KEY_CLEABS_ABSENT"
    values = set()
    for (value,) in conn.execute(
        f"SELECT cleabs FROM {qident(layer)} WHERE cleabs IS NOT NULL"
    ):
        item = normalize_id(value)
        if item:
            values.add(item)
    return values, "OK"

def discover_link_fields(contract_layers: dict) -> list[tuple[str, str]]:
    found = []
    for layer, definition in contract_layers.items():
        props = definition.get("properties", {}) or {}
        for field in props:
            key = (layer, field)
            if "lien" in field.lower() and key not in NON_REFERENCE_FIELDS:
                found.append(key)
    return sorted(found)

def analyze_relation(conn, source_layer, field, targets, available_layers):
    result = {
        "source_layer": source_layer,
        "source_field": field,
        "target_layers": targets or [],
        "status": "TO_CONFIRM_TARGET" if targets is None else "PENDING",
        "source_rows": 0,
        "non_null_rows": 0,
        "null_or_empty_rows": 0,
        "reference_tokens": 0,
        "resolved_tokens": 0,
        "unresolved_tokens": 0,
        "resolved_distinct_ids": 0,
        "unresolved_distinct_ids": 0,
        "sample_unresolved_ids": [],
        "target_layer_status": {},
        "notes": [],
    }
    if source_layer not in available_layers:
        result["status"] = "SOURCE_LAYER_ABSENT"
        return result

    source_cols = table_columns(conn, source_layer)
    if field not in source_cols:
        result["status"] = "SOURCE_FIELD_ABSENT"
        return result

    target_sets = {}
    for target in targets or []:
        ids, status = load_target_ids(conn, target, available_layers)
        target_sets[target] = ids
        result["target_layer_status"][target] = status

    unresolved_ids = set()
    resolved_ids = set()
    query = f"SELECT {qident(field)} FROM {qident(source_layer)}"
    for (raw_value,) in conn.execute(query):
        result["source_rows"] += 1
        refs = split_references(raw_value)
        if not refs:
            result["null_or_empty_rows"] += 1
            continue
        result["non_null_rows"] += 1
        for ref in refs:
            result["reference_tokens"] += 1
            if targets is None:
                unresolved_ids.add(ref)
                result["unresolved_tokens"] += 1
                continue
            if any(ref in ids for ids in target_sets.values()):
                resolved_ids.add(ref)
                result["resolved_tokens"] += 1
            else:
                unresolved_ids.add(ref)
                result["unresolved_tokens"] += 1

    result["resolved_distinct_ids"] = len(resolved_ids)
    result["unresolved_distinct_ids"] = len(unresolved_ids)
    result["sample_unresolved_ids"] = sorted(unresolved_ids)[:20]

    if targets is None:
        result["status"] = "TO_CONFIRM_TARGET"
        result["notes"].append("Cible à documenter avant de conclure sur la résolution.")
    elif any(v != "OK" for v in result["target_layer_status"].values()):
        result["status"] = "TARGET_INCOMPLETE"
        result["notes"].append("Au moins une couche cible est absente ou ne possède pas de champ cleabs.")
    elif result["reference_tokens"] == 0:
        result["status"] = "NO_REFERENCE_VALUES"
    elif result["unresolved_tokens"] == 0:
        result["status"] = "ALL_REFERENCES_RESOLVED"
    else:
        result["status"] = "UNRESOLVED_REFERENCES_FOUND"

    if len(targets or []) > 1:
        result["notes"].append("Référence polymorphe : correspondance recherchée dans toutes les cibles candidates.")
    if any(t not in available_layers for t in (targets or [])):
        absent = [t for t in targets if t not in available_layers]
        result["notes"].append("Cibles hors livraison GeoPackage : " + ", ".join(absent))
    return result

def write_csv(path: Path, results: list[dict]):
    fields = [
        "source_layer", "source_field", "target_layers", "status",
        "source_rows", "non_null_rows", "null_or_empty_rows",
        "reference_tokens", "resolved_tokens", "unresolved_tokens",
        "resolved_distinct_ids", "unresolved_distinct_ids",
        "sample_unresolved_ids", "target_layer_status", "notes",
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, delimiter=";")
        writer.writeheader()
        for row in results:
            writer.writerow({k: json.dumps(row[k], ensure_ascii=False) if isinstance(row[k], (list, dict)) else row[k]
                             for k in fields})

def write_markdown(path: Path, results: list[dict], gpkg: Path, dataset: Path):
    total = len(results)
    resolved = sum(r["resolved_tokens"] for r in results)
    unresolved = sum(r["unresolved_tokens"] for r in results)
    lines = [
        "# Rapport de contrôle des références BD TOPO",
        "",
        f"- Date UTC : {datetime.now(timezone.utc).isoformat(timespec='seconds')}",
        f"- GeoPackage : `{gpkg}`",
        f"- Contrat : `{dataset}`",
        f"- Références candidates analysées : **{total}**",
        f"- Occurrences de références résolues : **{resolved}**",
        f"- Occurrences non résolues ou non vérifiables : **{unresolved}**",
        "",
        "> Contrôle exploratoire en lecture seule. Une référence non résolue ne signifie pas nécessairement une anomalie : la cible peut être hors périmètre, absente de la livraison ou le lien peut nécessiter une interprétation spécifique.",
        "",
        "| Couche source | Champ | Cible(s) | Statut | Valeurs | Résolues | Non résolues |",
        "|---|---|---|---|---:|---:|---:|",
    ]
    for r in results:
        lines.append(
            f"| `{r['source_layer']}` | `{r['source_field']}` | "
            f"{', '.join('`'+x+'`' for x in r['target_layers']) or 'À confirmer'} | "
            f"{r['status']} | {r['reference_tokens']} | {r['resolved_tokens']} | {r['unresolved_tokens']} |"
        )
    lines += ["", "## Détails des identifiants non résolus", ""]
    for r in results:
        if r["sample_unresolved_ids"]:
            lines += [
                f"### {r['source_layer']}.{r['source_field']}",
                "",
                "Échantillon (20 maximum) : " + ", ".join(f"`{x}`" for x in r["sample_unresolved_ids"]),
                "",
            ]
        if r["notes"]:
            lines.append(f"- **{r['source_layer']}.{r['source_field']}** : {' '.join(r['notes'])}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")

def main():
    parser = argparse.ArgumentParser(description="Contrôle des liens logiques BD TOPO dans un GeoPackage.")
    parser.add_argument("--gpkg", required=True, type=Path, help="Chemin du GeoPackage BD TOPO.")
    parser.add_argument("--dataset", required=True, type=Path, help="Chemin du dataset.yaml BD TOPO.")
    parser.add_argument("--output-dir", default=Path("reports/bdtopo/relationships"), type=Path)
    args = parser.parse_args()

    if not args.gpkg.is_file():
        raise SystemExit(f"GeoPackage introuvable : {args.gpkg}")
    if not args.dataset.is_file():
        raise SystemExit(f"Contrat dataset introuvable : {args.dataset}")

    contract_layers = load_contract(args.dataset)
    gpkg_conn = sqlite3.connect(f"file:{args.gpkg.resolve().as_posix()}?mode=ro", uri=True)
    gpkg_conn.execute("PRAGMA query_only = ON")
    available_layers = get_gpkg_layers(gpkg_conn)

    candidates = discover_link_fields(contract_layers)
    unmapped = [key for key in candidates if key not in RELATION_TARGETS]
    mapped_not_in_contract = [key for key in RELATION_TARGETS if key not in candidates]

    results = []
    for source_layer, field in candidates:
        results.append(analyze_relation(
            gpkg_conn, source_layer, field, RELATION_TARGETS.get((source_layer, field)),
            available_layers
        ))

    args.output_dir.mkdir(parents=True, exist_ok=True)
    stem = "bdtopo_relationships_D034"
    (args.output_dir / f"{stem}.json").write_text(
        json.dumps({
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "gpkg": str(args.gpkg.resolve()),
            "dataset": str(args.dataset.resolve()),
            "gpkg_layers_count": len(available_layers),
            "contract_layers_count": len(contract_layers),
            "candidate_fields_count": len(candidates),
            "unmapped_fields": [{"layer": l, "field": f} for l, f in unmapped],
            "mapping_not_found_in_contract": [{"layer": l, "field": f} for l, f in mapped_not_in_contract],
            "results": results,
        }, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )
    write_csv(args.output_dir / f"{stem}.csv", results)
    write_markdown(args.output_dir / f"{stem}.md", results, args.gpkg, args.dataset)
    gpkg_conn.close()

    print("=== Contrôle des références BD TOPO terminé ===")
    print(f"Couches GeoPackage : {len(available_layers)}")
    print(f"Couches contrat : {len(contract_layers)}")
    print(f"Champs candidats : {len(candidates)}")
    print(f"Champs sans cible définie : {len(unmapped)}")
    print(f"Rapports : {args.output_dir.resolve()}")
    if unmapped:
        print("Champs à qualifier manuellement :")
        for layer, field in unmapped:
            print(f"  - {layer}.{field}")
    print("Aucune donnée source n'a été modifiée.")

if __name__ == "__main__":
    main()
