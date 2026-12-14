from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from gaitguard.domain import Window
from gaitguard.registry import Registry


class PipelineStep(ABC):
    """Un paso transforma el dato que recibe en otro (señal -> ventanas -> ...)."""

    @abstractmethod
    def apply(self, data: Any) -> Any: ...

    def __call__(self, data: Any) -> Any:
        return self.apply(data)


class WindowStep(PipelineStep):
    """Paso que se aplica ventana por ventana. Las subclases solo definen
    ``transform``; el recorrido de la lista vive aquí, una sola vez."""

    @abstractmethod
    def transform(self, window: Window) -> Window: ...

    def apply(self, windows: list[Window]) -> list[Window]:
        return [self.transform(w) for w in windows]


STEPS: Registry[PipelineStep] = Registry("paso de procesamiento")
