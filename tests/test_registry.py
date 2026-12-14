import pytest

from gaitguard.exceptions import RegistryError
from gaitguard.registry import Registry


def test_register_and_create_with_params():
    registry = Registry("cosa")

    @registry.register("doble")
    class Doble:
        def __init__(self, k=2):
            self.k = k

    assert registry.create("doble", k=5).k == 5
    assert "doble" in registry
    assert registry.names() == ["doble"]


def test_duplicate_name_is_rejected():
    registry = Registry("cosa")
    registry.register("a")(object)
    with pytest.raises(RegistryError):
        registry.register("a")(object)


def test_unknown_name_lists_available():
    registry = Registry("cosa")
    registry.register("a")(object)
    with pytest.raises(RegistryError, match="Disponibles"):
        registry.create("zzz")
