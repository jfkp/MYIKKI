
import pytest

from scripts.gold.models import (
    ContractConfig,
    DomainConfig,
    GoldConfig,
    GoldObjectConfig,
    PublicationConfig,
    QualityConfig,
    SourcesConfig,
    StorageConfig,
    TransformationConfig,
)
from scripts.gold.quality.models import QualitySeverity
from scripts.gold.quality.resolver import (
    QualityConfigError,
    resolve_rules_for_object,
)


@pytest.fixture
def gold_config_factory():
    """Build isolated Gold configurations for resolver tests."""

    def build(
        global_checks=(),
        local_checks=(),
        parcelles_enabled=True,
        communes_enabled=True,
    ):
        objects = {
            "parcelles": GoldObjectConfig(
                name="parcelles",
                enabled=parcelles_enabled,
                required=True,
                target={
                    "schema": "gold",
                    "table": "parcelle",
                },
                columns={
                    "id": {"type": "VARCHAR"},
                    "snapshot_id": {"type": "UUID"},
                    "commune": {"type": "VARCHAR"},
                    "geom": {"type": "geometry(MultiPolygon,4326)"},
                },
                quality={
                    "checks": list(local_checks),
                },
            ),
            "communes": GoldObjectConfig(
                name="communes",
                enabled=communes_enabled,
                required=True,
                target={
                    "schema": "gold",
                    "table": "commune",
                },
                columns={
                    "code_insee": {"type": "VARCHAR"},
                    "snapshot_id": {"type": "UUID"},
                },
            ),
        }

        return GoldConfig(
            contract=ContractConfig(
                name="gold",
                version="2.0",
                source_contract_version="2.0",
            ),
            domain=DomainConfig(
                name="test_domain",
                publication_name="test_publication",
                scope={"type": "department"},
            ),
            storage=StorageConfig(
                schemas={
                    "silver": "silver",
                    "gold": "gold",
                    "metadata": "meta",
                }
            ),
            sources=SourcesConfig(
                provider="acquisition_dataset",
            ),
            objects=objects,
            transformations=TransformationConfig(),
            quality=QualityConfig(
                checks=tuple(global_checks),
            ),
            publication=PublicationConfig(),
        )

    return build


def test_resolve_global_rule(gold_config_factory):
    config = gold_config_factory(
        global_checks=[
            {
                "name": "parcelles_id_not_null",
                "object": "parcelles",
                "type": "not_null",
                "columns": ["id"],
                "severity": "ERROR",
            }
        ]
    )

    rules = resolve_rules_for_object(config, "parcelles")

    assert len(rules) == 1
    assert rules[0].name == "parcelles_id_not_null"
    assert rules[0].object_name == "parcelles"
    assert rules[0].check_type == "not_null"
    assert rules[0].columns == ("id",)
    assert rules[0].severity == QualitySeverity.ERROR


def test_resolve_local_rule_without_object(gold_config_factory):
    config = gold_config_factory(
        local_checks=[
            {
                "name": "geom_valid",
                "type": "geometry_valid",
                "column": "geom",
                "severity": "ERROR",
            }
        ]
    )

    rules = resolve_rules_for_object(config, "parcelles")

    assert len(rules) == 1
    assert rules[0].object_name == "parcelles"
    assert rules[0].column == "geom"


def test_global_and_local_rules_are_merged(gold_config_factory):
    config = gold_config_factory(
        global_checks=[
            {
                "name": "id_not_null",
                "object": "parcelles",
                "type": "not_null",
                "columns": ["id"],
                "severity": "ERROR",
            }
        ],
        local_checks=[
            {
                "name": "geom_valid",
                "type": "geometry_valid",
                "column": "geom",
                "severity": "WARNING",
            }
        ],
    )

    rules = resolve_rules_for_object(config, "parcelles")

    assert [rule.name for rule in rules] == [
        "id_not_null",
        "geom_valid",
    ]


def test_disabled_rule_is_not_returned(gold_config_factory):
    config = gold_config_factory(
        global_checks=[
            {
                "name": "id_not_null",
                "object": "parcelles",
                "type": "not_null",
                "columns": ["id"],
                "severity": "ERROR",
                "enabled": False,
            }
        ]
    )

    rules = resolve_rules_for_object(config, "parcelles")

    assert rules == ()


def test_disabled_rule_configuration_is_still_validated(
    gold_config_factory,
):
    config = gold_config_factory(
        global_checks=[
            {
                "name": "invalid_rule",
                "object": "parcelles",
                "type": "not_null",
                "columns": ["unknown_column"],
                "severity": "ERROR",
                "enabled": False,
            }
        ]
    )

    with pytest.raises(QualityConfigError, match="unknown_column"):
        resolve_rules_for_object(config, "parcelles")


def test_disabled_object_has_no_quality_rules(gold_config_factory):
    config = gold_config_factory(
        global_checks=[
            {
                "name": "id_not_null",
                "object": "parcelles",
                "type": "not_null",
                "columns": ["id"],
                "severity": "ERROR",
            }
        ],
        parcelles_enabled=False,
    )

    assert resolve_rules_for_object(config, "parcelles") == ()


def test_duplicate_global_and_local_rule_names_are_rejected(
    gold_config_factory,
):
    config = gold_config_factory(
        global_checks=[
            {
                "name": "same_rule",
                "object": "parcelles",
                "type": "not_null",
                "columns": ["id"],
                "severity": "ERROR",
            }
        ],
        local_checks=[
            {
                "name": "same_rule",
                "type": "geometry_valid",
                "column": "geom",
                "severity": "ERROR",
            }
        ],
    )

    with pytest.raises(QualityConfigError, match="dupliqué"):
        resolve_rules_for_object(config, "parcelles")


