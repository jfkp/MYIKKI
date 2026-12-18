
import pytest

from scripts.gold.objects.object_registry import ObjectRegistry, RegistryError


class DummyLoader:
    pass


class AnotherLoader:
    pass


class DummyTransformation:
    pass


class DummyExtension:
    pass


# ---------------------------------------------------------------------
# Loaders
# ---------------------------------------------------------------------


def test_register_and_get_loader():
    registry = ObjectRegistry()
    loader = DummyLoader

    registry.register_loader("geometry", loader)

    assert registry.get_loader("geometry") is loader
    assert registry.has_loader("geometry")
    assert registry.list_loaders() == ("geometry",)


def test_unknown_loader_raises_registry_error():
    registry = ObjectRegistry()

    with pytest.raises(RegistryError, match="not registered"):
        registry.get_loader("unknown")


def test_duplicate_loader_is_rejected():
    registry = ObjectRegistry()

    registry.register_loader("geometry", DummyLoader)

    with pytest.raises(RegistryError, match="already registered"):
        registry.register_loader("geometry", AnotherLoader)


def test_loader_can_be_replaced_explicitly():
    registry = ObjectRegistry()

    registry.register_loader("geometry", DummyLoader)
    registry.register_loader(
        "geometry",
        AnotherLoader,
        replace=True,
    )

    assert registry.get_loader("geometry") is AnotherLoader


def test_get_loader_for_object_with_attribute():
    class ObjectConfig:
        name = "parcelles"
        loader_type = "geometry"

    registry = ObjectRegistry()
    registry.register_loader("geometry", DummyLoader)

    assert (
        registry.get_loader_for_object(ObjectConfig())
        is DummyLoader
    )


def test_get_loader_for_object_with_mapping():
    registry = ObjectRegistry()
    registry.register_loader("relational", DummyLoader)

    object_config = {
        "name": "communes",
        "loader_type": "relational",
    }

    assert (
        registry.get_loader_for_object(object_config)
        is DummyLoader
    )


def test_object_without_loader_type_is_rejected():
    registry = ObjectRegistry()
    registry.register_loader("geometry", DummyLoader)
    registry.register_loader("relational", AnotherLoader)

    object_config = {
        "name": "bdtopo_object",
    }

    with pytest.raises(
        RegistryError,
        match="no loader_type is declared",
    ):
        registry.get_loader_for_object(object_config)


def test_object_with_empty_loader_type_is_rejected():
    registry = ObjectRegistry()

    object_config = {
        "name": "bdtopo_object",
        "loader_type": " ",
    }

    with pytest.raises(
        RegistryError,
        match="no loader_type is declared",
    ):
        registry.get_loader_for_object(object_config)


def test_object_with_unknown_loader_type_is_rejected():
    registry = ObjectRegistry()

    object_config = {
        "name": "parcelles",
        "loader_type": "unknown_loader",
    }

    with pytest.raises(RegistryError, match="not registered"):
        registry.get_loader_for_object(object_config)


def test_object_with_non_string_loader_type_is_rejected():
    registry = ObjectRegistry()

    object_config = {
        "name": "parcelles",
        "loader_type": 123,
    }

    with pytest.raises(
        RegistryError,
        match="loader_type must be a string",
    ):
        registry.get_loader_for_object(object_config)


# ---------------------------------------------------------------------
# Transformations
# ---------------------------------------------------------------------


def test_register_and_get_transformation():
    registry = ObjectRegistry()
    transformation = DummyTransformation

    registry.register_transformation(
        "normalize_polygonal_geometry",
        transformation,
    )

    assert (
        registry.get_transformation(
            "normalize_polygonal_geometry"
        )
        is transformation
    )

    assert registry.has_transformation(
        "normalize_polygonal_geometry"
    )


def test_unknown_transformation_raises_registry_error():
    registry = ObjectRegistry()

    with pytest.raises(RegistryError, match="not registered"):
        registry.get_transformation("unknown_transformation")


def test_duplicate_transformation_is_rejected():
    registry = ObjectRegistry()

    registry.register_transformation(
        "normalize_polygonal_geometry",
        DummyTransformation,
    )

    with pytest.raises(RegistryError, match="already registered"):
        registry.register_transformation(
            "normalize_polygonal_geometry",
            AnotherLoader,
        )


