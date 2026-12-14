"""Configuración central. Todos los umbrales viven aquí, ninguno en el código."""
from __future__ import annotations

from dataclasses import dataclass, replace, field


@dataclass(frozen=True)
class SignalConfig:
    cutoff_hz: float = 12.0   # filtro pasa-bajos
    window_s: float = 4.0     # duración de cada ventana
    overlap: float = 0.5      # solapamiento entre ventanas
    context_detector: str = "heuristic"  # nombre en CONTEXT_DETECTORS ("single" = sin contexto)


@dataclass(frozen=True)
class BaselineConfig:
    model: str = "pca"                       # nombre en el registro MODELS
    model_params: dict = field(default_factory=dict)
    calibration_windows: int = 350           # ventanas para fijar la línea base lenta
    fast_days: int = 7                       # días que recuerda la línea base rápida
    holdout_fraction: float = 0.3            # parte reservada para normalizar puntajes
    min_windows: int = 40                    # mínimo para entrenar una referencia
    min_day_windows: int = 10                # mínimo de ventanas por día y contexto


@dataclass(frozen=True)
class DriftConfig:
    window_days: int = 7        # mediana movil del índice de deriva
    trend_days: int = 10        # días usados para estimar la pendiente
    watch_z: float = 1.0        # índice >= watch_z  -> vigilancia
    alert_z: float = 2.0        # índice >= alert_z  -> alerta
    acute_z: float = 3.0        # puntaje rápido que marca un día anómalo aislado


@dataclass(frozen=True)
class LiveConfig:
    fs: float = 50.0               # frecuencia a la que se remuestrea el flujo del celular
    calibration_windows: int = 40  # ventanas por contexto para fijar la referencia (~80 s)
    min_motion_rms: float = 0.5    # por debajo de esto se considera que no esta caminando
    smoothing: float = 0.3         # EMA del puntaje en vivo
    watch_z: float = 2.5
    alert_z: float = 4.0
    max_batch_samples: int = 2000  # tope por mensaje del WebSocket


@dataclass(frozen=True)
class Settings:
    signal: SignalConfig = field(default_factory=SignalConfig)
    baseline: BaselineConfig = field(default_factory=BaselineConfig)
    drift: DriftConfig = field(default_factory=DriftConfig)
    live: LiveConfig = field(default_factory=LiveConfig)

    def without_context(self, n_contexts: int = 1) -> "Settings":
        """Variante de ablación: una sola línea base. La calibración se multiplica
        por ``n_contexts`` para acumular los mismos días de datos que la version con contexto."""
        return replace(
            self,
            signal=replace(self.signal, context_detector="single"),
            baseline=replace(self.baseline, calibration_windows=self.baseline.calibration_windows * n_contexts),
        )
