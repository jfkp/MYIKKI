from pathlib import Path

from scripts.ddl.models import (
    DDLModel, DomainContext, PhysicalObject, Column, Sequence,
)
from scripts.ddl.normalizer import _application_security
from scripts.ddl.database_generator import (
    generate_sql_files,
    _column_sql,
)


def make_model():
    domain = DomainContext(
        domain_name="test", dataset_id="test_dataset", dataset_name="Test",
        database="ban_geolocalisation", storage_type="postgresql",
        silver_schema="silver", gold_schema="gold", metadata_schema="meta",
    )
    obj = PhysicalObject(
        schema="silver", name="sample", logical_name="sample",
        object_type="table", domain_name="test", dataset_id="test_dataset",
        columns=[Column(name="id", data_type="bigint", nullable=False)],
    )
    model = DDLModel(database="ban_geolocalisation", storage_type="postgresql")
    model.domains.append(domain)
    model.objects.append(obj)
    model.sequences.append(
        Sequence(schema="silver", name="sample_id_seq", definition={"start": 1})
    )
    model.security = _application_security(model.domains)
    return model


def test_security_grants_include_silver_meta_and_gold(tmp_path: Path):
    generate_sql_files(make_model(), tmp_path)
    sql = (tmp_path / "09_security.sql").read_text(encoding="utf-8")

    for schema in ("silver", "meta", "gold"):
        assert f'GRANT USAGE ON SCHEMA "{schema}" TO "ban_app";' in sql
        assert (
            f'GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES '
            f'IN SCHEMA "{schema}" TO "ban_app";'
        ) in sql
        assert (
            f'GRANT USAGE, SELECT ON ALL SEQUENCES '
            f'IN SCHEMA "{schema}" TO "ban_app";'
        ) in sql

    active_sql = "\n".join(
        line for line in sql.splitlines()
        if not line.strip().startswith("--")
    ).upper()

    assert "CREATE ROLE" not in active_sql
    assert "ALTER ROLE" not in active_sql
    assert "TRUNCATE" not in active_sql


def test_owner_comments_and_default_privileges_are_active(tmp_path: Path):
    generate_sql_files(make_model(), tmp_path)

    schema_sql = (tmp_path / "01_schemas.sql").read_text(encoding="utf-8")
    table_sql = (tmp_path / "03_tables.sql").read_text(encoding="utf-8")
    sequence_sql = (tmp_path / "02_sequences.sql").read_text(encoding="utf-8")
    security_sql = (tmp_path / "09_security.sql").read_text(encoding="utf-8")

    # Les changements de propriétaire restent commentés.
    assert 'CREATE SCHEMA IF NOT EXISTS "silver";' in schema_sql
    assert '-- ALTER SCHEMA "silver" OWNER TO "ban_owner";' in schema_sql
    assert '-- ALTER TABLE "silver"."sample" OWNER TO "ban_owner";' in table_sql
    assert '-- ALTER SEQUENCE "silver"."sample_id_seq" OWNER TO "ban_owner";' in sequence_sql

    # Les privilèges par défaut sont actifs sur les trois schémas.
    for schema in ("silver", "meta", "gold"):
        assert (
            f'ALTER DEFAULT PRIVILEGES FOR ROLE "ban_owner" '
            f'IN SCHEMA "{schema}" GRANT SELECT, INSERT, UPDATE, DELETE '
            f'ON TABLES TO "ban_app";'
        ) in security_sql

        assert (
            f'ALTER DEFAULT PRIVILEGES FOR ROLE "ban_owner" '
            f'IN SCHEMA "{schema}" GRANT USAGE, SELECT '
            f'ON SEQUENCES TO "ban_app";'
        ) in security_sql

    # Six commandes actives : deux par schéma.
    active_default_privileges = [
        line.strip()
        for line in security_sql.splitlines()
        if line.strip().startswith("ALTER DEFAULT PRIVILEGES")
    ]

    assert len(active_default_privileges) == 6

    # Aucune commande ALTER DEFAULT PRIVILEGES ne doit être commentée.
    assert "-- ALTER DEFAULT PRIVILEGES" not in security_sql


def test_normalized_security_model_includes_gold():
    model = make_model()
    profile = model.security.profiles[0]

    assert profile.role == "ban_app"
    assert profile.enabled is True

    schemas = profile.privileges["schemas"]
    assert set(schemas) == {"silver", "meta", "gold"}

    for privileges in schemas.values():
        assert privileges["schema"] == ["USAGE"]
        assert privileges["tables"] == ["SELECT", "INSERT", "UPDATE", "DELETE"]
        assert privileges["sequences"] == ["USAGE", "SELECT"]