def test_transformation_can_be_replaced_explicitly():
    registry = ObjectRegistry()

    registry.register_transformation(
        "normalize_polygonal_geometry",
        DummyTransformation,
    )
    registry.register_transformation(
        "normalize_polygonal_geometry",
        AnotherLoader,
        replace=True,
    )

    assert (
        registry.get_transformation(
            "normalize_polygonal_geometry"
        )
        is AnotherLoader
    )


# ---------------------------------------------------------------------
# Extensions
# ---------------------------------------------------------------------


def test_register_and_get_extension():
    registry = ObjectRegistry()
    extension = DummyExtension

    registry.register_extension(
        "cadastre_specific_extension",
        extension,
    )

    assert (
        registry.get_extension(
            "cadastre_specific_extension"
        )
        is extension
    )

    assert registry.has_extension(
        "cadastre_specific_extension"
    )


def test_unknown_extension_raises_registry_error():
    registry = ObjectRegistry()

    with pytest.raises(RegistryError, match="not registered"):
        registry.get_extension("unknown_extension")


def test_duplicate_extension_is_rejected():
    registry = ObjectRegistry()

    registry.register_extension(
        "custom_extension",
        DummyExtension,
    )

    with pytest.raises(RegistryError, match="already registered"):
        registry.register_extension(
            "custom_extension",
            AnotherLoader,
        )


# ---------------------------------------------------------------------
# Namespace isolation
# ---------------------------------------------------------------------


def test_namespaces_are_independent():
    registry = ObjectRegistry()

    registry.register_loader("shared_name", DummyLoader)
    registry.register_transformation(
        "shared_name",
        DummyTransformation,
    )
    registry.register_extension(
        "shared_name",
        DummyExtension,
    )

    assert registry.get_loader("shared_name") is DummyLoader
    assert (
        registry.get_transformation("shared_name")
        is DummyTransformation
    )
    assert registry.get_extension("shared_name") is DummyExtension


def test_unknown_component_in_one_namespace_does_not_affect_others():
    registry = ObjectRegistry()

    registry.register_loader("geometry", DummyLoader)

    with pytest.raises(RegistryError):
        registry.get_transformation("geometry")

    with pytest.raises(RegistryError):
        registry.get_extension("geometry")


# ---------------------------------------------------------------------
# Identifier and component validation
# ---------------------------------------------------------------------


@pytest.mark.parametrize(
    "identifier",
    [
        "",
        " ",
        " invalid",
        "invalid ",
        "invalid identifier",
        "123invalid",
        "invalid/name",
        "invalid@name",
    ],
)
def test_invalid_loader_identifier_is_rejected(identifier):
    registry = ObjectRegistry()

    with pytest.raises(RegistryError, match="invalid identifier"):
        registry.register_loader(identifier, DummyLoader)


@pytest.mark.parametrize(
    "component",
    [
        None,
    ],
)
def test_none_component_is_rejected(component):
    registry = ObjectRegistry()

    with pytest.raises(RegistryError, match="cannot be None"):
        registry.register_loader("geometry", component)


def test_non_string_identifier_is_rejected():
    registry = ObjectRegistry()

    with pytest.raises(RegistryError, match="must be a string"):
        registry.register_loader(123, DummyLoader)


# ---------------------------------------------------------------------
# Introspection and instance isolation
# ---------------------------------------------------------------------


def test_list_methods_return_sorted_identifiers():
    registry = ObjectRegistry()

    registry.register_loader("relational", DummyLoader)
    registry.register_loader("geometry", AnotherLoader)

    registry.register_transformation("z_transform", DummyTransformation)
    registry.register_transformation("a_transform", DummyTransformation)

    registry.register_extension("z_extension", DummyExtension)
    registry.register_extension("a_extension", DummyExtension)

    assert registry.list_loaders() == ("geometry", "relational")
    assert registry.list_transformations() == (
        "a_transform",
        "z_transform",
    )
    assert registry.list_extensions() == (
        "a_extension",
        "z_extension",
    )


def test_registry_instances_are_isolated():
    first = ObjectRegistry()
    second = ObjectRegistry()

    first.register_loader("geometry", DummyLoader)

    assert first.has_loader("geometry")
    assert not second.has_loader("geometry")

    with pytest.raises(RegistryError, match="not registered"):
        second.get_loader("geometry")


def test_registry_does_not_instantiate_registered_component():
    class LoaderWithConstructor:
        def __init__(self):
            raise AssertionError("The registry must not instantiate loaders.")

    registry = ObjectRegistry()
    registry.register_loader("geometry", LoaderWithConstructor)

    resolved = registry.get_loader("geometry")

    assert resolved is LoaderWithConstructor
