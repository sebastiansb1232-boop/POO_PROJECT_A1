"""Mensajes del WebSocket. Toda validación de entrada vive aquí."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from gaitguard.exceptions import ProtocolError


@dataclass(frozen=True, eq=False)
class SensorBatch:
    """Lote de muestras del acelerómetro: tiempos en segundos y ejes x, y, z (m/s^2)."""

    t: np.ndarray
    xyz: np.ndarray

    @classmethod
    def from_message(cls, message: dict, max_samples: int) -> "SensorBatch":
        try:
            t = np.asarray(message["t"], dtype=float)
            xyz = np.column_stack([np.asarray(message[axis], dtype=float) for axis in "xyz"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ProtocolError("el mensaje debe traer listas numéricas t, x, y, z") from exc
        if t.ndim != 1 or len(t) == 0 or len(xyz) != len(t):
            raise ProtocolError("t, x, y, z deben ser listas no vacías del mismo largo")
        if len(t) > max_samples:
            raise ProtocolError(f"máximo {max_samples} muestras por mensaje")
        if not (np.isfinite(t).all() and np.isfinite(xyz).all()):
            raise ProtocolError("hay valores no finitos")
        return cls(t, xyz)
