"""Genera los diagramas de clases UML (Mermaid) leyendo el código con ``inspect``.

    py scripts/uml.py

Los métodos, atributos y la herencia salen del código real; solo las asociaciones
(quién contiene a quién) se declaran aquí, porque Python no las tipa de forma explícita.
Escribe docs/diagramas/*.mmd, que GitHub dibuja solo al abrir docs/03-diseno.md.
"""
from __future__ import annotations

import inspect
from dataclasses import MISSING, fields, is_dataclass
from enum import Enum
from pathlib import Path

from gaitguard.introspection import resolve

DUNDERS = {"__call__", "__len__", "__iter__", "__mul__", "__contains__", "__enter__", "__exit__", "__str__"}

DIAGRAMS: dict[str, dict] = {
    "clases-nucleo": {
        "title": "Núcleo de análisis",
        "classes": [
            "registry.Registry", "config.Settings", "domain.Context", "domain.Severity", "domain.Recording",
            "domain.DayReport", "mixins.DictSerializable",
            "data.base.DataSource", "data.synthetic.SyntheticGaitSource", "data.fleet.FleetSource",
            "processing.base.PipelineStep", "processing.base.WindowStep", "processing.steps.LowPassFilter",
            "processing.steps.Windower", "processing.steps.ContextAnnotator", "processing.steps.FeatureExtractor",
            "processing.pipeline.Pipeline",
            "models.base.AnomalyModel", "models.pca.PCAMonitorModel", "models.iforest.IsolationForestModel",
            "models.autoencoder.AutoencoderModel", "models.ensemble.EnsembleModel",
            "drift.reference.Reference", "drift.baseline.ContextBaseline", "drift.analyzer.DriftAnalyzer",
            "drift.attribution.FeatureAttribution", "monitor.GaitMonitor",
        ],
        "links": [
            ("monitor.GaitMonitor", "*--", "drift.baseline.ContextBaseline", "1 por contexto"),
            ("monitor.GaitMonitor", "*--", "drift.analyzer.DriftAnalyzer", "1 por contexto"),
            ("monitor.GaitMonitor", "o--", "processing.pipeline.Pipeline", ""),
            ("monitor.GaitMonitor", "..>", "data.base.DataSource", "lee"),
            ("monitor.GaitMonitor", "..>", "domain.DayReport", "produce"),
            ("monitor.GaitMonitor", "o--", "config.Settings", ""),
            ("processing.pipeline.Pipeline", "o--", "processing.base.PipelineStep", "pasos"),
            ("drift.baseline.ContextBaseline", "*--", "drift.reference.Reference", "lenta + rápida"),
            ("drift.baseline.ContextBaseline", "*--", "drift.attribution.FeatureAttribution", ""),
            ("drift.reference.Reference", "o--", "models.base.AnomalyModel", "modelo"),
            ("models.ensemble.EnsembleModel", "o--", "models.base.AnomalyModel", "miembros"),
            ("registry.Registry", "..>", "models.base.AnomalyModel", "crea"),
            ("domain.DayReport", "--", "domain.Context", ""),
            ("domain.DayReport", "--", "domain.Severity", ""),
            ("data.base.DataSource", "..>", "domain.Recording", "produce"),
        ],
    },
    "clases-plataforma": {
        "title": "Plataforma: alertas, almacenamiento, tiempo real y web",
        "classes": [
            "alerts.Alert", "alerts.Notifier", "alerts.ConsoleNotifier", "alerts.MemoryNotifier",
            "alerts.CallbackNotifier", "alerts.MinSeverityNotifier", "alerts.AlertBus",
            "storage.base.Repository", "storage.memory.InMemoryRepository", "storage.sqlite.SqliteRepository",
            "storage.records.SessionRecord",
            "live.session.LiveSession", "live.session.LiveResult", "live.tracker.SessionTracker",
            "live.tracker.SessionEvent", "web.app.LiveConnection",
            "simulation.SimulationService", "simulation.SimulationRequest", "simulation.SimulationResult",
            "introspection.ArchitectureInspector", "engine.StreamEngine", "fleet.FleetMonitor",
            "exceptions.GaitGuardError", "exceptions.StorageError", "exceptions.SimulationError",
        ],
        "links": [
            ("alerts.AlertBus", "o--", "alerts.Notifier", "suscriptores"),
            ("alerts.MinSeverityNotifier", "o--", "alerts.Notifier", "envuelve"),
            ("alerts.AlertBus", "..>", "alerts.Alert", "publica"),
            ("web.app.LiveConnection", "*--", "live.session.LiveSession", ""),
            ("web.app.LiveConnection", "*--", "live.tracker.SessionTracker", ""),
            ("web.app.LiveConnection", "o--", "storage.base.Repository", "guarda en"),
            ("live.session.LiveSession", "..>", "live.session.LiveResult", "produce"),
            ("live.tracker.SessionTracker", "..>", "live.tracker.SessionEvent", "emite"),
            ("live.tracker.SessionTracker", "..>", "storage.records.SessionRecord", "resume en"),
            ("storage.base.Repository", "..>", "storage.records.SessionRecord", "guarda"),
            ("simulation.SimulationService", "..>", "simulation.SimulationRequest", "recibe"),
            ("simulation.SimulationService", "..>", "simulation.SimulationResult", "devuelve"),
            ("engine.StreamEngine", "o--", "fleet.FleetMonitor", ""),
            ("storage.sqlite.SqliteRepository", "..>", "exceptions.StorageError", "lanza"),
            ("simulation.SimulationRequest", "..>", "exceptions.SimulationError", "lanza"),
        ],
    },
}


