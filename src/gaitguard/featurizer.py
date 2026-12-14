"""Etapa sin estado: grabaciones de un día -> características por contexto.

Es una función pura sobre datos, asi que se puede ejecutar en cualquier
proceso. El monitor secuencial y los workers del motor paralelo comparten
exactamente esta misma función.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Sequence

import numpy as np

from .domain import DayFeatures, Recording
from .processing import Pipeline


def featurize_recordings(pipeline: Pipeline, recordings: Sequence[Recording]) -> DayFeatures:
    if not recordings:
        raise ValueError("se necesita al menos una grabación")
    subject_id, day = recordings[0].subject_id, recordings[0].day
    rows: dict = defaultdict(list)
    for recording in recordings:
        if (recording.subject_id, recording.day) != (subject_id, day):
            raise ValueError("todas las grabaciones deben ser del mismo sujeto y día")
        for window in pipeline(recording):
            rows[window.context].append(window.features)
    return DayFeatures(subject_id, day, {ctx: np.vstack(r) for ctx, r in rows.items()})
