"""El proyecto se describe a si mismo (reflexión).

``ArchitectureInspector`` recorre los modulos importados con ``pkgutil``,
usa ``inspect`` y ``__subclasses__`` para armar los arboles de herencia y
resuelve las referencias de ``CONCEPTS`` y ``PATTERNS`` contra el código real.
Si una referencia deja de existir, la prueba correspondiente falla: la
documentación de POO no puede quedar desactualizada.
"""
from __future__ import annotations

import importlib
import inspect
import pkgutil
from dataclasses import dataclass, is_dataclass
from enum import Enum
from pathlib import Path
from typing import Any

import gaitguard

from .mixins import DictSerializable


@dataclass(frozen=True)
class OopConcept:
    name: str
    idea: str
    refs: tuple[str, ...]


@dataclass(frozen=True)
class DesignPattern:
    name: str
    purpose: str
    refs: tuple[str, ...]


CONCEPTS: tuple[OopConcept, ...] = (
    OopConcept("Abstracción", "Clases base abstractas (ABC) que fijan el contrato sin dar detalles.",
               ("gaitguard.models.base.AnomalyModel", "gaitguard.processing.base.PipelineStep",
                "gaitguard.storage.base.Repository", "gaitguard.alerts.Notifier")),
    OopConcept("Encapsulamiento", "El estado interno es privado; solo se toca mediante métodos públicos.",
               ("gaitguard.drift.baseline.ContextBaseline", "gaitguard.live.session.LiveSession.push",
                "gaitguard.drift.reference.Reference")),
    OopConcept("Herencia", "Las subclases reutilizan y especializan a su base.",
               ("gaitguard.processing.base.WindowStep", "gaitguard.processing.steps.LowPassFilter",
                "gaitguard.exceptions.GaitGuardError")),
    OopConcept("Polimorfismo", "El mismo mensaje (score, notify, add) se comporta distinto según el objeto.",
               ("gaitguard.models.pca.PCAMonitorModel", "gaitguard.models.iforest.IsolationForestModel",
                "gaitguard.storage.memory.InMemoryRepository", "gaitguard.storage.sqlite.SqliteRepository",
                "gaitguard.models.autoencoder.AutoencoderModel")),
    OopConcept("Composición", "Los objetos grandes se arman con objetos pequeños en vez de heredar de todo.",
               ("gaitguard.monitor.GaitMonitor", "gaitguard.processing.pipeline.Pipeline",
                "gaitguard.models.ensemble.EnsembleModel")),
    OopConcept("Método plantilla", "La base define el algoritmo y las subclases rellenan los pasos.",
               ("gaitguard.models.base.AnomalyModel.fit", "gaitguard.processing.base.WindowStep.apply")),
    OopConcept("Métodos especiales (dunder)", "Operadores y protocolos de Python para tus propias clases.",
               ("gaitguard.data.synthetic.Factors.__mul__", "gaitguard.domain.Recording.__len__",
                "gaitguard.registry.Registry.__contains__", "gaitguard.processing.base.PipelineStep.__call__",
                "gaitguard.live.tracker.SessionTracker.__iter__", "gaitguard.alerts.Alert.__str__")),
    OopConcept("Propiedades", "Atributos calculados con @property.",
               ("gaitguard.domain.Severity.label", "gaitguard.domain.Recording.duration_s",
                "gaitguard.drift.baseline.ContextBaseline.calibrated")),
    OopConcept("Métodos de clase y estáticos", "Constructores alternativos y utilidades sin estado.",
               ("gaitguard.domain.Context.parse", "gaitguard.processing.pipeline.Pipeline.from_spec",
                "gaitguard.models.base.AnomalyModel._validate")),
    OopConcept("Genéricos", "Clases parametrizadas por tipo (Registry[T], Repository[T]).",
               ("gaitguard.registry.Registry", "gaitguard.storage.base.Repository")),
    OopConcept("Mixins y herencia múltiple", "Una capacidad reutilizable que se mezcla en varias clases.",
               ("gaitguard.mixins.DictSerializable", "gaitguard.domain.DayReport", "gaitguard.alerts.Alert")),
    OopConcept("Administradores de contexto", "with ... as: abrir y cerrar recursos con seguridad.",
               ("gaitguard.engine.SerialExecutor.__enter__", "gaitguard.storage.sqlite.SqliteRepository.__exit__")),
    OopConcept("Iteradores y generadores", "Los objetos se recorren con for, sin cargar todo en memoria.",
               ("gaitguard.data.base.DataSource.__iter__", "gaitguard.data.synthetic.SyntheticGaitSource.days")),
    OopConcept("Decoradores", "Funciones que registran o envuelven clases y métodos.",
               ("gaitguard.registry.Registry.register", "gaitguard.alerts.MinSeverityNotifier")),
    OopConcept("Dataclasses y enumeraciones", "Objetos de datos inmutables y valores con nombre.",
               ("gaitguard.domain.Context", "gaitguard.config.Settings", "gaitguard.domain.Severity")),
    OopConcept("Excepciones propias", "Jerarquía de errores del dominio con una raíz común.",
               ("gaitguard.exceptions.GaitGuardError", "gaitguard.exceptions.StorageError",
                "gaitguard.exceptions.SimulationError")),
    OopConcept("Concurrencia con objetos", "Productor-consumidor con cola acotada y procesos.",
               ("gaitguard.engine.StreamEngine", "gaitguard.engine.SerialExecutor")),
    OopConcept("Inyección de dependencias", "Las dependencias entran por el constructor; nada se crea a escondidas.",
               ("gaitguard.monitor.GaitMonitor", "gaitguard.web.app.create_app")),
)

