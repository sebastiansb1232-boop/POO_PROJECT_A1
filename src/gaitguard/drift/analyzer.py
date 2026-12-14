from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.stats import theilslopes

from gaitguard.config import DriftConfig
from gaitguard.domain import Severity

from .baseline import DayScores


@dataclass(frozen=True)
class Assessment:
    severity: Severity
    drift_index: float
    fast_index: float
    trend: float
    acute: bool


class DriftAnalyzer:
    """Convierte la historia diaria de puntajes en índice de deriva, tendencia
    y severidad. Usa la mediana movil: un día aislado malo no cambia el índice
    (eso lo reporta ``acute``); solo un desplazamiento sostenido lo mueve."""

    def __init__(self, cfg: DriftConfig) -> None:
        self._cfg = cfg
        self._slow: list[float] = []
        self._fast: list[float] = []

    def update(self, scores: DayScores) -> Assessment:
        self._slow.append(scores.slow)
        self._fast.append(scores.fast)
        drift_index = self._rolling_median(self._slow)
        return Assessment(
            severity=self._severity(drift_index),
            drift_index=drift_index,
            fast_index=self._rolling_median(self._fast),
            trend=self._trend(),
            acute=scores.fast >= self._cfg.acute_z,
        )

    def _rolling_median(self, values: list[float]) -> float:
        return float(np.median(values[-self._cfg.window_days :]))

    def _trend(self) -> float:
        recent = self._slow[-self._cfg.trend_days :]
        if len(recent) < self._cfg.trend_days:
            return 0.0
        # Theil-Sen: mediana de pendientes por pares, inmune a un día atípico.
        return float(theilslopes(recent, np.arange(len(recent)))[0])

    def _severity(self, drift_index: float) -> Severity:
        # Solo el nivel sostenido decide la severidad: la pendiente de pocos días
        # ruidosos es informativa, pero no es confiable para disparar alertas.
        if drift_index >= self._cfg.alert_z:
            return Severity.ALERT
        if drift_index >= self._cfg.watch_z:
            return Severity.WATCH
        return Severity.NORMAL
