"""Simulación de varios días para la pagina (patrón Facade).

``SimulationService`` esconde la receta completa (escenario sintético ->
``GaitMonitor`` -> reportes -> resumen) detras de un solo método ``run``.
Los resultados se guardan en una cache LRU: repetir los mismos parámetros es inmediato.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, replace
from functools import lru_cache

from .alerts import MemoryNotifier
from .config import Settings
from .data import Scenario, SyntheticGaitSource
from .domain import DayReport, Severity
from .exceptions import SimulationError
from .models import MODELS
from .mixins import DictSerializable
from .monitor import GaitMonitor

_LIMITS = {"n_days": (30, 80), "max_deterioration": (0.1, 1.0), "seed": (0, 9999), "mix_variation": (0.0, 0.9)}


@dataclass(frozen=True)
class SimulationRequest(DictSerializable):
    n_days: int = 50
    drift_start: int = 20
    drift_end: int = 45
    max_deterioration: float = 0.6
    acute_day: int | None = 12
    seed: int = 7
    mix_variation: float = 0.0
    use_context: bool = True
    model: str = "pca"

    def __post_init__(self) -> None:
        if self.model not in MODELS:
            raise SimulationError(f"modelo desconocido '{self.model}'; opciones: {', '.join(MODELS.names())}")
        for name, (low, high) in _LIMITS.items():
            if not low <= getattr(self, name) <= high:
                raise SimulationError(f"{name} debe estar entre {low} y {high}")
        if not 15 <= self.drift_start < self.drift_end <= self.n_days + 20:
            raise SimulationError("la deriva debe empezar después del día 15 y terminar después de empezar")

    def scenario(self) -> Scenario:
        return Scenario(
            n_days=self.n_days, drift_start=self.drift_start, drift_end=self.drift_end,
            max_deterioration=self.max_deterioration, seed=self.seed, mix_variation=self.mix_variation,
            acute_days=() if self.acute_day is None else (self.acute_day,),
        )


@dataclass(frozen=True)
class SimulationResult(DictSerializable):
    request: SimulationRequest
    thresholds: dict[str, float]
    series: dict[str, list[DayReport]]       # por contexto
    alerts: list[dict]
    first_alert_day: int | None              # doble línea base
    first_fast_alert_day: int | None         # detector solo-adaptativo
    false_watch_days: int
    elapsed_s: float


class SimulationService:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or Settings()
        self.run = lru_cache(maxsize=32)(self._run)    # cache por solicitud (es inmutable, por tanto hashable)

    def _run(self, request: SimulationRequest) -> SimulationResult:
        started = time.perf_counter()
        scenario = request.scenario()
        settings = self.settings if request.use_context else self.settings.without_context(len(scenario.contexts))
        if request.model != settings.baseline.model:
            settings = replace(settings, baseline=replace(settings.baseline, model=request.model, model_params={}))
        notifier = MemoryNotifier()
        monitor = GaitMonitor(settings)
        monitor.bus.subscribe(notifier)
        reports = monitor.run(SyntheticGaitSource(scenario))

        series: dict[str, list[DayReport]] = {}
        for report in reports:
            series.setdefault(str(report.context), []).append(report)
        alert_z = settings.drift.alert_z
        return SimulationResult(
            request=request,
            thresholds={"watch": settings.drift.watch_z, "alert": alert_z, "acute": settings.drift.acute_z},
            series=series,
            alerts=[a.to_dict() for a in notifier],
            first_alert_day=self._first_day(reports, lambda r: r.severity >= Severity.ALERT),
            first_fast_alert_day=self._first_day(reports, lambda r: r.fast_index is not None and r.fast_index >= alert_z),
            false_watch_days=len({r.day for r in reports if r.day < request.drift_start and r.severity >= Severity.WATCH}),
            elapsed_s=round(time.perf_counter() - started, 2),
        )

    @staticmethod
    def _first_day(reports: list[DayReport], predicate) -> int | None:
        return min((r.day for r in reports if predicate(r)), default=None)
