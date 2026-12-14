from gaitguard.config import DriftConfig
from gaitguard.domain import Severity
from gaitguard.drift import DayScores, DriftAnalyzer


def feed(analyzer, slow_values, fast=0.0):
    return [analyzer.update(DayScores(slow=s, fast=fast)) for s in slow_values]


def test_single_spike_is_acute_but_not_drift():
    results = feed(DriftAnalyzer(DriftConfig()), [0.1] * 10 + [8.0] + [0.1] * 3)
    assert max(r.severity for r in results) == Severity.NORMAL
    analyzer = DriftAnalyzer(DriftConfig())
    feed(analyzer, [0.1] * 10)
    assert analyzer.update(DayScores(slow=8.0, fast=8.0)).acute


def test_sustained_rise_reaches_alert():
    results = feed(DriftAnalyzer(DriftConfig()), [0.1] * 10 + [0.3 * i for i in range(1, 25)])
    severities = [r.severity for r in results]
    assert severities[-1] == Severity.ALERT
    assert Severity.WATCH in severities  # pasa por vigilancia antes de alertar
    assert results[-1].trend > 0


def test_alert_persists_when_drift_plateaus():
    results = feed(DriftAnalyzer(DriftConfig()), [0.1] * 10 + [4.0] * 15)
    assert results[-1].severity == Severity.ALERT


def test_fast_index_tracks_adaptive_only_detector():
    analyzer = DriftAnalyzer(DriftConfig())
    results = [analyzer.update(DayScores(slow=5.0, fast=0.0)) for _ in range(10)]
    assert results[-1].fast_index == 0.0 and results[-1].drift_index == 5.0
