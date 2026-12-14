from __future__ import annotations

from collections import deque
from typing import NamedTuple

import numpy as np

from gaitguard.config import BaselineConfig
from gaitguard.domain import FeatureShift

from .attribution import FeatureAttribution
from .reference import Reference


class DayScores(NamedTuple):
    slow: float  # z-score medio del día contra la línea base ancla
    fast: float  # z-score medio del día contra la línea base reciente
    drivers: tuple[FeatureShift, ...] = ()  # que características explican el día


class ContextBaseline:
    """Doble línea base para un único contexto.

    - lenta (ancla): se fija al terminar la calibración y no se actualiza.
    - rápida: se reentrena cada día con los últimos ``fast_days`` días.

    Un deterioro gradual es absorbido por la rápida pero no por la lenta;
    esa diferencia es la que mide el índice de deriva.
    """

    def __init__(self, cfg: BaselineConfig) -> None:
        self._cfg = cfg
        self._slow = self._new_reference()
        self._fast = self._new_reference()
        self._attribution = FeatureAttribution()
        self._calibration: list[np.ndarray] = []
        self._recent: deque[np.ndarray] = deque(maxlen=cfg.fast_days)

    @property
    def calibrated(self) -> bool:
        return self._slow.is_fitted

    def observe(self, X: np.ndarray) -> DayScores | None:
        """Procesa las ventanas de un día. Devuelve None mientras calibra."""
        if not self.calibrated:
            self._calibrate(X)
            return None
        scores = DayScores(
            slow=float(self._slow.zscores(X).mean()),
            fast=float(self._fast.zscores(X).mean()),
            drivers=self._attribution.explain(X),
        )
        self._recent.append(X)
        self._fast.fit(np.vstack(self._recent))
        return scores

    def _calibrate(self, X: np.ndarray) -> None:
        self._calibration.append(X)
        self._recent.append(X)
        if sum(len(day) for day in self._calibration) >= self._cfg.calibration_windows:
            calibration = np.vstack(self._calibration)
            self._slow.fit(calibration)
            self._attribution.fit(calibration)
            self._fast.fit(np.vstack(self._recent))
            self._calibration.clear()

    def _new_reference(self) -> Reference:
        return Reference(
            model=self._cfg.model,
            holdout_fraction=self._cfg.holdout_fraction,
            min_windows=self._cfg.min_windows,
            **self._cfg.model_params,
        )
