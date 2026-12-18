
import pytest

from scripts.gold.objects.dependency import order_gold_objects


def test_order_respects_load_order():
    objects = {
        "b": {"load_order": 2},
        "a": {"load_order": 1},
    }

    result = order_gold_objects(objects)

    assert list(result) == ["a", "b"]


def test_order_respects_dependencies():
    objects = {
        "a": {"load_order": 1, "depends_on": ["b"]},
        "b": {"load_order": 2},
    }

    result = order_gold_objects(objects)

    assert list(result) == ["b", "a"]


def test_unknown_dependency():
    objects = {
        "a": {"load_order": 1, "depends_on": ["unknown"]},
    }

    with pytest.raises(ValueError, match="Dépendance inconnue"):
        order_gold_objects(objects)


def test_disabled_dependency():
    active = {
        "a": {"load_order": 1, "depends_on": ["b"]},
    }
    all_objects = {
        "a": active["a"],
        "b": {"load_order": 2, "enabled": False},
    }

    with pytest.raises(ValueError, match="Dépendance désactivée"):
        order_gold_objects(active, all_objects)


def test_duplicate_load_order():
    objects = {
        "a": {"load_order": 1},
        "b": {"load_order": 1},
    }

    with pytest.raises(ValueError, match="même load_order"):
        order_gold_objects(objects)


def test_cycle_detection():
    objects = {
        "a": {"load_order": 1, "depends_on": ["b"]},
        "b": {"load_order": 2, "depends_on": ["a"]},
    }

    with pytest.raises(ValueError, match="Cycle détecté"):
        order_gold_objects(objects)


def test_empty_objects():
    with pytest.raises(ValueError, match="Aucun objet Gold actif"):
        order_gold_objects({})


def test_boolean_load_order_is_rejected():
    objects = {
        "a": {"load_order": True},
    }

    with pytest.raises(ValueError, match="load_order"):
        order_gold_objects(objects)
