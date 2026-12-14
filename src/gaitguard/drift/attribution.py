from __future__ import annotations

from typing import Sequence

import numpy as np

from gaitguard.domain import FeatureShift
from gaitguard.processing import FEATURE_NAMES

_MIN_STD = 1e-8


class FeatureAttribution:
    """Explica un desvio: que características se movieron más (en desviaciones
    estandar de la calibración). Independiente del modelo usado para puntuar."""

    def __init__(self, names: Sequence[str] = FEATURE_NAMES, top_k: int = 3) -> None:
        self.names = tuple(names)
        self.top_k = top_k

    def fit(self, X: np.ndarray) -> "FeatureAttribution":
        self._mean = X.mean(axis=0)
        self._std = np.maximum(X.std(axis=0), _MIN_STD)
        known = len(self.names) == X.shape[1]
        self._labels = self.names if known else tuple(f"f{i}" for i in range(X.shape[1]))
        return self

    def shifts(self, X: np.ndarray) -> tuple[FeatureShift, ...]:
        """El desplazamiento de TODAS las características, en el orden original."""
        values = (X.mean(axis=0) - self._mean) / self._std
        return tuple(FeatureShift(label, float(v)) for label, v in zip(self._labels, values))

    def explain(self, X: np.ndarray) -> tuple[FeatureShift, ...]:
        """Las ``top_k`` que más se movieron."""
        return self.top(self.shifts(X))

    def top(self, shifts: tuple[FeatureShift, ...]) -> tuple[FeatureShift, ...]:
        return tuple(sorted(shifts, key=lambda s: -abs(s.shift))[: self.top_k])