def test_unknown_gold_column_is_rejected(gold_config_factory):
    config = gold_config_factory(
        global_checks=[
            {
                "name": "invalid_column",
                "object": "parcelles",
                "type": "not_null",
                "columns": ["unknown_column"],
                "severity": "ERROR",
            }
        ]
    )

    with pytest.raises(QualityConfigError, match="unknown_column"):
        resolve_rules_for_object(config, "parcelles")


def test_unsupported_check_type_is_rejected(gold_config_factory):
    config = gold_config_factory(
        global_checks=[
            {
                "name": "unsupported",
                "object": "parcelles",
                "type": "custom_check",
                "severity": "ERROR",
            }
        ]
    )

    with pytest.raises(QualityConfigError, match="Types supportés"):
        resolve_rules_for_object(config, "parcelles")


def test_unknown_global_target_object_is_rejected(gold_config_factory):
    config = gold_config_factory(
        global_checks=[
            {
                "name": "unknown_target",
                "object": "inconnu",
                "type": "not_null",
                "columns": ["id"],
                "severity": "ERROR",
            }
        ]
    )

    with pytest.raises(QualityConfigError, match="objet Gold inconnu"):
        resolve_rules_for_object(config, "parcelles")


def test_foreign_key_reference_is_resolved(gold_config_factory):
    config = gold_config_factory(
        global_checks=[
            {
                "name": "commune_exists",
                "object": "parcelles",
                "type": "foreign_key",
                "columns": ["commune"],
                "references": {
                    "object": "communes",
                    "columns": ["code_insee"],
                },
                "severity": "ERROR",
            }
        ]
    )

    rules = resolve_rules_for_object(config, "parcelles")

    assert len(rules) == 1
    assert rules[0].parameters["references"] == {
        "object": "communes",
        "columns": ("code_insee",),
    }


def test_unknown_foreign_key_object_is_rejected(gold_config_factory):
    config = gold_config_factory(
        global_checks=[
            {
                "name": "invalid_reference",
                "object": "parcelles",
                "type": "foreign_key",
                "columns": ["commune"],
                "references": {
                    "object": "inconnu",
                    "columns": ["code"],
                },
                "severity": "ERROR",
            }
        ]
    )

    with pytest.raises(QualityConfigError, match="objet Gold inconnu"):
        resolve_rules_for_object(config, "parcelles")


def test_unknown_foreign_key_column_is_rejected(gold_config_factory):
    config = gold_config_factory(
        global_checks=[
            {
                "name": "invalid_reference",
                "object": "parcelles",
                "type": "foreign_key",
                "columns": ["commune"],
                "references": {
                    "object": "communes",
                    "columns": ["unknown_column"],
                },
                "severity": "ERROR",
            }
        ]
    )

    with pytest.raises(QualityConfigError, match="unknown_column"):
        resolve_rules_for_object(config, "parcelles")


def test_row_count_parameters_are_normalized(gold_config_factory):
    config = gold_config_factory(
        global_checks=[
            {
                "name": "minimum_rows",
                "object": "parcelles",
                "type": "row_count",
                "min_rows": 100,
                "max_rows": 200,
                "severity": "WARNING",
            }
        ]
    )

    rules = resolve_rules_for_object(config, "parcelles")

    assert rules[0].parameters == {
        "min_rows": 100,
        "max_rows": 200,
    }


def test_invalid_row_count_range_is_rejected(gold_config_factory):
    config = gold_config_factory(
        global_checks=[
            {
                "name": "invalid_range",
                "object": "parcelles",
                "type": "row_count",
                "min_rows": 200,
                "max_rows": 100,
                "severity": "ERROR",
            }
        ]
    )

    with pytest.raises(QualityConfigError, match="supérieur"):
        resolve_rules_for_object(config, "parcelles")


def test_geometry_srid_is_normalized(gold_config_factory):
    config = gold_config_factory(
        global_checks=[
            {
                "name": "geom_srid",
                "object": "parcelles",
                "type": "geometry_srid",
                "column": "geom",
                "srid": 4326,
                "severity": "ERROR",
            }
        ]
    )

    rules = resolve_rules_for_object(config, "parcelles")

    assert rules[0].parameters["srid"] == 4326


def test_invalid_geometry_srid_is_rejected(gold_config_factory):
    config = gold_config_factory(
        global_checks=[
            {
                "name": "geom_srid",
                "object": "parcelles",
                "type": "geometry_srid",
                "column": "geom",
                "srid": -1,
                "severity": "ERROR",
            }
        ]
    )

    with pytest.raises(QualityConfigError, match="négatif"):
        resolve_rules_for_object(config, "parcelles")


def test_same_rule_name_is_allowed_for_different_objects(
    gold_config_factory,
):
    config = gold_config_factory(
        global_checks=[
            {
                "name": "id_not_null",
                "object": "parcelles",
                "type": "not_null",
                "columns": ["id"],
                "severity": "ERROR",
            },
            {
                "name": "id_not_null",
                "object": "communes",
                "type": "not_null",
                "columns": ["code_insee"],
                "severity": "ERROR",
            },
        ]
    )

    parcelles_rules = resolve_rules_for_object(config, "parcelles")
    communes_rules = resolve_rules_for_object(config, "communes")

    assert len(parcelles_rules) == 1
    assert len(communes_rules) == 1
    assert parcelles_rules[0].name == communes_rules[0].name
