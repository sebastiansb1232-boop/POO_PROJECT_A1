"""Seguimiento de una sesión en vivo (patrón Observer sobre los resultados).

``SessionTracker`` recibe cada ``LiveResult`` y mantiene el resumen: cuanto
tiempo estuvo en cada nivel, el pico de desviación y los eventos (cambios de
nivel). Es independiente del WebSocket: se prueba y se reutiliza sin red.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator

from gaitguard.mixins import DictSerializable
from gaitguard.storage.records import SessionRecord, now_iso

from .session import LiveResult, LiveStatus

_MAX_TIMELINE = 240
_LEVEL_TEXT = {"normal": "marcha normal", "watch": "vigilancia", "alert": "alerta"}


@dataclass(frozen=True)
class SessionEvent(DictSerializable):
    at_s: float
    kind: str      # "calibrated" | "level"
    level: str
    text: str


class SessionTracker:
    def __init__(self, hop_s: float) -> None:
        self.hop_s = hop_s
        self.started_at = now_iso()
        self._events: list[SessionEvent] = []
        self._seconds = {"normal": 0.0, "watch": 0.0, "alert": 0.0}
        self._timeline: list[tuple[float, float]] = []
        self._level: str | None = None
        self._calibrated: set[str] = set()
        self.windows = 0
        self.peak_z = 0.0

    # --- Observer -------------------------------------------------------
    def observe(self, result: LiveResult) -> list[SessionEvent]:
        """Registra un resultado y devuelve los eventos nuevos que provoco."""
        self.windows += 1
        at = self.windows * self.hop_s
        new: list[SessionEvent] = []
        if result.status is LiveStatus.SCORING:
            if result.context not in self._calibrated:
                self._calibrated.add(result.context)
                new.append(SessionEvent(at, "calibrated", result.level, f"referencia lista para {result.context}"))
            self._seconds[result.level] += self.hop_s
            self.peak_z = max(self.peak_z, result.z_smooth or 0.0)
            self._timeline.append((at, result.z_smooth or 0.0))
            if result.level != self._level:
                if self._level is not None or result.level != "normal":
                    new.append(SessionEvent(at, "level", result.level, f"cambio a {_LEVEL_TEXT[result.level]} (z {result.z_smooth:.1f})"))
                self._level = result.level
        self._events.extend(new)
        return new

    # --- consulta -------------------------------------------------------
    def __len__(self) -> int:
        return self.windows

    def __iter__(self) -> Iterator[SessionEvent]:
        return iter(self._events)

    @property
    def duration_s(self) -> float:
        return self.windows * self.hop_s

    def to_record(self) -> SessionRecord:
        step = max(1, len(self._timeline) // _MAX_TIMELINE)
        return SessionRecord(
            kind="live", started_at=self.started_at, duration_s=round(self.duration_s, 1),
            windows=self.windows, peak_z=round(self.peak_z, 2),
            seconds_by_level={k: round(v, 1) for k, v in self._seconds.items()},
            events=[e.to_dict() for e in self._events],
            timeline=[[round(t, 1), round(z, 2)] for t, z in self._timeline[::step]],
        )