def node_id(path: str) -> str:
    return path.split(".")[-1]


def stereotype(cls: type) -> str | None:
    if issubclass(cls, Enum):
        return "enumeration"
    if inspect.isabstract(cls) or cls.__name__ in {"Repository", "Notifier", "DataSource"}:
        return "abstract"
    if is_dataclass(cls):
        return "dataclass"
    return None


def short_type(annotation) -> str:
    text = annotation if isinstance(annotation, str) else getattr(annotation, "__name__", str(annotation))
    for old, new in (("tuple[FeatureShift, ...]", "tuple"), ("np.ndarray", "ndarray"), (" | None", "?"),
                     ("typing.", ""), ("dict[str, list[DayReport]]", "dict")):
        text = text.replace(old, new)
    optional = text.endswith("?")
    text = text.rstrip("?").split("[")[0].split(".")[-1]       # "list[dict[str, Any]]" -> "list"
    return text + ("?" if optional else "")


def members(cls: type) -> list[str]:
    lines: list[str] = []
    if is_dataclass(cls):
        for f in fields(cls):
            lines.append(f"+{short_type(f.type)} {f.name}")
    elif issubclass(cls, Enum):
        lines += [m.name for m in cls][:5]
        return lines
    abstract = getattr(cls, "__abstractmethods__", frozenset())
    for name, value in cls.__dict__.items():
        if name.startswith("__") and name not in DUNDERS:
            continue
        if name.startswith("__") is False and name.startswith("_") and name not in abstract and name != "_validate":
            continue
        func = value.__func__ if isinstance(value, (classmethod, staticmethod)) else value
        if isinstance(value, property):
            lines.append(f"+{name}")
            continue
        if not inspect.isfunction(func):
            continue
        params = [p for p in inspect.signature(func).parameters if p not in ("self", "cls")]
        visibility = "#" if name.startswith("_") and not name.startswith("__") else "+"
        suffix = "*" if name in abstract else ("$" if isinstance(value, (classmethod, staticmethod)) else "")
        lines.append(f"{visibility}{name}({', '.join(params[:3])}){suffix}")
    return lines[:9]


def build(spec: dict) -> str:
    classes = {path: resolve("gaitguard." + path) for path in spec["classes"]}
    out = ["classDiagram", "  direction LR"]
    for path, cls in classes.items():
        out.append(f"  class {node_id(path)} {{")
        kind = stereotype(cls)
        if kind:
            out.append(f"    <<{kind}>>")
        out += [f"    {m}" for m in members(cls)]
        out.append("  }")
    by_class = {cls: path for path, cls in classes.items()}
    for path, cls in classes.items():
        for base in cls.__bases__:
            if base in by_class:
                out.append(f"  {node_id(by_class[base])} <|-- {node_id(path)}")
    for a, arrow, b, label in spec["links"]:
        out.append(f"  {node_id(a)} {arrow} {node_id(b)}" + (f" : {label}" if label else ""))
    return "\n".join(out) + "\n"


def inject(document: Path, name: str, diagram: str) -> None:
    """Reemplaza lo que haya entre <!-- uml:NOMBRE --> y <!-- /uml --> por el diagrama."""
    text = document.read_text(encoding="utf-8")
    start, end = f"<!-- uml:{name} -->", "<!-- /uml -->"
    head, rest = text.split(start, 1)
    _, tail = rest.split(end, 1)
    document.write_text(f"{head}{start}\n```mermaid\n{diagram}```\n{end}{tail}", encoding="utf-8")


def main() -> None:
    docs = Path(__file__).resolve().parents[1] / "docs"
    (docs / "diagramas").mkdir(parents=True, exist_ok=True)
    for name, spec in DIAGRAMS.items():
        diagram = build(spec)
        (docs / "diagramas" / f"{name}.mmd").write_text(diagram, encoding="utf-8")
        inject(docs / "03-diseno.md", name, diagram)
        print(f"escrito docs/diagramas/{name}.mmd ({len(spec['classes'])} clases) e insertado en 03-diseno.md")


if __name__ == "__main__":
    main()
