import numpy as np
import pytest

from gaitguard.drift import ContextBaseline, Reference
from gaitguard.config import BaselineConfig
from gaitguard.exceptions import InsufficientDataError, NotFittedError
from gaitguard.models import MODELS


@pytest.fixture
def normal_data():
    rng = np.random.default_rng(0)
    mixing = rng.normal(size=(6, 6))
    return rng.normal(size=(400, 6)) @ mixing


def test_pca_scores_shifted_data_higher(normal_data):
    model = MODELS.create("pca").fit(normal_data[:300])
    normal = model.score(normal_data[300:]).mean()
    shifted = model.score(normal_data[300:] + 3.0).mean()
    assert shifted > 3 * normal


def test_model_requires_fit_and_valid_input(normal_data):
    model = MODELS.create("pca")
    with pytest.raises(NotFittedError):
        model.score(normal_data)
    with pytest.raises(ValueError):
        model.fit(np.array([[1.0, np.nan]]))


def test_reference_needs_minimum_windows(normal_data):
    with pytest.raises(InsufficientDataError):
        Reference(min_windows=100).fit(normal_data[:10])


def test_reference_zscores_center_near_zero_on_normal_data(normal_data):
    reference = Reference().fit(normal_data[:300])
    assert abs(np.median(reference.zscores(normal_data[300:]))) < 1.0


def test_baseline_calibrates_then_scores(normal_data):
    cfg = BaselineConfig(calibration_windows=200, fast_days=3)
    baseline = ContextBaseline(cfg)
    assert baseline.observe(normal_data[:100]) is None
    assert not baseline.calibrated
    assert baseline.observe(normal_data[100:200]) is None
    assert baseline.calibrated
    scores = baseline.observe(normal_data[200:300])
    assert scores is not None and np.isfinite(scores.slow) and np.isfinite(scores.fast)


def test_fast_baseline_adapts_but_slow_does_not(normal_data):
    """Si los datos se desplazan para siempre, la rapida se acostumbra y la lenta no."""
    cfg = BaselineConfig(calibration_windows=200, fast_days=2, min_windows=40)
    baseline = ContextBaseline(cfg)
    baseline.observe(normal_data[:100])
    baseline.observe(normal_data[100:200])
    shifted = normal_data[200:300] + 4.0
    last = None
    for _ in range(6):
        last = baseline.observe(shifted)
    assert last.slow > 3
    assert last.fast < last.slow / 3


def test_autoencoder_reconstructs_normal_better_than_shifted(normal_data):
    model = MODELS.create("autoencoder").fit(normal_data[:300])
    normal = np.median(model.score(normal_data[300:]))
    shifted = np.median(model.score(normal_data[300:] + 3.0))
    assert shifted > 3 * normal
    assert model.loss_curve and model.loss_curve[-1] < model.loss_curve[0]


@pytest.mark.parametrize("name", ["pca", "iforest", "autoencoder", "ensemble"])
def test_every_registered_model_follows_the_same_contract(name, normal_data):
    """Polimorfismo: cualquier modelo del registro se usa igual."""
    scores = MODELS.create(name).fit(normal_data[:300]).score(normal_data[300:])
    assert scores.shape == (100,) and np.isfinite(scores).all()
