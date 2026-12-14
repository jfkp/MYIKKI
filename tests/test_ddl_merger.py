from copy import deepcopy
from scripts.ddl.models import DDLModel, DomainContext, PhysicalObject, Column
from scripts.ddl.merger import merge_models


def _model(domain='cadastre', dataset='cadastre_etalab', ownership='domain', name='objet'):
    model = DDLModel(database='ban_geolocalisation', storage_type='postgresql')
    model.domains.append(DomainContext(
        domain_name=domain, dataset_id=dataset, dataset_name=dataset,
        database=model.database, storage_type=model.storage_type,
        silver_schema='silver', gold_schema='gold', metadata_schema='meta'))
    model.objects.append(PhysicalObject(
        schema='silver', name=name, logical_name=name, object_type='table',
        domain_name=domain, dataset_id=dataset, ownership=ownership,
        columns=[Column('id', 'bigint', nullable=False)]))
    return model


def test_shared_identical_object_is_merged_once():
    a = _model('cadastre', 'cadastre_etalab', 'shared', 'meta_technique')
    b = _model('bdtopo', 'ign_bdtopo_3_5', 'shared', 'meta_technique')
    merged = merge_models([a, b])
    assert len(merged.objects) == 1
    assert not merged.errors


def test_shared_divergence_is_blocking():
    a = _model('cadastre', 'cadastre_etalab', 'shared', 'meta_technique')
    b = _model('bdtopo', 'ign_bdtopo_3_5', 'shared', 'meta_technique')
    b.objects[0].columns[0].data_type = 'varchar'
    merged = merge_models([a, b])
    assert any('Définitions divergentes' in error for error in merged.errors)


def test_domain_owned_physical_collision_is_blocking():
    a = _model('cadastre', 'cadastre_etalab', 'domain', 'meme_table')
    b = _model('bdtopo', 'ign_bdtopo_3_5', 'domain', 'meme_table')
    merged = merge_models([a, b])
    assert any('Collision d\'objets domain-owned' in error for error in merged.errors)


def test_domain_owned_objects_with_distinct_names_are_preserved():
    a = _model('cadastre', 'cadastre_etalab', 'domain', 'cad_parcelle')
    b = _model('bdtopo', 'ign_bdtopo_3_5', 'domain', 'topo_batiment')
    merged = merge_models([a, b])
    assert len(merged.objects) == 2
    assert not merged.errors


def test_same_domain_exact_duplicate_is_deduplicated():
    a = _model()
    b = deepcopy(a)
    merged = merge_models([a, b])
    assert len(merged.objects) == 1
    assert not merged.errors
