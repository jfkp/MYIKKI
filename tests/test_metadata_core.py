from pathlib import Path

from scripts.ddl.contracts.loader import load_metadata_core, load_bundle
from scripts.ddl.normalizer import normalize_metadata_core, normalize_bundle
from scripts.ddl.merger import merge_models
from scripts.ddl.validator import validate_model, validation_report
from scripts.ddl.dependency_resolver import resolve_dependencies


def test_metadata_core_loads_ten_shared_managed_tables():
    path = Path("config/metadata-core.yaml")
    model = normalize_metadata_core(load_metadata_core(path), str(path))
    assert model.contract_kind == "metadata_core"
    assert model.domains == []
    assert len(model.objects) == 10
    assert any(
    obj.schema == "meta"
    and obj.name == "gold_snapshot_quality_check"
    for obj in model.objects
)
    assert all(o.schema == "meta" and o.ownership == "shared" for o in model.objects)
    assert all(o.lifecycle == "managed" and o.generate_ddl for o in model.objects)
    validate_model(model)
    assert validation_report(model)["valid"]


def test_metadata_core_resolves_domain_metadata_dependencies():
    metadata = normalize_metadata_core(load_metadata_core("config/metadata-core.yaml"))
    cadastre = normalize_bundle(load_bundle(
        "config/cadastre/dataset.yaml", "config/cadastre/ingestion.yaml"
    ))
    merged = merge_models([metadata, cadastre])
    assert not merged.errors
    assert ("meta", "ingestion_execution") in merged.object_index()
    assert not any((e.schema, e.name) == ("meta", "ingestion_execution")
                   for e in merged.external_objects)
    validate_model(merged)
    report = resolve_dependencies(merged)
    assert report["valid"], report["errors"]
    assert report["external_foreign_keys_unverified"] == 0


def test_metadata_core_and_two_domains_merge_without_metadata_duplicates():
    metadata = normalize_metadata_core(load_metadata_core("config/metadata-core.yaml"))
    cadastre = normalize_bundle(load_bundle(
        "config/cadastre/dataset.yaml", "config/cadastre/ingestion.yaml"
    ))
    bdtopo = normalize_bundle(load_bundle(
        "config/bdtopo/dataset.yaml", "config/bdtopo/ingestion.yaml"
    ))
    merged = merge_models([metadata, cadastre, bdtopo])
    assert not merged.errors
    assert len([o for o in merged.objects if o.schema == "meta"]) == 10
    assert len({(o.schema, o.name) for o in merged.objects}) == len(merged.objects)
    validate_model(merged)
    assert resolve_dependencies(merged)["valid"]
