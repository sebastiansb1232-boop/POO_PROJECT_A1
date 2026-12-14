"""Registros que se guardan: una sesión en vivo o una simulación."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from gaitguard.mixins import DictSerializable


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass
class SessionRecord(DictSerializable):
    """Resumen de una sesión en vivo. ``id`` lo asigna el repositorio."""

    kind: str = "live"
    started_at: str = field(default_factory=now_iso)
    duration_s: float = 0.0
    windows: int = 0
    peak_z: float = 0.0
    seconds_by_level: dict[str, float] = field(default_factory=dict)
    events: list[dict[str, Any]] = field(default_factory=list)
    timeline: list[list[float]] = field(default_factory=list)   # [segundo, z suavizado]
    id: int | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SessionRecord":
        known = {name for name in cls.__dataclass_fields__}
        return cls(**{k: v for k, v in data.items() if k in known})
