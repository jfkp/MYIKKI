from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from scripts.ddl import load_bundle, normalize_bundle, fuse_models

ROOT=Path('/mnt/data')
BD_DS=ROOT/'dataset(3).yaml'; BD_ING=ROOT/'ingestion(20261213-154123).yaml'
CAD_DS=ROOT/'dataset(4).yaml'; CAD_ING=ROOT/'ingestion(20261213-154140).yaml'

def test_bdtopo_contract_maps_all_layers():
    m=normalize_bundle(load_bundle(BD_DS,BD_ING))
    assert len([o for o in m.objects if o.source_section=='silver'])==56
    assert len([o for o in m.objects if o.source_section=='gold'])==56
    building=next(o for o in m.objects if o.domain_name=='bdtopo' and o.logical_name=='batiment' and o.source_section=='silver')
    assert building.source_layer_definition['geometry']['crs']=='EPSG:2154'
    assert building.source_layer_definition['geometry']['dimensions']=='XYZ'
    assert any(c.name=='source_fid' for c in building.columns)

def test_cadastre_contract_maps_all_layers_and_relationships():
    m=normalize_bundle(load_bundle(CAD_DS,CAD_ING))
    assert len(m.objects)==16
    assert len(m.logical_relationships)==3
    assert all(not (c.kind=='foreign_key' and c.references_schema in ('silver','gold'))
               for o in m.objects if o.source_section=='silver' for c in o.constraints)

def test_combined_fusion_and_external_metadata():
    a=normalize_bundle(load_bundle(BD_DS,BD_ING)); b=normalize_bundle(load_bundle(CAD_DS,CAD_ING))
    m=fuse_models([a,b])
    assert len(m.domains)==2
    assert len(m.objects)==128
    assert { (x.schema,x.name) for x in m.external_objects } >= {('meta','ingestion_execution'),('meta','gold_snapshot')}
    assert all(x.lifecycle=='external' for x in m.external_objects)

def test_gold_all_preserved_but_disabled_not_generated():
    m=normalize_bundle(load_bundle(BD_DS,BD_ING))
    gold=[o for o in m.objects if o.source_section=='gold']
    assert len(gold)==56
    assert all(o.generate_ddl == o.enabled for o in gold)
