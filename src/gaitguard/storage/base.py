"""Interfaz de almacenamiento (patrón Repository).

El resto del programa solo conoce ``Repository``; si los registros viven en
memoria, en SQLite o en la nube es un detalle de cada subclase.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Generic, Iterator, TypeVar

from gaitguard.registry import Registry

T = TypeVar("T")


class Repository(ABC, Generic[T]):
    @abstractmethod
    def add(self, item: T) -> T:
        """Guarda ``item`` y lo devuelve con su ``id`` asignado."""

    @abstractmethod
    def get(self, item_id: int) -> T | None: ...

    @abstractmethod
    def list(self, limit: int = 50) -> list[T]:
        """Los más recientes primero."""

    @abstractmethod
    def clear(self) -> None: ...

    @abstractmethod
    def __len__(self) -> int: ...

    def __iter__(self) -> Iterator[T]:
        return iter(self.list(limit=len(self) or 1))


REPOSITORIES: Registry[Repository] = Registry("repositorio")