def test_idempotent_tables_constraints_foreign_keys_and_indexes(tmp_path: Path):
    from types import SimpleNamespace

    model = make_model()
    source = model.objects[0]
    target = PhysicalObject(
        schema="silver", name="target", logical_name="target",
        object_type="table", domain_name="test", dataset_id="test_dataset",
        columns=[Column(name="id", data_type="bigint", nullable=False)],
    )
    source.constraints = [
        SimpleNamespace(
            name=None, kind="primary_key", columns=["id"],
            expression=None, references_schema=None, references_table=None,
            references_columns=None, on_delete=None, on_update=None,
        ),
        SimpleNamespace(
            name=None, kind="foreign_key", columns=["target_id"],
            expression=None, references_schema="silver",
            references_table="target", references_columns=["id"],
            on_delete="CASCADE", on_update=None,
        ),
    ]
    source.indexes = [
        SimpleNamespace(
            name=None, columns=["id"], method="btree",
            unique=False, order={}, where=None,
        )
    ]
    source.columns.append(Column(name="target_id", data_type="bigint", nullable=True))
    model.objects.append(target)

    generate_sql_files(model, tmp_path)

    tables = (tmp_path / "03_tables.sql").read_text(encoding="utf-8")
    constraints = (tmp_path / "04_constraints.sql").read_text(encoding="utf-8")
    foreign_keys = (tmp_path / "05_foreign_keys_internal.sql").read_text(encoding="utf-8")
    indexes = (tmp_path / "07_indexes.sql").read_text(encoding="utf-8")

    assert 'CREATE TABLE IF NOT EXISTS "silver"."sample" (' in tables
    assert 'DROP CONSTRAINT' not in constraints
    assert 'pg_catalog.pg_constraint' in constraints
    assert 'ADD CONSTRAINT "sample_pkey" PRIMARY KEY ("id");' in constraints
    assert "IF NOT EXISTS" in constraints
    assert constraints.index("BEGIN;") < constraints.index("pg_catalog.pg_constraint")
    assert constraints.rstrip().endswith("COMMIT;")

    assert 'DROP CONSTRAINT' not in foreign_keys
    assert 'pg_catalog.pg_constraint' in foreign_keys
    assert 'ADD CONSTRAINT "sample_target_id_fkey" FOREIGN KEY ("target_id")' in foreign_keys
    assert "ON DELETE CASCADE" in foreign_keys
    assert foreign_keys.rstrip().endswith("COMMIT;")

    assert "DROP INDEX" not in indexes
    assert 'CREATE INDEX IF NOT EXISTS "ix_sample_id_' in indexes
    assert 'ON "silver"."sample"' in indexes
    assert 'INDEX IF NOT EXISTS "silver".' not in indexes
    assert indexes.rstrip().endswith("COMMIT;")

    # Les blocs PL/pgSQL doivent fermer le bloc BEGIN avec END;.
    assert "END;\n$ddl$;" in constraints
    assert "END\n$ddl$;" not in constraints
    assert "END;\n$ddl$;" in foreign_keys
    assert "END\n$ddl$;" not in foreign_keys


def test_constraint_names_are_stable_and_postgresql_length_safe():
    from types import SimpleNamespace
    from scripts.ddl.database_generator import _constraint_name

    obj = SimpleNamespace(schema="silver", name="a_very_long_table_name_" * 3)
    constraint = SimpleNamespace(
        name=None, kind="primary_key", columns=["id"],
        expression=None, references_schema=None, references_table=None,
        references_columns=None,
    )
    first = _constraint_name(obj, constraint)
    second = _constraint_name(obj, constraint)

    assert first == second
    assert len(first.encode("utf-8")) <= 63


def test_identity_modes_are_explicit_and_preserved():
    from types import SimpleNamespace
    from scripts.ddl.database_generator import _column_sql

    always = SimpleNamespace(
        name="id", data_type="bigint", generation="ALWAYS",
        default=None, nullable=False,
    )
    by_default = SimpleNamespace(
        name="id", data_type="bigint", generation="BY DEFAULT",
        default=None, nullable=False,
    )
    legacy = SimpleNamespace(
        name="commune_id", data_type="bigint", generation="identity",
        default=None, nullable=False,
    )

    assert "GENERATED ALWAYS AS IDENTITY" in _column_sql(always)
    assert "GENERATED BY DEFAULT AS IDENTITY" in _column_sql(by_default)
    assert "GENERATED BY DEFAULT AS IDENTITY" in _column_sql(legacy)


def test_generator_never_drops_existing_constraints_or_indexes(tmp_path: Path):
    from types import SimpleNamespace

    model = make_model()
    obj = model.objects[0]
    obj.constraints = [
        SimpleNamespace(name="pk_sample", kind="primary_key", columns=["id"],
                        expression=None, references_schema=None, references_table=None,
                        references_columns=[], on_delete=None, on_update=None),
    ]
    obj.indexes = [
        SimpleNamespace(name="ix_sample_id", columns=["id"], method="btree",
                        unique=False, order={}, where=None),
    ]

    generate_sql_files(model, tmp_path)
    constraints = (tmp_path / "04_constraints.sql").read_text(encoding="utf-8")
    indexes = (tmp_path / "07_indexes.sql").read_text(encoding="utf-8")
    manifest = (tmp_path / "manifest.json").read_text(encoding="utf-8")

    assert "DROP CONSTRAINT" not in constraints
    assert "DROP INDEX" not in indexes
    assert "CREATE INDEX IF NOT EXISTS" in indexes
    assert "existing constraints are preserved" in manifest


def test_legacy_identity_alias_defaults_to_by_default():
    column = Column(name="commune_id", data_type="BIGINT", generation="identity")
    assert "GENERATED BY DEFAULT AS IDENTITY" in _column_sql(column)


def test_index_sql_supports_unique_partial_index_with_unqualified_name(tmp_path: Path):
    from types import SimpleNamespace

    model = make_model()
    obj = model.objects[0]
    obj.indexes = [
        SimpleNamespace(
            name="ux_sample_active",
            columns=["id"],
            method="btree",
            unique=True,
            order={},
            where="is_active = TRUE",
        )
    ]

    generate_sql_files(model, tmp_path)
    indexes = (tmp_path / "07_indexes.sql").read_text(encoding="utf-8")

    assert (
        'CREATE UNIQUE INDEX IF NOT EXISTS "ux_sample_active" '
        'ON "silver"."sample" USING btree ("id") WHERE is_active = TRUE;'
    ) in indexes
    assert 'INDEX IF NOT EXISTS "silver"."ux_sample_active"' not in indexes
