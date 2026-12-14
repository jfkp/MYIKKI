"""Inspecte les contrats V2 et produit le modèle intermédiaire JSON, sans SQL."""
import argparse, json
from pathlib import Path
from dataclasses import asdict
from . import load_bundle, normalize_bundle, merge_models

def main(argv=None):
    p=argparse.ArgumentParser(description='Construit le modèle intermédiaire DDL V2 sans exécuter ni générer de SQL.')
    p.add_argument('--bundle',nargs=2,action='append',metavar=('DATASET_YAML','INGESTION_YAML'),required=True)
    p.add_argument('--output',required=True)
    a=p.parse_args(argv)
    models=[normalize_bundle(load_bundle(ds,ing)) for ds,ing in a.bundle]
    model=merge_models(models) if len(models)>1 else models[0]
    report={'valid':not model.errors,'database':model.database,'storage_type':model.storage_type,
      'domains':[asdict(x) for x in model.domains],
      'objects_total':len(model.objects),'objects_by_domain':{},
      'objects_by_schema':{},'gold_total':sum(x.source_section=='gold' for x in model.objects),
      'gold_enabled':sum(x.source_section=='gold' and x.enabled for x in model.objects),
      'gold_disabled':sum(x.source_section=='gold' and not x.enabled for x in model.objects),
      'external_objects':[asdict(x) for x in model.external_objects],
      'logical_relationships_total':len(model.logical_relationships),'errors':model.errors,'warnings':model.warnings,
      'policies':model.policies,'model':model.to_dict()}
    for o in model.objects:
      report['objects_by_domain'][o.domain_name]=report['objects_by_domain'].get(o.domain_name,0)+1
      report['objects_by_schema'][o.schema]=report['objects_by_schema'].get(o.schema,0)+1
    Path(a.output).parent.mkdir(parents=True,exist_ok=True)
    Path(a.output).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='model'},ensure_ascii=False,indent=2))
    if model.errors: raise SystemExit(2)
if __name__=='__main__': main()
