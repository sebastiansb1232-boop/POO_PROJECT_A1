"""GaitGuard: detección de deriva lenta de la marcha con línea base por contexto."""
from .alerts import Alert, AlertBus, ConsoleNotifier, MemoryNotifier, Notifier
from .config import BaselineConfig, DriftConfig, Settings, SignalConfig
from .data import FleetSource, Scenario, SubjectProfile, SyntheticGaitSource
from .domain import Context, DayFeatures, DayReport, FeatureShift, Placement, Severity, Terrain
from .engine import SerialExecutor, StreamEngine
from .fleet import FleetMonitor
from .monitor import GaitMonitor

__all__ = [
    "Alert", "AlertBus", "BaselineConfig", "ConsoleNotifier", "Context", "DayFeatures", "DayReport",
    "DriftConfig", "FeatureShift", "FleetMonitor", "FleetSource", "GaitMonitor", "MemoryNotifier",
    "Notifier", "Placement", "Scenario", "SerialExecutor", "Settings", "Severity", "SignalConfig",
    "StreamEngine", "SubjectProfile", "SyntheticGaitSource", "Terrain",
]
