import pytest

from gaitguard import (
    Context, GaitMonitor, MemoryNotifier, Placement, Scenario, Settings, Severity,
    SyntheticGaitSource, Terrain,
)

POCKET_FLAT = Context(Placement.POCKET, Terrain.FLAT)


def run(scenario, settings=None):
    monitor = GaitMonitor(settings)
    memory = MemoryNotifier()
    monitor.bus.subscribe(memory)
    reports = monitor.run(SyntheticGaitSource(scenario))
    return reports, memory.alerts


@pytest.fixture(scope="module")
def drift_run():
    scenario = Scenario()
    return scenario, *run(scenario)


def test_drift_is_alerted_inside_the_drift_period(drift_run):
    scenario, reports, _ = drift_run
    alert_days = [r.day for r in reports if r.context == POCKET_FLAT and r.severity == Severity.ALERT]
    assert alert_days, "la deriva no fue detectada"
    assert scenario.drift_start < min(alert_days) <= scenario.drift_end


def test_no_false_watch_before_drift_starts(drift_run):
    scenario, reports, _ = drift_run
    early = [r for r in reports if r.day < scenario.drift_start and r.severity >= Severity.WATCH]
    assert early == []


def test_adaptive_only_detector_is_blind_to_slow_drift(drift_run):
    settings = Settings()
    _, reports, _ = drift_run
    fast = [r.fast_index for r in reports if r.fast_index is not None]
    assert max(fast) < settings.drift.alert_z


def test_isolated_bad_day_is_flagged_as_acute(drift_run):
    scenario, reports, alerts = drift_run
    acute_days = {r.day for r in reports if r.acute and r.day < scenario.drift_start}
    assert set(scenario.acute_days) <= acute_days
    assert any(a.day in scenario.acute_days and "aislado" in a.message for a in alerts)


def test_healthy_walker_never_triggers_anything():
    scenario = Scenario(max_deterioration=0.0, acute_days=())
    reports, alerts = run(scenario)
    assert alerts == []
    assert all(r.severity <= Severity.NORMAL for r in reports)


def test_reports_are_calibrating_until_baseline_is_ready(drift_run):
    _, reports, _ = drift_run
    first = [r for r in reports if r.context == POCKET_FLAT][0]
    assert first.severity == Severity.CALIBRATING and first.z_slow is None
