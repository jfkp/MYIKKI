#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Diagnostic approfondi des références BD TOPO non résolues (lecture seule).

À partir du rapport JSON du premier contrôle :
- reconstruit les identifiants non résolus depuis les champs sources ;
- construit un index temporaire des cleabs de toutes les couches du GeoPackage ;
- recherche chaque identifiant dans toutes les couches, pas seulement la cible déclarée ;
- produit des statistiques de préfixes et des échantillons traçables (fid si disponible) ;
- n'écrit jamais dans le GeoPackage ni dans les YAML.

Dépendance : aucune (sqlite3, csv, json sont dans la bibliothèque standard).
"""
from __future__ import annotations
import argparse, csv, json, re, sqlite3
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path


def qi(s: str) -> str:
    return '"' + s.replace('"', '""') + '"'


def split_refs(value):
    if value is None:
        return []
    return [x.strip() for x in str(value).split('/') if x.strip()]


def prefix(value: str) -> str:
    m = re.match(r'^([A-Za-z_]+)', value or '')
    return m.group(1) if m else '(sans_préfixe_alpha)'


def gpkg_layers(conn):
    return [r[0] for r in conn.execute(
        "SELECT table_name FROM gpkg_contents WHERE data_type IN ('features','attributes') ORDER BY table_name"
    )]


def cols(conn, table):
    return {r[1] for r in conn.execute(f'PRAGMA table_info({qi(table)})')}


def create_global_index(conn, layers):
    # La base principale reste ouverte en mode read-only ; la table temporaire est locale à la session.
    conn.execute('CREATE TEMP TABLE all_keys (cleabs TEXT NOT NULL, layer_name TEXT NOT NULL)')
    for i, layer in enumerate(layers, 1):
        if 'cleabs' not in cols(conn, layer):
            continue
        conn.execute(
            f'INSERT INTO all_keys(cleabs, layer_name) '
            f'SELECT CAST(cleabs AS TEXT), ? FROM {qi(layer)} WHERE cleabs IS NOT NULL',
            (layer,)
        )
        if i % 10 == 0:
            print(f'Index temporaire : {i}/{len(layers)} couches parcourues...')
    conn.execute('CREATE INDEX temp.idx_all_keys_cleabs ON all_keys(cleabs)')
    conn.commit()


def read_unresolved_for_relation(conn, source_layer, source_field, targets):
    if source_layer not in set(gpkg_layers(conn)):
        return {}, Counter(), 'SOURCE_LAYER_ABSENT'
    source_cols = cols(conn, source_layer)
    if source_field not in source_cols:
        return {}, Counter(), 'SOURCE_FIELD_ABSENT'
    target_ids = set()
    target_status = {}
    for target in targets or []:
        if target not in set(gpkg_layers(conn)):
            target_status[target] = 'TARGET_LAYER_ABSENT'
            continue
        if 'cleabs' not in cols(conn, target):
            target_status[target] = 'TARGET_KEY_CLEABS_ABSENT'
            continue
        target_status[target] = 'OK'
        target_ids.update(str(r[0]).strip() for r in conn.execute(
            f'SELECT cleabs FROM {qi(target)} WHERE cleabs IS NOT NULL'
        ) if str(r[0]).strip())
    unresolved = Counter()
    sample_source = {}
    has_fid = 'fid' in source_cols
    select_cols = ('fid, ' if has_fid else '') + qi(source_field)
    for row in conn.execute(f'SELECT {select_cols} FROM {qi(source_layer)}'):
        fid, raw = (row[0], row[1]) if has_fid else (None, row[0])
        for ref in split_refs(raw):
            if not targets or not any(st == 'OK' for st in target_status.values()) or ref not in target_ids:
                unresolved[ref] += 1
                sample_source.setdefault(ref, []).append(fid)
    return sample_source, unresolved, json.dumps(target_status, ensure_ascii=False)


def main():
    ap = argparse.ArgumentParser(description='Diagnostic des identifiants BD TOPO non résolus dans toutes les couches du GeoPackage.')
    ap.add_argument('--gpkg', required=True, type=Path)
    ap.add_argument('--report-json', required=True, type=Path, help='JSON produit par analyze_relationships.py')
    ap.add_argument('--output-dir', default=Path('reports/bdtopo/relationships/diagnostic'), type=Path)
    ap.add_argument('--focus', default='troncon_de_voie_ferree.liens_vers_voie_ferree_nommee', help='Relation prioritaire, format couche.champ')
    ap.add_argument('--max-samples', type=int, default=30)
    args = ap.parse_args()
    if not args.gpkg.is_file(): raise SystemExit(f'GeoPackage introuvable : {args.gpkg}')
    if not args.report_json.is_file(): raise SystemExit(f'Rapport JSON introuvable : {args.report_json}')
    report = json.loads(args.report_json.read_text(encoding='utf-8-sig'))
    conn = sqlite3.connect(f'file:{args.gpkg.resolve().as_posix()}?mode=ro', uri=True)
    layers = gpkg_layers(conn)
    print(f'GeoPackage : {len(layers)} couches. Construction de l’index global des cleabs...')
    create_global_index(conn, layers)
    results, details = [], []
    focus_key = args.focus
    for rel in report.get('results', []):
        source, field = rel['source_layer'], rel['source_field']
        if not rel.get('unresolved_tokens'):
            continue
        target_layers = rel.get('target_layers') or []
        sample_source, unresolved, target_status = read_unresolved_for_relation(conn, source, field, target_layers)
        if not unresolved:
            continue
        prefix_counts = Counter()
        class_counts = Counter()
        for ident, occurrences in unresolved.items():
            pfx = prefix(ident)
            prefix_counts[pfx] += occurrences
            matches = [r[0] for r in conn.execute('SELECT DISTINCT layer_name FROM all_keys WHERE cleabs=? ORDER BY layer_name', (ident,))]
            if matches:
                classification = 'FOUND_IN_OTHER_LAYER' if not set(matches).intersection(target_layers) else 'FOUND_IN_EXPECTED_TARGET'
                match_text = '|'.join(matches)
            else:
                classification = 'NOT_FOUND_IN_D034_GPKG'
                match_text = ''
            class_counts[classification] += occurrences
            details.append({
                'source_layer': source, 'source_field': field, 'target_layers': '|'.join(target_layers),
                'identifier': ident, 'source_occurrences': occurrences, 'identifier_prefix': pfx,
                'classification': classification, 'matching_layers': match_text,
                'sample_source_fids': '|'.join(str(x) for x in sample_source.get(ident, [])[:5] if x is not None),
            })
        total = sum(unresolved.values())
        results.append({
            'source_layer': source, 'source_field': field, 'target_layers': '|'.join(target_layers),
            'unresolved_distinct_ids': len(unresolved), 'unresolved_occurrences': total,
            'found_in_other_layer_occurrences': class_counts['FOUND_IN_OTHER_LAYER'],
            'not_found_in_D034_occurrences': class_counts['NOT_FOUND_IN_D034_GPKG'],
            'found_in_expected_target_occurrences': class_counts['FOUND_IN_EXPECTED_TARGET'],
            'top_prefixes': ' | '.join(f'{k}:{v}' for k,v in prefix_counts.most_common(10)),
            'target_status': target_status,
        })
        print(f'{source}.{field}: {total} occurrences non résolues ; {len(unresolved)} identifiants distincts')
    args.output_dir.mkdir(parents=True, exist_ok=True)
    stem = 'bdtopo_unresolved_diagnostic_D034'
    def write_csv(path, rows):
        if not rows: return
        with path.open('w', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter=';'); w.writeheader(); w.writerows(rows)
    write_csv(args.output_dir / f'{stem}_relations.csv', results)
    write_csv(args.output_dir / f'{stem}_identifiants.csv', details)
    payload = {
        'generated_at_utc': datetime.now(timezone.utc).isoformat(), 'gpkg': str(args.gpkg.resolve()),
        'source_report': str(args.report_json.resolve()), 'gpkg_layer_count': len(layers),
        'method': 'Recherche exacte des cleabs dans toutes les couches du GeoPackage D034 ; ne prouve pas l’existence hors périmètre.',
        'focus_relation': focus_key,
        'relations': results,
        'identifiers': details,
    }
    (args.output_dir / f'{stem}.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
    md = ['# Diagnostic des références BD TOPO non résolues', '',
          f'- Date UTC : {payload["generated_at_utc"]}', f'- Couches parcourues : {len(layers)}',
          '- Recherche exacte des identifiants dans toutes les colonnes `cleabs` des couches du GeoPackage D034.',
          '- `NOT_FOUND_IN_D034_GPKG` ne signifie pas automatiquement hors département : une référence externe doit être vérifiée avec une livraison couvrant son territoire.', '',
          '| Couche.champ | Occurrences | Identifiants distincts | Trouvées dans autre couche | Absentes de D034 | Préfixes dominants |',
          '|---|---:|---:|---:|---:|---|']
    for r in results:
        md.append(f"| `{r['source_layer']}.{r['source_field']}` | {r['unresolved_occurrences']} | {r['unresolved_distinct_ids']} | {r['found_in_other_layer_occurrences']} | {r['not_found_in_D034_occurrences']} | {r['top_prefixes']} |")
    md += ['', '## Interprétation', '',
           '- `FOUND_IN_OTHER_LAYER` : l’identifiant existe dans le GeoPackage mais dans une classe différente de la cible déclarée ; vérifier le mapping IGN.',
           '- `NOT_FOUND_IN_D034_GPKG` : l’identifiant est absent de toutes les couches indexées ; il peut être hors périmètre, absent de la livraison ou erroné. Le GeoPackage départemental seul ne permet pas de trancher.',
           '- `FOUND_IN_EXPECTED_TARGET` : l’identifiant est présent dans une cible attendue ; si le premier rapport le signalait non résolu, vérifier les différences de normalisation ou de traitement.', '',
           '## Détail des identifiants', '',
           'Le CSV `bdtopo_unresolved_diagnostic_D034_identifiants.csv` contient les identifiants distincts, leur nombre d’occurrences, leur préfixe, les couches où ils sont retrouvés et quelques FID sources.']
    (args.output_dir / f'{stem}.md').write_text('\n'.join(md)+'\n', encoding='utf-8')
    conn.close()
    print('\n=== Diagnostic terminé ===')
    print(f'Relations diagnostiquées : {len(results)}')
    print(f'Identifiants distincts détaillés : {len(details)}')
    print(f'Rapports : {args.output_dir.resolve()}')
    print('GeoPackage et contrats non modifiés.')

if __name__ == '__main__': main()
