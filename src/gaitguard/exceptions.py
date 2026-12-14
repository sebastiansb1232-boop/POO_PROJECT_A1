"""Excepciones propias del proyecto."""
from __future__ import annotations


class GaitGuardError(Exception):
    """Base de todas las excepciones de GaitGuard."""


class RegistryError(GaitGuardError):
    """Nombre de plugin duplicado o desconocido."""


class ConfigError(GaitGuardError):
    """Parametro de configuración inválido."""


class NotFittedError(GaitGuardError):
    """Se uso un modelo antes de entrenarlo."""


class InsufficientDataError(GaitGuardError):
    """No hay datos suficientes para entrenar o calibrar."""


class ProtocolError(GaitGuardError):
    """Mensaje inválido recibido por el WebSocket."""


class StorageError(GaitGuardError):
    """Fallo al guardar o leer un registro."""


class SimulationError(ConfigError):
    """Parámetros de simulación fuera de rango."""
