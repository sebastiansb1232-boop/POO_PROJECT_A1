"""Patrón Observer: el monitor publica alertas y cualquier canal puede suscribirse.

``Notifier`` es la interfaz; ``ConsoleNotifier`` y ``MemoryNotifier`` son canales
concretos y ``MinSeverityNotifier`` es un Decorator que filtra por severidad
envolviendo a cualquier otro canal.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Callable

from .domain import Context, Severity
from .mixins import DictSerializable


@dataclass(frozen=True)
class Alert(DictSerializable):
    day: int
    context: Context
    severity: Severity
    message: str
    subject_id: str = "subject"

    def __str__(self) -> str:
        return f"[{self.severity.name}] {self.subject_id} día {self.day} ({self.context}): {self.message}"


class Notifier(ABC):
    @abstractmethod
    def notify(self, alert: Alert) -> None: ...


class ConsoleNotifier(Notifier):
    def notify(self, alert: Alert) -> None:
        print(alert)


class MemoryNotifier(Notifier):
    """Guarda las alertas en una lista; útil para pruebas y reportes."""

    def __init__(self) -> None:
        self.alerts: list[Alert] = []

    def notify(self, alert: Alert) -> None:
        self.alerts.append(alert)

    def __len__(self) -> int:
        return len(self.alerts)

    def __iter__(self):
        return iter(self.alerts)


class CallbackNotifier(Notifier):
    """Adapta cualquier función ``f(alert)`` a la interfaz ``Notifier``."""

    def __init__(self, callback: Callable[[Alert], None]) -> None:
        self._callback = callback

    def notify(self, alert: Alert) -> None:
        self._callback(alert)


class MinSeverityNotifier(Notifier):
    """Decorator: reenvia al canal envuelto solo las alertas de cierta severidad."""

    def __init__(self, inner: Notifier, minimum: Severity) -> None:
        self.inner, self.minimum = inner, minimum

    def notify(self, alert: Alert) -> None:
        if alert.severity >= self.minimum:
            self.inner.notify(alert)


class AlertBus:
    def __init__(self) -> None:
        self._subscribers: list[Notifier] = []

    def subscribe(self, notifier: Notifier) -> None:
        self._subscribers.append(notifier)

    def unsubscribe(self, notifier: Notifier) -> None:
        self._subscribers.remove(notifier)

    def publish(self, alert: Alert) -> None:
        for notifier in self._subscribers:
            notifier.notify(alert)

    def __len__(self) -> int:
        return len(self._subscribers)
