"""Entidades del dominio: contexto, grabaciones, ventanas y reportes."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, IntEnum

import numpy as np

from .mixins import DictSerializable


class Placement(str, Enum):
    POCKET = "pocket"
    HAND = "hand"
    BAG = "bag"


class Terrain(str, Enum):
    FLAT = "flat"
    STAIRS = "stairs"


# Eje del telefono que apunta hacia la vertical según donde se lleva.
# Fuente única de verdad: la usan el simulador y el detector de contexto.
PLACEMENT_GRAVITY_AXIS: dict[Placement, int] = {
    Placement.BAG: 0,
    Placement.POCKET: 1,
    Placement.HAND: 2,
}


@dataclass(frozen=True, order=True)
class Context:
    """Donde va el telefono y que terreno se pisa. Inmutable, comparable y ordenable."""

    placement: Placement
    terrain: Terrain

    def __str__(self) -> str:
        return f"{self.placement.value}/{self.terrain.value}"

    def as_plain(self) -> str:
        return str(self)

    @classmethod
    def parse(cls, text: str) -> "Context":
        """Inversa de ``str``: ``Context.parse("pocket/flat")``."""
        try:
            placement, terrain = text.split("/")
            return cls(Placement(placement), Terrain(terrain))
        except ValueError:
            raise ValueError(f"contexto inválido: '{text}' (esperaba 'ubicación/terreno')") from None


class Severity(IntEnum):
    """Niveles ordenables: ``Severity.ALERT > Severity.WATCH`` es verdadero."""

    CALIBRATING = 0
    NORMAL = 1
    WATCH = 2
    ALERT = 3

    @property
    def label(self) -> str:
        return {0: "calibrando", 1: "normal", 2: "vigilancia", 3: "alerta"}[self.value]


def _check_signal(signal: np.ndarray) -> None:
    if signal.ndim != 2 or signal.shape[1] != 3:
        raise ValueError(f"la señal debe tener forma (n, 3), recibi {signal.shape}")


@dataclass(frozen=True, eq=False)
class Recording:
    """Aceleración triaxial de una sesión de caminata."""

    signal: np.ndarray
    fs: float
    day: int
    subject_id: str = "subject"
    true_context: Context | None = None  # solo existe en datos simulados

    def __post_init__(self) -> None:
        _check_signal(self.signal)

    def __len__(self) -> int:
        return len(self.signal)

    @property
    def duration_s(self) -> float:
        return len(self.signal) / self.fs


@dataclass(frozen=True, eq=False)
class Window:
    data: np.ndarray
    fs: float
    day: int
    start_s: float
    subject_id: str = "subject"
    true_context: Context | None = None
    context: Context | None = None          # contexto detectado
    features: np.ndarray | None = None

    def __post_init__(self) -> None:
        _check_signal(self.data)

    def __len__(self) -> int:
        return len(self.data)


@dataclass(frozen=True)
class FeatureShift(DictSerializable):
    """Cuanto se desplazo una característica respecto a la calibración."""

    name: str
    shift: float  # en desviaciones estandar de la calibración

    def __str__(self) -> str:
        return f"{self.name} {self.shift:+.1f} sd"


@dataclass(frozen=True, eq=False)
class DayFeatures:
    """Características de un día de un sujeto, agrupadas por contexto.
    Es lo único que viaja entre la etapa paralela y la etapa con estado."""

    subject_id: str
    day: int
    by_context: dict[Context, np.ndarray]


@dataclass(frozen=True)
class DayReport(DictSerializable):
    day: int
    context: Context
    n_windows: int
    severity: Severity
    z_slow: float | None = None       # puntaje del día vs. línea base lenta (ancla)
    z_fast: float | None = None       # puntaje del día vs. línea base rápida
    drift_index: float | None = None  # mediana movil de z_slow
    fast_index: float | None = None   # mediana movil de z_fast (detector solo-adaptativo)
    trend: float = 0.0                # pendiente de z_slow (z por día)
    acute: bool = False
    subject_id: str = "subject"
    drivers: tuple[FeatureShift, ...] = ()   # características que más explican el desvio
