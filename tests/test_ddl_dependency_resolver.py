
from scripts.ddl.models import (
    DDLModel,
    DomainContext,
    PhysicalObject,
    Column,
    Constraint,
    ExternalObject,
)
from scripts.ddl.dependency_resolver import resolve_dependencies


def make_domain():
    return DomainContext(
        domain_name="test",
        dataset_id="dataset_test",
        dataset_name="Dataset test",
        database="ban_geolocalisation",
        storage_type="postgresql",
        silver_schema="silver",
        gold_schema="gold",
        metadata_schema="meta",
    )


def make_object(
    name,
    columns=None,
    constraints=None,
    enabled=True,
    generate_ddl=True,
):
    return PhysicalObject(
        schema="silver",
        name=name,
        logical_name=name,
        object_type="table",
        domain_name="test",
        dataset_id="dataset_test",
        ownership="domain",
        lifecycle="managed",
        columns=columns or [
            Column(name="id", data_type="bigint", nullable=False),
        ],
        constraints=constraints or [],
        enabled=enabled,
        generate_ddl=generate_ddl,
        source_section="silver",
    )


def make_model(objects=None, external_objects=None):
    return DDLModel(
        database="ban_geolocalisation",
        storage_type="postgresql",
        domains=[make_domain()],
        objects=objects or [],
        external_objects=external_objects or [],
    )


def make_pk():
    return Constraint(
        kind="primary_key",
        name="pk_id",
        columns=["id"],
    )


def make_fk(target, name="fk_target", local_column="id",
            target_column="id"):
    return Constraint(
        kind="foreign_key",
        name=name,
        columns=[local_column],
        references_schema="silver",
        references_table=target,
        references_columns=[target_column],
    )


def test_valid_internal_foreign_key_to_primary_key():
    target = make_object(
        "target",
        constraints=[make_pk()],
    )
    source = make_object(
        "source",
        constraints=[make_fk("target")],
    )

    report = resolve_dependencies(make_model([target, source]))

    assert report["valid"] is True
    assert report["foreign_keys_total"] == 1
    assert report["internal_foreign_keys"] == 1
    assert report["internal_targets_validated_against_pk_or_unique"] == 1
    assert report["creation_order"] == [
        "silver.target",
        "silver.source",
    ]


def test_valid_internal_foreign_key_to_unique_constraint():
    target = make_object(
        "target",
        columns=[
            Column(name="id", data_type="bigint", nullable=False),
            Column(name="code", data_type="text", nullable=False),
        ],
        constraints=[
            Constraint(
                kind="unique",
                name="uq_target_code",
                columns=["code"],
            )
        ],
    )

    source = make_object(
        "source",
        columns=[
            Column(name="id", data_type="bigint", nullable=False),
            Column(name="target_code", data_type="text", nullable=False),
        ],
        constraints=[
            make_fk(
                "target",
                local_column="target_code",
                target_column="code",
            )
        ],
    )

    report = resolve_dependencies(make_model([target, source]))

    assert report["valid"] is True
    assert report["internal_targets_validated_against_pk_or_unique"] == 1


def test_unknown_foreign_key_target_is_rejected():
    source = make_object(
        "source",
        constraints=[make_fk("missing_table")],
    )

    report = resolve_dependencies(make_model([source]))

    assert report["valid"] is False
    assert report["unknown_or_invalid_targets"] == 1
    assert any(
        "cible inconnue silver.missing_table" in error
        for error in report["errors"]
    )


def test_external_foreign_key_target_is_warning():
    source = make_object(
        "source",
        constraints=[make_fk("external_table")],
    )

    external = ExternalObject(
        schema="silver",
        name="external_table",
        object_type="table",
        ownership="shared",
        lifecycle="external",
        reason="Table technique externe",
        referenced_by=["silver.source"],
    )

    report = resolve_dependencies(
        make_model([source], [external])
    )

    assert report["valid"] is True
    assert report["external_foreign_keys"] == 1
    assert report["external_foreign_keys_unverified"] == 1
    assert report["warnings_count"] == 1


def test_missing_local_foreign_key_column_is_rejected():
    source = make_object(
        "source",
        constraints=[
            make_fk(
                "target",
                local_column="missing_column",
            )
        ],
    )
    target = make_object(
        "target",
        constraints=[make_pk()],
    )

    report = resolve_dependencies(
        make_model([source, target])
    )

    assert report["valid"] is False
    assert report["malformed_foreign_keys"] == 1
    assert any(
        "colonne(s) locale(s) inconnue(s)" in error
        for error in report["errors"]
    )


def test_missing_target_column_is_rejected():
    target = make_object(
        "target",
        columns=[
            Column(name="id", data_type="bigint", nullable=False),
        ],
        constraints=[make_pk()],
    )

    source = make_object(
        "source",
        columns=[
            Column(name="id", data_type="bigint", nullable=False),
            Column(name="target_code", data_type="text", nullable=False),
        ],
        constraints=[
            make_fk(
                "target",
                local_column="target_code",
                target_column="unknown_code",
            )
        ],
    )

    report = resolve_dependencies(make_model([target, source]))

    assert report["valid"] is False
    assert report["unknown_or_invalid_targets"] == 1
    assert any(
        "colonnes cible(s) absente(s)" in error
        for error in report["errors"]
    )


def test_foreign_key_to_disabled_object_is_rejected():
    target = make_object(
        "target",
        constraints=[make_pk()],
        enabled=False,
        generate_ddl=False,
    )

    source = make_object(
        "source",
        constraints=[make_fk("target")],
    )

    report = resolve_dependencies(make_model([target, source]))

    assert report["valid"] is False
    assert report["excluded_targets"] == 1
    assert any(
        "cible silver.target déclarée dans le modèle mais exclue"
        in error
        for error in report["errors"]
    )


def test_foreign_key_to_non_generated_object_is_rejected():
    target = make_object(
        "target",
        constraints=[make_pk()],
        enabled=True,
        generate_ddl=False,
    )

    source = make_object(
        "source",
        constraints=[make_fk("target")],
    )

    report = resolve_dependencies(make_model([target, source]))

    assert report["valid"] is False
    assert report["excluded_targets"] == 1


def test_foreign_key_cycle_is_detected():
    object_a = make_object(
        "table_a",
        constraints=[
            make_pk(),
            make_fk("table_b", name="fk_a_b"),
        ],
    )

    object_b = make_object(
        "table_b",
        constraints=[
            make_pk(),
            make_fk("table_a", name="fk_b_a"),
        ],
    )

    report = resolve_dependencies(
        make_model([object_a, object_b])
    )

    assert report["valid"] is True
    assert len(report["cycle_components"]) == 1
    assert set(report["cycle_components"][0]) == {
        "silver.table_a",
        "silver.table_b",
    }
    assert report["creation_order_count"] == 2


def test_dependency_report_contains_execution_phases():
    target = make_object(
        "target",
        constraints=[make_pk()],
    )
    source = make_object(
        "source",
        constraints=[make_fk("target")],
    )

    report = resolve_dependencies(make_model([target, source]))

    assert report["valid"] is True
    assert report["objects_total"] == 2
    assert report["generated_objects_total"] == 2
    assert report["creation_order_count"] == 2
    assert "add_foreign_keys_after_all_tables_exist" in (
        report["execution_phases"]
    )
