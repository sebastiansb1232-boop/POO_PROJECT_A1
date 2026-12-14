"""Registro genérico de plugins.

Una sola implementación sirve para fuentes de datos, pasos de procesamiento,
modelos y detectores de contexto: agregar un componente nuevo es decorar su
clase con ``@REGISTRY.register("nombre")``, sin tocar el resto del código.
"""
from __future__ import annotations

from typing import Callable, Generic, TypeVar

from .exceptions import RegistryError

T = TypeVar("T")


class Registry(Generic[T]):
    def __init__(self, kind: str) -> None:
        self.kind = kind
        self._classes: dict[str, type[T]] = {}

    def register(self, name: str) -> Callable[[type[T]], type[T]]:
        def decorator(cls: type[T]) -> type[T]:
            if name in self._classes:
                raise RegistryError(f"{self.kind} '{name}' ya esta registrado")
            self._classes[name] = cls
            return cls

        return decorator

    def create(self, name: str, **params) -> T:
        try:
            cls = self._classes[name]
        except KeyError:
            raise RegistryError(
                f"{self.kind} desconocido: '{name}'. Disponibles: {self.names()}"
            ) from None
        return cls(**params)

    def names(self) -> list[str]:
        return sorted(self._classes)

    def items(self) -> list[tuple[str, type[T]]]:
        return sorted(self._classes.items())

    def __contains__(self, name: str) -> bool:
        return name in self._classes
