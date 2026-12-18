
import pytest

from scripts.gold.quality.registry import (
    QualityRegistry,
    QualityRegistryError,
)


class FakeHandler:
    def execute(self, *, cursor, rule, config):
        return None


class InvalidHandler:
    pass


@pytest.fixture
def handler():
    return FakeHandler()


def test_register_handler(handler):
    registry = QualityRegistry()

    registry.register("not_null", handler)

    assert registry.supports("not_null")
    assert registry.get_handler("not_null") is handler


def test_get_handler_from_quality_rule(handler):
    from scripts.gold.quality.models import (
        QualityRule,
        QualitySeverity,
    )

    registry = QualityRegistry()
    registry.register("not_null", handler)

    rule = QualityRule(
        name="id_not_null",
        object_name="parcelles",
        check_type="not_null",
        severity=QualitySeverity.ERROR,
    )

    assert registry.get_handler(rule) is handler


def test_duplicate_registration_is_rejected(handler):
    registry = QualityRegistry()
    registry.register("not_null", handler)

    with pytest.raises(QualityRegistryError, match="déjà enregistré"):
        registry.register("not_null", FakeHandler())


def test_explicit_replacement(handler):
    registry = QualityRegistry()
    replacement = FakeHandler()

    registry.register("not_null", handler)
    registry.register("not_null", replacement, replace=True)

    assert registry.get_handler("not_null") is replacement


def test_unknown_handler_is_rejected():
    registry = QualityRegistry()

    with pytest.raises(QualityRegistryError, match="Aucun handler"):
        registry.get_handler("not_null")


def test_empty_check_type_is_rejected(handler):
    registry = QualityRegistry()

    with pytest.raises(QualityRegistryError):
        registry.register("", handler)


def test_invalid_handler_is_rejected():
    registry = QualityRegistry()

    with pytest.raises(QualityRegistryError, match="execute"):
        registry.register("not_null", InvalidHandler())


def test_register_many(handler):
    registry = QualityRegistry()

    unique_handler = FakeHandler()
    row_count_handler = FakeHandler()

    registry.register_many(
        [
            ("not_null", handler),
            ("unique", unique_handler),
            ("row_count", row_count_handler),
        ]
    )

    assert len(registry) == 3
    assert registry.registered_types == (
        "not_null",
        "unique",
        "row_count",
    )


def test_register_many_rejects_duplicate_without_partial_registration(
    handler,
):
    registry = QualityRegistry()
    registry.register("not_null", handler)

    with pytest.raises(QualityRegistryError):
        registry.register_many(
            [
                ("unique", FakeHandler()),
                ("not_null", FakeHandler()),
            ]
        )

    assert registry.registered_types == ("not_null",)


def test_register_many_rejects_duplicate_types_in_batch():
    registry = QualityRegistry()

    with pytest.raises(QualityRegistryError, match="plusieurs fois"):
        registry.register_many(
            [
                ("unique", FakeHandler()),
                ("unique", FakeHandler()),
            ]
        )

    assert len(registry) == 0


def test_registered_types_preserve_registration_order():
    registry = QualityRegistry()

    registry.register("unique", FakeHandler())
    registry.register("not_null", FakeHandler())
    registry.register("row_count", FakeHandler())

    assert registry.registered_types == (
        "unique",
        "not_null",
        "row_count",
    )


def test_registry_constructor(handler):
    registry = QualityRegistry(
        {
            "not_null": handler,
            "unique": FakeHandler(),
        }
    )

    assert len(registry) == 2
    assert registry.supports("not_null")
    assert registry.supports("unique")


def test_contains_operator(handler):
    registry = QualityRegistry()
    registry.register("not_null", handler)

    assert "not_null" in registry
    assert "unique" not in registry
    assert 123 not in registry
