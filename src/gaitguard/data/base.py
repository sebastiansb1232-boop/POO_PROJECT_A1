from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Iterator

from gaitguard.domain import Recording
from gaitguard.registry import Registry


class DataSource(ABC):
    """Origen de grabaciones, ordenadas por día."""

    @abstractmethod
    def recordings(self) -> Iterator[Recording]: ...

    def __iter__(self) -> Iterator[Recording]:
        return self.recordings()


DATA_SOURCES: Registry[DataSource] = Registry("fuente de datos")
