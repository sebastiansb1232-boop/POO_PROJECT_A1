"""Detección de contexto: donde va el telefono y que terreno se pisa."""
from __future__ import annotations

from abc import ABC, abstractmethod

from gaitguard.domain import PLACEMENT_GRAVITY_AXIS, Context, Placement, Terrain, Window
from gaitguard.registry import Registry
from gaitguard.signals import decompose, rms

_EPS = 1e-9
_PLACEMENT_BY_AXIS = {axis: placement for placement, axis in PLACEMENT_GRAVITY_AXIS.items()}


class ContextDetector(ABC):
    @abstractmethod
    def detect(self, window: Window) -> Context: ...


CONTEXT_DETECTORS: Registry[ContextDetector] = Registry("detector de contexto")


@CONTEXT_DETECTORS.register("single")
class SingleContextDetector(ContextDetector):
    """Ablación: ignora el contexto, todo cae en una única línea base."""

    def __init__(self) -> None:
        self._context = Context(Placement.POCKET, Terrain.FLAT)

    def detect(self, window: Window) -> Context:
        return self._context


@CONTEXT_DETECTORS.register("heuristic")
class HeuristicContextDetector(ContextDetector):
    """Ubicación por el eje dominante de la gravedad; terreno por la relación
    entre energia vertical y horizontal (las escaleras cargan lo vertical).
    Reemplazable por un clasificador aprendido sin cambiar nada más."""

    def __init__(self, stairs_ratio: float = 2.7) -> None:
        self.stairs_ratio = stairs_ratio

    def detect(self, window: Window) -> Context:
        parts = decompose(window.data)
        axis = int(abs(parts.gravity).argmax())
        ratio = rms(parts.vertical) / (rms(parts.horizontal) + _EPS)
        terrain = Terrain.STAIRS if ratio > self.stairs_ratio else Terrain.FLAT
        return Context(_PLACEMENT_BY_AXIS.get(axis, Placement.POCKET), terrain)
