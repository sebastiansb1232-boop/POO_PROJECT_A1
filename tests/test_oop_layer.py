"""Pruebas de la capa de POO: dominio, mixins, alertas, almacenamiento, rastreador, introspeccion."""
import json

import pytest

from gaitguard import Alert, AlertBus, Context, MemoryNotifier, Placement, Severity, Terrain
from gaitguard.alerts import CallbackNotifier, MinSeverityNotifier
from gaitguard.domain import DayReport, FeatureShift, Recording
from gaitguard.exceptions import GaitGuardError, SimulationError, StorageError
from gaitguard.introspection import CONCEPTS, PATTERNS, ArchitectureInspector, first_doc, resolve
from gaitguard.live import LiveResult, LiveStatus, SessionTracker
from gaitguard.simulation import SimulationRequest, SimulationService
from gaitguard.storage import REPOSITORIES, InMemoryRepository, SessionRecord, SqliteRepository

import numpy as np


# ---------------------------------------------------------------- dominio y mixins
def test_context_roundtrip_and_ordering():
    ctx = Context(Placement.HAND, Terrain.STAIRS)
    assert Context.parse(str(ctx)) == ctx
    assert sorted([Context(Placement.POCKET, Terrain.FLAT), Context(Placement.BAG, Terrain.FLAT)])[0].placement is Placement.BAG
    with pytest.raises(ValueError):
        Context.parse("nada")


def test_severity_is_ordered_and_labelled():
    assert Severity.ALERT > Severity.WATCH > Severity.NORMAL
    assert Severity.WATCH.label == "vigilancia"


def test_recording_len_and_duration():
    rec = Recording(np.zeros((100, 3)), fs=50.0, day=0)
    assert len(rec) == 100 and rec.duration_s == pytest.approx(2.0)


def test_mixin_to_dict_is_json_ready():
    report = DayReport(day=3, context=Context(Placement.POCKET, Terrain.FLAT), n_windows=12, severity=Severity.ALERT,
                       z_slow=np.float64(2.345678), drivers=(FeatureShift("jerk_rms", -3.21),))
    data = report.to_dict()
    assert data["context"] == "pocket/flat" and data["severity"] == "ALERT" and data["z_slow"] == 2.3457
    assert data["drivers"] == [{"name": "jerk_rms", "shift": -3.21}]
    json.dumps(data)


# ---------------------------------------------------------------- alertas
def make_alert(severity):
    return Alert(1, Context(Placement.POCKET, Terrain.FLAT), severity, "m")


def test_decorator_and_adapter_notifiers():
    inner, received = MemoryNotifier(), []
    bus = AlertBus()
    bus.subscribe(MinSeverityNotifier(inner, Severity.ALERT))
    bus.subscribe(CallbackNotifier(received.append))
    bus.publish(make_alert(Severity.WATCH)); bus.publish(make_alert(Severity.ALERT))
    assert len(inner) == 1 and len(received) == 2 and len(bus) == 2
    bus.unsubscribe(bus._subscribers[0])
    assert len(bus) == 1
    assert "ALERT" in str(make_alert(Severity.ALERT))


# ---------------------------------------------------------------- almacenamiento
@pytest.fixture(params=["memory", "sqlite"])
def repo(request):
    repository = REPOSITORIES.create(request.param)
    yield repository
    if hasattr(repository, "close"):
        repository.close()


def test_repository_contract(repo):
    assert len(repo) == 0 and repo.get(1) is None
    first = repo.add(SessionRecord(peak_z=1.0, events=[{"a": 1}], timeline=[[0.0, 1.0]]))
    second = repo.add(SessionRecord(peak_z=2.0))
    assert (first.id, second.id) == (1, 2)
    assert [r.id for r in repo.list()] == [2, 1] and [r.id for r in repo] == [2, 1]
    assert repo.get(1).events == [{"a": 1}] and repo.get(1).timeline == [[0.0, 1.0]]
    assert len(repo) == 2 and len(repo.list(limit=1)) == 1
    repo.clear()
    assert len(repo) == 0


def test_sqlite_persists_between_connections(tmp_path):
    path = str(tmp_path / "s.db")
    with SqliteRepository(path) as repo:
        repo.add(SessionRecord(windows=7))
    with SqliteRepository(path) as repo:                     # otra conexion, mismo archivo
        assert repo.get(1).windows == 7


def test_sqlite_errors_become_storage_errors(tmp_path):
    repo = SqliteRepository(str(tmp_path / "s.db"))
    repo.close()
    with pytest.raises(GaitGuardError):
        repo.add(SessionRecord())
    assert issubclass(StorageError, GaitGuardError)


# ---------------------------------------------------------------- rastreador
def result(level, z=1.0, status=LiveStatus.SCORING, context="pocket/flat"):
    return LiveResult(status, context, 1.8, 1.0, z, z, level)


def test_tracker_counts_time_and_events():
    tracker = SessionTracker(hop_s=2.0)
    assert tracker.observe(result("normal", status=LiveStatus.CALIBRATING)) == []
    events = tracker.observe(result("normal")) + tracker.observe(result("watch", 3)) + tracker.observe(result("alert", 5))
    assert [e.kind for e in events] == ["calibrated", "level", "level"]
    record = tracker.to_record()
    assert len(tracker) == 4 and [e.level for e in tracker][-1] == "alert"
    assert record.peak_z == 5.0 and record.seconds_by_level == {"normal": 2.0, "watch": 2.0, "alert": 2.0}
    assert record.duration_s == 8.0


def test_tracker_downsamples_long_timeline():
    tracker = SessionTracker(hop_s=2.0)
    for _ in range(1000):
        tracker.observe(result("normal"))
    assert len(tracker.to_record().timeline) <= 500


# ---------------------------------------------------------------- simulacion
def test_simulation_request_validation():
    with pytest.raises(SimulationError):
        SimulationRequest(n_days=5)
    with pytest.raises(SimulationError):
        SimulationRequest(drift_start=30, drift_end=20)


def test_simulation_service_runs_and_caches():
    service = SimulationService()
    request = SimulationRequest(n_days=30, drift_start=15, drift_end=28, acute_day=None)
    result = service.run(request)
    assert service.run(request) is result                      # cache LRU
    assert set(result.series) and result.thresholds["alert"] == 2.0
    json.dumps(result.to_dict())


# ---------------------------------------------------------------- introspeccion
def test_every_concept_and_pattern_reference_resolves():
    for item in (*CONCEPTS, *PATTERNS):
        assert item.refs, item.name
        for ref in item.refs:
            assert resolve(ref) is not None, ref


def test_inspector_report_shape():
    report = ArchitectureInspector().report()
    assert report["stats"]["abstract"] >= 6 and report["stats"]["classes"] > 50
    models = next(t for t in report["trees"] if t["name"] == "AnomalyModel")
    assert {c["name"] for c in models["children"]} >= {"PCAMonitorModel", "IsolationForestModel", "EnsembleModel"}
    assert models["abstract_methods"] == ["_fit", "_score"]
    assert {r["kind"] for r in report["registries"]} >= {"modelo", "repositorio"}
    json.dumps(report)


def test_first_doc_ignores_inherited_and_generated_docs():
    from gaitguard.alerts import ConsoleNotifier
    assert first_doc(ConsoleNotifier) == ""            # hereda el de ABC, no el propio
    assert first_doc(Alert) == ""                      # docstring autogenerado por dataclass
