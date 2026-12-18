
import pytest

from scripts.gold.models import GoldObjectConfig
from scripts.gold.objects.dependency import order_gold_objects


def test_v2_order_respects_load_order():
    objects = {
        "b": GoldObjectConfig(name="b", load_order=2),
        "a": GoldObjectConfig(name="a", load_order=1),
    }

    result = order_gold_objects(objects)

    assert list(result) == ["a", "b"]


def test_v2_load_order_is_optional():
    objects = {
        "c": GoldObjectConfig(name="c"),
        "a": GoldObjectConfig(name="a"),
        "b": GoldObjectConfig(name="b"),
    }

    result = order_gold_objects(objects)

    assert list(result) == ["a", "b", "c"]


def test_v2_explicit_load_order_precedes_missing_order():
    objects = {
        "c": GoldObjectConfig(name="c"),
        "b": GoldObjectConfig(name="b", load_order=2),
        "a": GoldObjectConfig(name="a", load_order=1),
    }

    result = order_gold_objects(objects)

    assert list(result) == ["a", "b", "c"]


def test_v2_dependencies_take_precedence_over_load_order():
    objects = {
        "a": GoldObjectConfig(
            name="a",
            load_order=1,
            depends_on=("b",),
        ),
        "b": GoldObjectConfig(
            name="b",
            load_order=2,
        ),
    }

    result = order_gold_objects(objects)

    assert list(result) == ["b", "a"]


def test_v2_disabled_dependency_is_rejected():
    active = {
        "a": GoldObjectConfig(
            name="a",
            depends_on=("b",),
        ),
    }

    all_objects = {
        "a": active["a"],
        "b": GoldObjectConfig(
            name="b",
            enabled=False,
        ),
    }

    with pytest.raises(ValueError, match="désactivée"):
        order_gold_objects(active, all_objects)


def test_v2_unknown_dependency_is_rejected():
    objects = {
        "a": GoldObjectConfig(
            name="a",
            depends_on=("unknown",),
        ),
    }

    with pytest.raises(ValueError, match="inconnue"):
        order_gold_objects(objects)


def test_v2_duplicate_load_order_is_rejected():
    objects = {
        "a": GoldObjectConfig(name="a", load_order=1),
        "b": GoldObjectConfig(name="b", load_order=1),
    }

    with pytest.raises(ValueError, match="même load_order"):
        order_gold_objects(objects)


def test_v2_cycle_is_rejected():
    objects = {
        "a": GoldObjectConfig(
            name="a",
            depends_on=("b",),
        ),
        "b": GoldObjectConfig(
            name="b",
            depends_on=("a",),
        ),
    }

    with pytest.raises(ValueError, match="Cycle détecté"):
        order_gold_objects(objects)


def test_v2_duplicate_dependency_is_rejected():
    objects = {
        "a": GoldObjectConfig(
            name="a",
            depends_on=("b", "b"),
        ),
        "b": GoldObjectConfig(name="b"),
    }

    with pytest.raises(ValueError, match="plusieurs fois"):
        order_gold_objects(objects)


def test_v2_boolean_load_order_is_rejected():
    objects = {
        "a": GoldObjectConfig(name="a", load_order=True),
    }

    with pytest.raises(ValueError, match="load_order"):
        order_gold_objects(objects)
