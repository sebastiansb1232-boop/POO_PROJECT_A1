"""Análisis en vivo de un flujo de acelerómetro (por ejemplo, un celular).

Reutiliza las mismas piezas que el modo por lotes: la misma ``Pipeline``
(filtro, ventana, contexto, características), ``Reference`` para el z-score y
``FeatureAttribution`` para explicarlo. Solo cambia el reloj: en vez de días,
la referencia se calibra con las primeras ``calibration_windows`` ventanas de
cada contexto y luego se puntua ventana a ventana.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from enum import Enum

import numpy as np

from gaitguard.config import Settings
from gaitguard.domain import Context, FeatureShift, Recording
from gaitguard.drift import FeatureAttribution, Reference
from gaitguard.processing import FEATURE_NAMES, Pipeline, default_pipeline
from gaitguard.signals import resample_uniform

_VERTICAL_RMS = FEATURE_NAMES.index("vertical_rms")
_CADENCE = FEATURE_NAMES.index("cadence_hz")


class LiveStatus(str, Enum):
    IDLE = "idle"                # no esta caminando
    CALIBRATING = "calibrating"  # reuniendo la referencia de este contexto
    SCORING = "scoring"


@dataclass(frozen=True)
class LiveResult:
    status: LiveStatus
    context: str
    cadence_hz: float | None = None
    progress: float = 0.0
    z: float | None = None
    z_smooth: float | None = None
    level: str = "normal"
    drivers: tuple[FeatureShift, ...] = ()
    profile: tuple[FeatureShift, ...] = ()   # desplazamiento de las 10 características

    def to_dict(self) -> dict:
        def r(value: float | None, digits: int = 2) -> float | None:
            return None if value is None else round(float(value), digits)

        return {
            "type": "result",
            "status": self.status.value,
            "context": self.context,
            "cadence_hz": r(self.cadence_hz),
            "progress": r(self.progress),
            "z": r(self.z),
            "z_smooth": r(self.z_smooth),
            "level": self.level,
            "drivers": [{"name": d.name, "shift": r(d.shift)} for d in self.drivers],
            "profile": [{"name": d.name, "shift": r(d.shift)} for d in self.profile],
        }


class LiveSession:
    def __init__(self, settings: Settings | None = None, pipeline: Pipeline | None = None) -> None:
        self.settings = settings or Settings()
        self.pipeline = pipeline or default_pipeline(self.settings.signal)
        self.reset()

    def reset(self) -> None:
        self._t = np.empty(0)
        self._xyz = np.empty((0, 3))
        self._next_start: float | None = None
        self._pending: dict[Context, list[np.ndarray]] = defaultdict(list)
        self._references: dict[Context, tuple[Reference, FeatureAttribution]] = {}
        self._smooth_z: dict[Context, float] = {}
        self._smooth_features: dict[Context, np.ndarray] = {}

    def push(self, t: np.ndarray, xyz: np.ndarray) -> list[LiveResult]:
        """Agrega muestras y devuelve un resultado por cada ventana completada."""
        self._append(t, xyz)
        sig = self.settings.signal
        hop_s = sig.window_s * (1 - sig.overlap)
        results: list[LiveResult] = []
        while self._next_start is not None and self._t[-1] >= self._next_start + sig.window_s:
            start, self._next_start = self._next_start, self._next_start + hop_s
            data = resample_uniform(self._t, self._xyz, self.settings.live.fs, start, sig.window_s)
            if data is not None:
                results.append(self._analyze(data))
        self._trim()
        return results

    # --- buffer ---------------------------------------------------------
    def _append(self, t: np.ndarray, xyz: np.ndarray) -> None:
        order = np.argsort(t, kind="stable")
        t, xyz = t[order], xyz[order]
        fresh = t > (self._t[-1] if len(self._t) else -np.inf)
        if not fresh.any():
            return
        self._t = np.concatenate([self._t, t[fresh]])
        self._xyz = np.vstack([self._xyz, xyz[fresh]])
        window_s = self.settings.signal.window_s
        if self._next_start is None or self._t[-1] - self._next_start > 6 * window_s:
            # primer lote, o hubo un corte largo: se reengancha con la ventana más reciente
            self._next_start = self._t[0] if self._next_start is None else self._t[-1] - window_s

    def _trim(self) -> None:
        keep = self._t >= self._next_start - 0.5
        self._t, self._xyz = self._t[keep], self._xyz[keep]

    # --- análisis -------------------------------------------------------
    def _analyze(self, data: np.ndarray) -> LiveResult:
        recording = Recording(data, self.settings.live.fs, day=0, subject_id="live")
        window = self.pipeline(recording)[0]
        context, features = window.context, window.features
        label = str(context)
        if features[_VERTICAL_RMS] < self.settings.live.min_motion_rms:
            return LiveResult(LiveStatus.IDLE, label)
        cadence = float(features[_CADENCE])
        if context not in self._references:
            return self._calibrate(context, features, cadence)
        return self._score(context, features, cadence)

    def _calibrate(self, context: Context, features: np.ndarray, cadence: float) -> LiveResult:
        needed = self.settings.live.calibration_windows
        pending = self._pending[context]
        pending.append(features)
        if len(pending) >= needed:
            X = np.vstack(pending)
            cfg = self.settings.baseline
            reference = Reference(
                model=cfg.model, holdout_fraction=cfg.holdout_fraction, min_windows=needed, **cfg.model_params
            ).fit(X)
            self._references[context] = (reference, FeatureAttribution().fit(X))
            self._pending.pop(context)
        return LiveResult(LiveStatus.CALIBRATING, str(context), cadence, progress=min(len(pending) / needed, 1.0))

    def _score(self, context: Context, features: np.ndarray, cadence: float) -> LiveResult:
        live = self.settings.live
        reference, attribution = self._references[context]
        z = float(reference.zscores(features[None, :])[0])
        z_smooth = self._ema(self._smooth_z, context, z, live.smoothing)
        smooth_features = self._ema(self._smooth_features, context, features, live.smoothing)
        profile = attribution.shifts(smooth_features[None, :])
        return LiveResult(
            LiveStatus.SCORING, str(context), cadence, progress=1.0, z=z, z_smooth=z_smooth,
            level=self._level(z_smooth), drivers=attribution.top(profile), profile=profile,
        )

    @staticmethod
    def _ema(store: dict, key: Context, value, alpha: float):
        store[key] = value if key not in store else alpha * value + (1 - alpha) * store[key]
        return store[key]

    def _level(self, z_smooth: float) -> str:
        if z_smooth >= self.settings.live.alert_z:
            return "alert"
        return "watch" if z_smooth >= self.settings.live.watch_z else "normal"
