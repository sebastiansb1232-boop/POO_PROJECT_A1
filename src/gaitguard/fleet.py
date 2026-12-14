"""Varios sujetos: cada uno tiene su propio GaitMonitor y comparten el bus de alertas."""
from __future__ import annotations

from .alerts import AlertBus
from .config import Settings
from .domain import DayFeatures, DayReport
from .monitor import GaitMonitor


class FleetMonitor:
    def __init__(self, settings: Settings | None = None, bus: AlertBus | None = None) -> None:
        self.settings = settings or Settings()
        self.bus = bus or AlertBus()
        self._monitors: dict[str, GaitMonitor] = {}

    def monitor_for(self, subject_id: str) -> GaitMonitor:
        if subject_id not in self._monitors:
            self._monitors[subject_id] = GaitMonitor(self.settings, bus=self.bus)
        return self._monitors[subject_id]

    def observe(self, features: DayFeatures) -> list[DayReport]:
        return self.monitor_for(features.subject_id).observe(features)

    @property
    def subjects(self) -> list[str]:
        return sorted(self._monitors)
