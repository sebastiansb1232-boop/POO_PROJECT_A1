"""Orquestador de un sujeto: contexto, doble línea base, análisis y alertas."""
from __future__ import annotations

from collections import defaultdict
from itertools import groupby
from operator import attrgetter

import numpy as np

from .alerts import Alert, AlertBus
from .config import Settings
from .data.base import DataSource
from .domain import Context, DayFeatures, DayReport, Recording, Severity
from .drift import ContextBaseline, DriftAnalyzer
from .featurizer import featurize_recordings
from .processing import Pipeline, default_pipeline


class GaitMonitor:
    """Etapa con estado de un sujeto. La parte costosa y sin estado
    (``featurize_recordings``) vive aparte para poder paralelizarla."""

    def __init__(
        self,
        settings: Settings | None = None,
        pipeline: Pipeline | None = None,
        bus: AlertBus | None = None,
    ) -> None:
        self.settings = settings or Settings()
        self.pipeline = pipeline or default_pipeline(self.settings.signal)
        self.bus = bus or AlertBus()
        self._baselines: dict[Context, ContextBaseline] = defaultdict(
            lambda: ContextBaseline(self.settings.baseline)
        )
        self._analyzers: dict[Context, DriftAnalyzer] = defaultdict(
            lambda: DriftAnalyzer(self.settings.drift)
        )
        self._last_severity: dict[Context, Severity] = defaultdict(lambda: Severity.CALIBRATING)

    def run(self, source: DataSource) -> list[DayReport]:
        reports: list[DayReport] = []
        for _, group in groupby(source.recordings(), key=attrgetter("day")):
            reports.extend(self.process_day(list(group)))
        return reports

    def process_day(self, recordings: list[Recording]) -> list[DayReport]:
        return self.observe(featurize_recordings(self.pipeline, recordings))

    def observe(self, features: DayFeatures) -> list[DayReport]:
        ordered = sorted(features.by_context.items(), key=lambda item: str(item[0]))
        reports = (self._observe(features, context, X) for context, X in ordered)
        return [r for r in reports if r is not None]

    def _observe(self, features: DayFeatures, context: Context, X: np.ndarray) -> DayReport | None:
        if len(X) < self.settings.baseline.min_day_windows:
            return None
        base = {"day": features.day, "context": context, "n_windows": len(X), "subject_id": features.subject_id}
        scores = self._baselines[context].observe(X)
        if scores is None:
            report = DayReport(severity=Severity.CALIBRATING, **base)
        else:
            a = self._analyzers[context].update(scores)
            report = DayReport(
                severity=a.severity, z_slow=scores.slow, z_fast=scores.fast,
                drift_index=a.drift_index, fast_index=a.fast_index, trend=a.trend,
                acute=a.acute, drivers=scores.drivers, **base,
            )
        self._publish_if_needed(report)
        return report

    def _publish_if_needed(self, report: DayReport) -> None:
        previous = self._last_severity[report.context]
        self._last_severity[report.context] = report.severity
        causes = ", ".join(str(d) for d in report.drivers)
        if report.severity >= Severity.WATCH and report.severity > previous:
            message = (
                f"deriva sostenida: índice {report.drift_index:.2f}, "
                f"tendencia {report.trend:+.3f} z/día; causas: {causes}"
            )
            severity = report.severity
        elif report.acute:
            message, severity = f"día anómalo aislado; causas: {causes}", Severity.WATCH
        else:
            return
        self.bus.publish(Alert(report.day, report.context, severity, message, report.subject_id))
