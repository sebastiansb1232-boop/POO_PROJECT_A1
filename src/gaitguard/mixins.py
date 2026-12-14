"""Mixins reutilizables (herencia múltiple cooperativa).

``DictSerializable`` da ``to_dict`` a cualquier dataclass: recorre sus campos y
convierte enums, arreglos de numpy y objetos anidados a tipos que JSON entiende.
Asi cada clase del dominio se serializa sin repetir código.
"""
from __future__ import annotations

from dataclasses import fields, is_dataclass
from enum import Enum
from typing import Any

import numpy as np

_DIGITS = 4


def to_plain(value: Any) -> Any:
    """Convierte ``value`` a tipos básicos (dict, list, str, int, float, bool, None)."""
    if hasattr(value, "as_plain"):       # objetos que se representan como un valor simple
        return value.as_plain()
    if hasattr(value, "to_dict"):
        return value.to_dict()
    if isinstance(value, Enum):
        return value.name if isinstance(value.value, int) else value.value
    if isinstance(value, np.ndarray):
        return to_plain(value.tolist())
    if isinstance(value, (np.floating, float)):
        return None if value != value else round(float(value), _DIGITS)
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, dict):
        return {str(k): to_plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set, frozenset)):
        return [to_plain(v) for v in value]
    if is_dataclass(value) and not isinstance(value, type):
        return {f.name: to_plain(getattr(value, f.name)) for f in fields(value)}
    return value if isinstance(value, (str, int, bool, type(None))) else str(value)


class DictSerializable:
    """Mixin para dataclasses: ``obj.to_dict()`` listo para ``json.dumps``."""

    def to_dict(self) -> dict[str, Any]:
        if not is_dataclass(self):
            raise TypeError(f"{type(self).__name__} debe ser un dataclass")
        return {f.name: to_plain(getattr(self, f.name)) for f in fields(self)}
