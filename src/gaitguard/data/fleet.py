from __future__ import annotations

from dataclasses import replace
from itertools import chain
from typing import Iterator

import numpy as np

from gaitguard.domain import Recording

from .base import DATA_SOURCES, DataSource
from .synthetic import Scenario, SubjectProfile, SyntheticGaitSource, between_subject_factors


@DATA_SOURCES.register("fleet")
class FleetSource(DataSource):
    """Varias personas simuladas, intercaladas día a día. Una fracción se
    deteriora (``drifting``) y el resto camina sano: sirve para medir tanto
    detección como falsas alertas."""

    def __init__(
        self,
        n_subjects: int = 6,
        scenario: Scenario | None = None,
        drifting_fraction: float = 0.5,
        seed: int = 0,
        fs: float = 50.0,
    ) -> None:
        scenario = scenario or Scenario()
        rng = np.random.default_rng(seed)
        n_drifting = round(n_subjects * drifting_fraction)
        self.drifting: set[str] = set()
        self._sources: list[SyntheticGaitSource] = []
        for i in range(n_subjects):
            subject_id = f"sub-{i:02d}"
            drifts = i < n_drifting
            if drifts:
                self.drifting.add(subject_id)
            profile = replace(SubjectProfile().apply(between_subject_factors(rng)), subject_id=subject_id)
            subject_scenario = replace(
                scenario,
                seed=int(rng.integers(2**31)),
                max_deterioration=scenario.max_deterioration if drifts else 0.0,
            )
            self._sources.append(SyntheticGaitSource(subject_scenario, profile, fs))
        self.scenario = scenario

    def recordings(self) -> Iterator[Recording]:
        for day_groups in zip(*(source.days() for source in self._sources)):
            yield from chain.from_iterable(day_groups)
