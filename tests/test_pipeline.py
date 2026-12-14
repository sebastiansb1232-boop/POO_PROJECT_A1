import numpy as np
import pytest

from gaitguard import Scenario, SyntheticGaitSource
from gaitguard.domain import Recording
from gaitguard.processing import FEATURE_NAMES, Pipeline, default_pipeline


@pytest.fixture(scope="module")
def healthy_windows():
    """Dos dias sanos, todos los contextos, ya procesados por la pipeline."""
    source = SyntheticGaitSource(Scenario(n_days=2, acute_days=(), max_deterioration=0.0))
    pipeline = default_pipeline()
    return [w for rec in source for w in pipeline(rec)]


def test_features_have_expected_shape_and_are_finite(healthy_windows):
    assert healthy_windows
    for w in healthy_windows:
        assert w.features.shape == (len(FEATURE_NAMES),)
        assert np.isfinite(w.features).all()


def test_context_detector_recovers_true_context(healthy_windows):
    hits = [w.context == w.true_context for w in healthy_windows]
    assert np.mean(hits) >= 0.95


def test_pipeline_from_spec_builds_and_runs():
    pipeline = Pipeline.from_spec(
        [{"name": "lowpass", "cutoff_hz": 10}, {"name": "windower", "window_s": 2.0, "overlap": 0.0}]
    )
    recording = Recording(np.zeros((500, 3)), fs=50.0, day=0)
    windows = pipeline(recording)
    assert len(windows) == 5
    assert windows[0].data.shape == (100, 3)


def test_recording_rejects_wrong_shape():
    with pytest.raises(ValueError):
        Recording(np.zeros((10, 2)), fs=50.0, day=0)
