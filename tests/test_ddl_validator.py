
from scripts.ddl.models import (
    DDLModel,
    DomainContext,
    PhysicalObject,
    Column,
    Constraint,
    Index,
    ExternalObject,
    LogicalRelationship,
)
from scripts.ddl.validator import validate_model, validation_report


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
    name="table_a",
    schema="silver",
    domain_name="test",
    source_section="silver",
    source_layer="layer_a",
    logical_name="layer_a",
):
    return PhysicalObject(
        schema=schema,
        name=name,
        logical_name=logical_name,
        object_type="table",
        domain_name=domain_name,
        dataset_id="dataset_test",
        source_section=source_section,
        source_layer=source_layer,
        columns=[
            Column(name="id", data_type="bigint", nullable=False),
            Column(name="label", data_type="text", nullable=True),
        ],
    )


def make_model(objects=None):
    return DDLModel(
        database="ban_geolocalisation",
        storage_type="postgresql",
        domains=[make_domain()],
        objects=objects or [],
    )


def test_valid_minimal_model():
    model = make_model([make_object()])

    result = validate_model(model)

    assert result.errors == []
    assert result.warnings == []


def test_duplicate_physical_object_is_rejected():
    model = make_model([
        make_object(name="table_a"),
        make_object(name="table_a"),
    ])

    result = validate_model(model)

    assert any(
        "Objet physique déclaré 2 fois" in error
        for error in result.errors
    )


def test_missing_column_type_is_rejected():
    obj = make_object()
    obj.columns[0].data_type = ""

    result = validate_model(make_model([obj]))

    assert any(
        "type SQL absent ou invalide" in error
        for error in result.errors
    )


def test_primary_key_with_unknown_column_is_rejected():
    obj = make_object()
    obj.constraints.append(
        Constraint(
            kind="primary_key",
            columns=["unknown_id"],
            name="pk_table_a",
        )
    )

    result = validate_model(make_model([obj]))

    assert any(
        "colonne locale inconnue 'unknown_id'" in error
        for error in result.errors
    )


def test_valid_foreign_key_is_accepted():
    target = make_object(
        name="table_target",
        source_layer="layer_target",
        logical_name="layer_target",
    )
    target.constraints.append(
        Constraint(
            kind="primary_key",
            columns=["id"],
            name="pk_table_target",
        )
    )

    source = make_object(
        name="table_source",
        source_layer="layer_source",
        logical_name="layer_source",
    )
    source.constraints.append(
        Constraint(
            kind="foreign_key",
            columns=["id"],
            references_schema="silver",
            references_table="table_target",
            references_columns=["id"],
            name="fk_source_target",
        )
    )

    result = validate_model(make_model([target, source]))

    assert result.errors == []


def test_foreign_key_to_unknown_target_is_rejected():
    source = make_object()
    source.constraints.append(
        Constraint(
            kind="foreign_key",
            columns=["id"],
            references_schema="silver",
            references_table="missing_table",
            references_columns=["id"],
            name="fk_missing",
        )
    )

    result = validate_model(make_model([source]))

    assert any(
        "cible FK inconnue silver.missing_table" in error
        for error in result.errors
    )


def test_foreign_key_to_declared_external_object_is_warning():
    source = make_object()
    source.constraints.append(
        Constraint(
            kind="foreign_key",
            columns=["id"],
            references_schema="meta",
            references_table="ingestion_execution",
            references_columns=["id"],
            name="fk_execution",
        )
    )

    model = make_model([source])
    model.external_objects.append(
        ExternalObject(
            schema="meta",
            name="ingestion_execution",
            reason="Table technique mutualisée",
        )
    )

    result = validate_model(model)

    assert result.errors == []
    assert any(
        "cible externe meta.ingestion_execution" in warning
        for warning in result.warnings
    )


def test_index_with_unknown_column_is_rejected():
    obj = make_object()
    obj.indexes.append(
        Index(
            columns=["unknown_column"],
            name="idx_invalid",
        )
    )

    result = validate_model(make_model([obj]))

    assert any(
        "colonne inconnue 'unknown_column'" in error
        for error in result.errors
    )


def test_invalid_index_method_is_rejected():
    obj = make_object()
    obj.indexes.append(
        Index(
            columns=["id"],
            name="idx_invalid_method",
            method="invalid",
        )
    )

    result = validate_model(make_model([obj]))

    assert any(
        "méthode non prise en charge" in error
        for error in result.errors
    )


def test_unknown_gold_dependency_is_rejected():
    obj = make_object(
        schema="gold",
        source_section="gold",
        source_layer="gold_layer",
        logical_name="gold_layer",
    )
    obj.depends_on = ["unknown_layer"]

    result = validate_model(make_model([obj]))

    assert any(
        "dépendance Gold inconnue 'unknown_layer'" in error
        for error in result.errors
    )


def test_known_gold_dependency_is_accepted():
    source = make_object(
        name="source_table",
        source_layer="source_layer",
        logical_name="source_layer",
    )
    target = make_object(
        name="gold_table",
        schema="gold",
        source_section="gold",
        source_layer="gold_layer",
        logical_name="gold_layer",
    )
    target.depends_on = ["source_layer"]

    result = validate_model(make_model([source, target]))

    assert result.errors == []


def test_invalid_geometry_srid_is_rejected():
    obj = make_object()
    obj.columns.append(
        Column(
            name="geom",
            data_type="geometry(Point,2154)",
            geometry={
                "geometry_type": "POINT",
                "srid": -1,
                "dimensions": "XY",
                "has_z": False,
                "has_m": False,
            },
        )
    )

    result = validate_model(make_model([obj]))

    assert any(
        "SRID négatif" in error
        for error in result.errors
    )


def test_invalid_geometry_dimensions_are_rejected():
    obj = make_object()
    obj.columns.append(
        Column(
            name="geom",
            data_type="geometry(Point,2154)",
            geometry={
                "geometry_type": "POINT",
                "srid": 2154,
                "dimensions": "XYZM_INVALID",
            },
        )
    )

    result = validate_model(make_model([obj]))

    assert any(
        "dimension géométrique non prise en charge" in error
        for error in result.errors
    )


def test_unknown_logical_relationship_layer_is_rejected():
    model = make_model([make_object()])

    model.logical_relationships.append(
        LogicalRelationship(
            from_layer="unknown_source",
            from_field="id",
            to_layer="layer_a",
            to_field="id",
        )
    )

    result = validate_model(model)

    assert any(
        "couche source inconnue 'unknown_source'" in error
        for error in result.errors
    )


def test_validation_report_contains_counts():
    model = make_model([make_object()])

    validate_model(model)
    report = validation_report(model)

    assert report["valid"] is True
    assert report["objects_count"] == 1
    assert report["objects_by_section"]["silver"] == 1
    assert report["generated_objects"] == 1
    assert report["errors_count"] == 0
