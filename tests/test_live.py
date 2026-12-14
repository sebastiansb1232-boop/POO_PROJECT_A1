import numpy as np
import pytest

from gaitguard import Context, Placement, Scenario, SyntheticGaitSource, Terrain
from gaitguard.exceptions import ProtocolError
from gaitguard.live import LiveSession, LiveStatus, SensorBatch

POCKET_FLAT = Context(Placement.POCKET, Terrain.FLAT)


def stream(session, level, seconds, t0, seed):
    """Alimenta la sesion con la marcha simulada, en trozos de 0.25 s como un navegador."""
    source = SyntheticGaitSource(Scenario())
    rec = source.simulate(0, POCKET_FLAT, level, seconds, np.random.default_rng(seed))
    t = t0 + np.arange(len(rec.signal)) / rec.fs
    results, chunk = [], 12
    for i in range(0, len(t), chunk):
        results += session.push(t[i : i + chunk], rec.signal[i : i + chunk])
    return results, t[-1]


@pytest.fixture(scope="module")
def run():
    session = LiveSession()
    healthy, t_end = stream(session, 0.0, 240, 0.0, seed=1)
    limping, _ = stream(session, 0.8, 60, t_end + 0.02, seed=2)
    return healthy, limping


def test_session_calibrates_then_scores(run):
    healthy, _ = run
    statuses = [r.status for r in healthy]
    assert statuses[0] == LiveStatus.CALIBRATING
    assert LiveStatus.SCORING in statuses
    first_scored = statuses.index(LiveStatus.SCORING)
    assert all(s == LiveStatus.CALIBRATING for s in statuses[:first_scored])
    assert healthy[first_scored - 1].progress == 1.0


def test_healthy_gait_stays_normal_and_limp_is_flagged(run):
    healthy, limping = run
    scored = [r for r in healthy if r.status == LiveStatus.SCORING]
    assert np.median([r.z_smooth for r in scored]) < 2.5
    assert limping[-1].level == "alert"
    assert limping[-1].z_smooth > 3 * max(np.median([r.z_smooth for r in scored]), 1.0)
    assert limping[-1].drivers  # explica que cambio


def test_standing_still_is_idle():
    session = LiveSession()
    t = np.arange(0, 12, 0.02)
    still = np.column_stack([np.zeros_like(t), np.full_like(t, 9.81), np.zeros_like(t)])
    results = session.push(t, still + np.random.default_rng(0).normal(0, 0.02, still.shape))
    assert results and all(r.status == LiveStatus.IDLE for r in results)


def test_gap_in_data_does_not_crash_and_session_recovers():
    session = LiveSession()
    _, t_end = stream(session, 0.0, 30, 0.0, seed=3)
    results, _ = stream(session, 0.0, 30, t_end + 120.0, seed=4)  # el navegador se durmio 2 minutos
    assert results


def test_reset_clears_calibration(run):
    session = LiveSession()
    stream(session, 0.0, 200, 0.0, seed=1)
    session.reset()
    results, _ = stream(session, 0.0, 20, 0.0, seed=5)
    assert all(r.status == LiveStatus.CALIBRATING for r in results)


@pytest.mark.parametrize(
    "message",
    [
        {"t": [0, 1], "x": [1], "y": [1, 2], "z": [1, 2]},
        {"t": [], "x": [], "y": [], "z": []},
        {"t": [0], "x": ["a"], "y": [0], "z": [0]},
        {"t": [0.0], "x": [float("inf")], "y": [0], "z": [0]},
        {"x": [0], "y": [0], "z": [0]},
    ],
)
def test_protocol_rejects_bad_batches(message):
    with pytest.raises(ProtocolError):
        SensorBatch.from_message(message, max_samples=100)


def test_protocol_rejects_oversized_batch():
    n = 101
    with pytest.raises(ProtocolError):
        SensorBatch.from_message({"t": [0.0] * n, "x": [0.0] * n, "y": [0.0] * n, "z": [0.0] * n}, 100)
