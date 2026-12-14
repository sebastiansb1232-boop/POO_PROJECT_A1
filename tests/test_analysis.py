import numpy as np
import pytest

from gaitguard import Context, DayReport, Placement, Severity, Terrain
from gaitguard.analysis import EvaluationResult, SubjectOutcome, format_table
from gaitguard.analysis.evaluation import summarize_subject
from gaitguard.drift import FeatureAttribution
from gaitguard.models import MODELS

CTX = Context(Placement.POCKET, Terrain.FLAT)


def report(subject, day, severity):
    return DayReport(day=day, context=CTX, n_windows=50, severity=severity, subject_id=subject)


def test_drifting_subject_detected_after_start_and_premature_alert_flagged():
    reports = [report("a", 5, Severity.ALERT), report("a", 22, Severity.WATCH), report("a", 30, Severity.ALERT)]
    outcome = summarize_subject(reports, "a", drifting=True, drift_start=20)
    assert outcome.detect_day == 30 and outcome.premature_alert and outcome.false_watch_days == 1


def test_healthy_subject_any_alert_is_a_false_alert():
    outcome = summarize_subject([report("h", 40, Severity.ALERT)], "h", drifting=False, drift_start=20)
    assert outcome.premature_alert and outcome.detect_day is None


def test_other_subjects_do_not_leak_into_the_summary():
    reports = [report("a", 30, Severity.ALERT), report("b", 31, Severity.ALERT)]
    assert summarize_subject(reports, "a", True, 20).detect_day == 30


def test_evaluation_result_metrics_and_table():
    outcomes = (
        SubjectOutcome("a", True, 30, False, 0),
        SubjectOutcome("b", True, None, False, 2),
        SubjectOutcome("c", False, None, True, 4),
        SubjectOutcome("d", False, None, False, 0),
    )
    result = EvaluationResult("demo", outcomes, drift_start=20)
    assert result.detection_rate == 0.5 and result.median_delay == 10
    assert result.false_alert_rate == 0.25 and result.false_watch_mean == 1.5
    assert "demo" in format_table([result])


def test_attribution_names_the_feature_that_moved():
    rng = np.random.default_rng(0)
    calibration = rng.normal(size=(300, 10))
    attribution = FeatureAttribution().fit(calibration)
    today = rng.normal(size=(60, 10))
    today[:, 3] += 4.0
    top = attribution.explain(today)
    assert top[0].name == "step_regularity" and top[0].shift > 3
    assert len(top) == 3


def test_attribution_falls_back_to_generic_names_for_unknown_width():
    X = np.random.default_rng(1).normal(size=(50, 4))
    assert FeatureAttribution().fit(X).explain(X + 1)[0].name.startswith("f")


@pytest.mark.parametrize("name", ["iforest", "ensemble"])
def test_new_models_score_shifted_data_higher(name):
    rng = np.random.default_rng(2)
    data = rng.normal(size=(500, 6)) @ rng.normal(size=(6, 6))
    model = MODELS.create(name).fit(data[:350])
    normal, shifted = model.score(data[350:]), model.score(data[350:] + 4.0)
    assert np.median(shifted) > np.percentile(normal, 95)
    assert np.isfinite(normal).all() and (normal > 0).all()