PATTERNS: tuple[DesignPattern, ...] = (
    DesignPattern("Factory + Registry", "Crear componentes por nombre; un plugin nuevo es solo decorar su clase.",
                  ("gaitguard.registry.Registry", "gaitguard.models.base.MODELS", "gaitguard.processing.base.STEPS")),
    DesignPattern("Strategy", "Algoritmos intercambiables detrás de una misma interfaz.",
                  ("gaitguard.models.base.AnomalyModel", "gaitguard.context.detector.ContextDetector")),
    DesignPattern("Template Method", "El esqueleto del algoritmo en la base, los pasos en las subclases.",
                  ("gaitguard.models.base.AnomalyModel", "gaitguard.processing.base.WindowStep")),
    DesignPattern("Composite", "Un objeto que contiene objetos del mismo tipo y se usa igual.",
                  ("gaitguard.models.ensemble.EnsembleModel",)),
    DesignPattern("Observer", "Quien publica no conoce a quien escucha.",
                  ("gaitguard.alerts.AlertBus", "gaitguard.alerts.Notifier", "gaitguard.live.tracker.SessionTracker")),
    DesignPattern("Decorator", "Envolver un objeto para añadirle comportamiento sin tocarlo.",
                  ("gaitguard.alerts.MinSeverityNotifier",)),
    DesignPattern("Adapter", "Hacer que una función cumpla la interfaz que se espera.",
                  ("gaitguard.alerts.CallbackNotifier",)),
    DesignPattern("Repository", "Esconder dónde y cómo se guardan los datos.",
                  ("gaitguard.storage.base.Repository", "gaitguard.storage.memory.InMemoryRepository",
                   "gaitguard.storage.sqlite.SqliteRepository")),
    DesignPattern("Pipeline", "Cadena de pasos donde la salida de uno es la entrada del siguiente.",
                  ("gaitguard.processing.pipeline.Pipeline",)),
    DesignPattern("Facade", "Una entrada simple a un subsistema complejo.",
                  ("gaitguard.simulation.SimulationService",)),
    DesignPattern("Productor–Consumidor", "Cola acotada con contrapresión entre hilos y procesos.",
                  ("gaitguard.engine.StreamEngine",)),
)

_ROOTS = (
    "gaitguard.models.base.AnomalyModel",
    "gaitguard.processing.base.PipelineStep",
    "gaitguard.data.base.DataSource",
    "gaitguard.context.detector.ContextDetector",
    "gaitguard.alerts.Notifier",
    "gaitguard.storage.base.Repository",
    "gaitguard.exceptions.GaitGuardError",
)


def resolve(path: str) -> Any:
    """``'gaitguard.models.base.AnomalyModel.fit'`` -> el objeto real. Falla si no existe."""
    parts = path.split(".")
    for cut in range(len(parts), 0, -1):
        try:
            obj = importlib.import_module(".".join(parts[:cut]))
        except ModuleNotFoundError:
            continue
        for attr in parts[cut:]:
            obj = getattr(obj, attr)
        return obj
    raise ImportError(path)


