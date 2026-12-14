"""Evaluación con verdad conocida: cuantos deterioros se detectan, cuanto
tardan y cuántas falsas alertas hay, promediando varias semillas.

Cada (configuración, semilla) es un trabajo independiente, asi que se reparte
entre procesos sin coordinación.
"""
from __future__ import annotations

import statistics
from dataclasses import dataclass
from typing import Iterable, Sequence

from gaitguard.config import Settings
from gaitguard.data import FleetSource, Scenario
from gaitguard.domain import DayReport, Severity
from gaitguard.engine import StreamEngine, make_executor
from gaitguard.fleet import FleetMonitor


@dataclass(frozen=True)
class EvalCase:
    label: str
    settings: Settings


@dataclass(frozen=True)
class SubjectOutcome:
    subject_id: str
    drifting: bool
    detect_day: int | None   # primer ALERT desde que empieza la deriva (solo si deriva)
    premature_alert: bool    # ALERT antes de la deriva, o cualquier ALERT en un sujeto sano
    false_watch_days: int    # días con WATCH o más antes de la deriva (o cualquiera si es sano)


def summarize_subject(
    reports: Iterable[DayReport], subject_id: str, drifting: bool, drift_start: int
) -> SubjectOutcome:
    own = [r for r in reports if r.subject_id == subject_id]
    limit = drift_start if drifting else float("inf")
    alert_days = sorted({r.day for r in own if r.severity >= Severity.ALERT})
    watch_days = {r.day for r in own if r.severity >= Severity.WATCH and r.day < limit}
    return SubjectOutcome(
        subject_id=subject_id,
        drifting=drifting,
        detect_day=next((d for d in alert_days if d >= drift_start), None) if drifting else None,
        premature_alert=any(d < limit for d in alert_days),
        false_watch_days=len(watch_days),
    )


@dataclass(frozen=True)
class EvaluationResult:
    label: str
    outcomes: tuple[SubjectOutcome, ...]
    drift_start: int

    @property
    def _drifting(self) -> list[SubjectOutcome]:
        return [o for o in self.outcomes if o.drifting]

    @property
    def detection_rate(self) -> float:
        drifting = self._drifting
        return sum(o.detect_day is not None for o in drifting) / len(drifting) if drifting else float("nan")

    @property
    def median_delay(self) -> float | None:
        delays = [o.detect_day - self.drift_start for o in self._drifting if o.detect_day is not None]
        return statistics.median(delays) if delays else None

    @property
    def false_alert_rate(self) -> float:
        return sum(o.premature_alert for o in self.outcomes) / len(self.outcomes)

    @property
    def false_watch_mean(self) -> float:
        return statistics.fmean(o.false_watch_days for o in self.outcomes)


def _run_job(job: tuple[EvalCase, Scenario, int, float, int]) -> tuple[str, list[SubjectOutcome]]:
    case, scenario, n_subjects, drifting_fraction, seed = job
    source = FleetSource(n_subjects, scenario, drifting_fraction, seed)
    reports = StreamEngine(FleetMonitor(case.settings), workers=0).run(source)
    outcomes = [
        summarize_subject(reports, f"sub-{i:02d}", f"sub-{i:02d}" in source.drifting, scenario.drift_start)
        for i in range(n_subjects)
    ]
    return case.label, outcomes


class Evaluator:
    def __init__(
        self,
        scenario: Scenario,
        n_subjects: int = 4,
        drifting_fraction: float = 0.5,
        seeds: Sequence[int] = (0, 1, 2),
        workers: int | None = None,
    ) -> None:
        self.scenario = scenario
        self.n_subjects = n_subjects
        self.drifting_fraction = drifting_fraction
        self.seeds = tuple(seeds)
        self.workers = workers

    def run(self, cases: Sequence[EvalCase]) -> list[EvaluationResult]:
        jobs = [
            (case, self.scenario, self.n_subjects, self.drifting_fraction, seed)
            for case in cases
            for seed in self.seeds
        ]
        with make_executor(self.workers) as pool:
            futures = [pool.submit(_run_job, job) for job in jobs]
            done = [future.result() for future in futures]
        merged: dict[str, list[SubjectOutcome]] = {case.label: [] for case in cases}
        for label, outcomes in done:
            merged[label].extend(outcomes)
        return [EvaluationResult(label, tuple(o), self.scenario.drift_start) for label, o in merged.items()]


def format_table(results: Sequence[EvaluationResult]) -> str:
    header = f"{'configuración':<26}{'detección':>10}{'retraso(d)':>12}{'falsa alerta':>14}{'falsas vig./suj.':>18}"
    lines = [header, "-" * len(header)]
    for r in results:
        delay = "n/a" if r.median_delay is None else f"{r.median_delay:.0f}"
        lines.append(
            f"{r.label:<26}{r.detection_rate:>10.0%}{delay:>12}{r.false_alert_rate:>14.0%}{r.false_watch_mean:>18.2f}"
        )
    return "\n".join(lines)