def import_all() -> list[Any]:
    """Importa todos los modulos del paquete (omite los que necesitan extras no instalados)."""
    modules = []
    for info in pkgutil.walk_packages(gaitguard.__path__, "gaitguard."):
        try:
            modules.append(importlib.import_module(info.name))
        except ImportError:
            continue
    return modules


def first_doc(obj: Any) -> str:
    """Primera línea del docstring PROPIO (no el heredado de ABC ni el autogenerado de dataclass)."""
    doc = obj.__dict__.get("__doc__") if inspect.isclass(obj) else getattr(obj, "__doc__", None)
    doc = (doc or "").strip()
    if not doc or doc.startswith(f"{getattr(obj, '__name__', '')}(") or isinstance(obj, property):
        return ""
    return doc.split("\n")[0].strip()


def _kind(cls: type) -> str:
    if inspect.isabstract(cls):
        return "abstract"
    if issubclass(cls, Enum):
        return "enum"
    if is_dataclass(cls):
        return "dataclass"
    return "class"


class ArchitectureInspector:
    def __init__(self) -> None:
        self.modules = import_all()

    # --- clases ---------------------------------------------------------
    def classes(self) -> list[type]:
        found: dict[str, type] = {}
        for module in self.modules:
            for _, cls in inspect.getmembers(module, inspect.isclass):
                if cls.__module__ == module.__name__:
                    found[f"{cls.__module__}.{cls.__qualname__}"] = cls
        return sorted(found.values(), key=lambda c: (c.__module__, c.__qualname__))

    def tree(self, root: type) -> dict:
        children = sorted(
            (c for c in root.__subclasses__() if c.__module__.startswith("gaitguard")), key=lambda c: c.__name__
        )
        abstract_methods = sorted(getattr(root, "__abstractmethods__", ()))
        doc = first_doc(root)
        return {
            "name": root.__name__, "module": root.__module__.removeprefix("gaitguard."), "kind": _kind(root),
            "doc": doc, "abstract_methods": abstract_methods,
            "mro": [c.__name__ for c in root.__mro__[1:-1]],
            "children": [self.tree(c) for c in children],
        }

    def trees(self) -> list[dict]:
        return [self.tree(resolve(path)) for path in _ROOTS]

    # --- plugins --------------------------------------------------------
    @staticmethod
    def registries() -> list[dict]:
        from .context.detector import CONTEXT_DETECTORS
        from .data.base import DATA_SOURCES
        from .models.base import MODELS
        from .processing.base import STEPS
        from .storage.base import REPOSITORIES

        out = []
        for registry in (MODELS, STEPS, DATA_SOURCES, CONTEXT_DETECTORS, REPOSITORIES):
            out.append({
                "kind": registry.kind,
                "plugins": [{"name": n, "class": c.__name__, "doc": first_doc(c)}
                            for n, c in registry.items()],
            })
        return out

    # --- cifras ---------------------------------------------------------
    def stats(self) -> dict:
        classes = self.classes()
        kinds = [_kind(c) for c in classes]
        root = Path(gaitguard.__file__).parent
        lines = sum(len(p.read_text(encoding="utf-8").splitlines()) for p in root.rglob("*.py")
                    if "static" not in p.parts)
        return {
            "modules": len(self.modules), "classes": len(classes), "abstract": kinds.count("abstract"),
            "dataclasses": kinds.count("dataclass"), "enums": kinds.count("enum"),
            "mixins": sum(1 for c in classes if issubclass(c, DictSerializable) and c is not DictSerializable),
            "lines": lines,
        }

    # --- documentación viva ---------------------------------------------
    @staticmethod
    def _describe_ref(path: str) -> dict:
        obj = resolve(path)
        doc = first_doc(obj)
        file = path.split(".")
        # el archivo es el modulo más largo que existe
        for cut in range(len(file), 0, -1):
            try:
                module = importlib.import_module(".".join(file[:cut]))
                break
            except ModuleNotFoundError:
                continue
        return {"ref": path.removeprefix("gaitguard."), "file": module.__name__.removeprefix("gaitguard.").replace(".", "/") + ".py", "doc": doc}

    def report(self) -> dict:
        return {
            "stats": self.stats(),
            "concepts": [{"name": c.name, "idea": c.idea, "refs": [self._describe_ref(r) for r in c.refs]} for c in CONCEPTS],
            "patterns": [{"name": p.name, "purpose": p.purpose, "refs": [self._describe_ref(r) for r in p.refs]} for p in PATTERNS],
            "registries": self.registries(),
            "trees": self.trees(),
        }
