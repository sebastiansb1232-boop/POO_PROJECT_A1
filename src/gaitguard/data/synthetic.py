"""Simulador de marcha con contexto, días anómalos y deterioro progresivo.

Todo efecto (donde se lleva el telefono, escaleras, deterioro, variación
diaria) se expresa como un ``Factors`` multiplicativo: un solo mecanismo,
sin ramas especiales por efecto.
"""
from __future__ import annotations

from dataclasses import dataclass, fields, replace
from itertools import chain
from typing import Iterator

import numpy as np
from scipy.spatial.transform import Rotation

from gaitguard.domain import (
    PLACEMENT_GRAVITY_AXIS,
    Context,
    Placement,
    Recording,
    Terrain,
)

from .base import DATA_SOURCES, DataSource

_GRAVITY = 9.81
_EPS = 1e-9


@dataclass(frozen=True)
class Factors:
    """Multiplicadores sobre los parámetros de la marcha."""

    cadence: float = 1.0
    vertical: float = 1.0
    forward: float = 1.0
    lateral: float = 1.0
    asymmetry: float = 1.0
    jitter: float = 1.0
    noise: float = 1.0

    def __mul__(self, other: "Factors") -> "Factors":
        return Factors(**{f.name: getattr(self, f.name) * getattr(other, f.name) for f in fields(self)})


@dataclass(frozen=True)
class SubjectProfile:
    subject_id: str = "sub-01"
    cadence: float = 1.85     # pasos por segundo
    vertical: float = 3.0     # amplitud vertical (m/s^2)
    forward: float = 1.6
    lateral: float = 0.9
    asymmetry: float = 0.04
    jitter: float = 0.02      # variabilidad paso a paso
    noise: float = 0.25

    def apply(self, factors: Factors) -> "SubjectProfile":
        return replace(
            self,
            **{f.name: getattr(self, f.name) * getattr(factors, f.name) for f in fields(factors)},
        )


PLACEMENT_FACTORS = {
    Placement.POCKET: Factors(),
    Placement.HAND: Factors(vertical=0.55, forward=0.55, lateral=0.55, noise=1.4),
    Placement.BAG: Factors(vertical=0.75, forward=0.75, lateral=0.75, noise=1.2),
}
TERRAIN_FACTORS = {
    Terrain.FLAT: Factors(),
    Terrain.STAIRS: Factors(cadence=0.82, vertical=1.5, forward=0.6),
}


def deterioration_factors(level: float) -> Factors:
    """Efecto de un deterioro de 0 (sano) a 1 (marcado): pasos más cortos,
    más lentos, más asimétricos y más irregulares."""
    return Factors(
        cadence=1 - 0.12 * level,
        vertical=1 - 0.25 * level,
        forward=1 - 0.30 * level,
        lateral=1 + 0.40 * level,
        asymmetry=1 + 2.5 * level,
        jitter=1 + 3.0 * level,
    )


@dataclass(frozen=True)
class Scenario:
    n_days: int = 60
    drift_start: int = 25
    drift_end: int = 55
    max_deterioration: float = 0.6
    acute_days: tuple[int, ...] = (14,)
    acute_level: float = 0.9
    contexts: tuple[Context, ...] = (
        Context(Placement.POCKET, Terrain.FLAT),
        Context(Placement.POCKET, Terrain.STAIRS),
        Context(Placement.HAND, Terrain.FLAT),
    )
    seconds_per_context: float = 120.0
    mix_variation: float = 0.0   # 0 = misma mezcla de contextos cada día; 0.8 = muy variable
    seed: int = 7

    def seconds_for_day(self, rng: np.random.Generator) -> float:
        if self.mix_variation == 0:
            return self.seconds_per_context
        return self.seconds_per_context * (1 + self.mix_variation * rng.uniform(-1, 1))

    def deterioration(self, day: int) -> float:
        span = max(self.drift_end - self.drift_start, 1)
        ramp = float(np.clip((day - self.drift_start) / span, 0.0, 1.0)) * self.max_deterioration
        return max(ramp, self.acute_level) if day in self.acute_days else ramp


def _smooth_noise(rng: np.random.Generator, n: int, fs: float, seconds: float = 1.0) -> np.ndarray:
    kernel = np.ones(max(int(seconds * fs), 1))
    out = np.convolve(rng.standard_normal(n), kernel / len(kernel), mode="same")
    return out / (out.std() + _EPS)


def _world_signal(p: SubjectProfile, n: int, fs: float, rng: np.random.Generator) -> np.ndarray:
    """Aceleración dinámica en ejes del mundo: (lateral, adelante, vertical)."""
    inst_freq = p.cadence * (1 + p.jitter * _smooth_noise(rng, n, fs))
    phase = 2 * np.pi * np.cumsum(inst_freq) / fs + rng.uniform(0, 2 * np.pi)
    alternation = 1 + p.asymmetry * np.cos(phase / 2)  # pasos pares != impares
    vertical = p.vertical * alternation * (np.sin(phase) + 0.35 * np.sin(2 * phase + 0.6))
    forward = p.forward * (np.sin(phase + np.pi / 2) + 0.2 * np.sin(2 * phase))
    lateral = p.lateral * np.sin(phase / 2)
    return np.column_stack([lateral, forward, vertical])


def _device_rotation(placement: Placement, rng: np.random.Generator) -> np.ndarray:
    """Matriz mundo -> telefono: la vertical cae en el eje propio de cada
    ubicación, con una inclinación aleatoria pequena."""
    gravity_axis = PLACEMENT_GRAVITY_AXIS[placement]
    other_axes = [a for a in range(3) if a != gravity_axis]
    permutation = np.zeros((3, 3))
    permutation[other_axes[0], 0] = 1.0   # lateral
    permutation[other_axes[1], 1] = 1.0   # adelante
    permutation[gravity_axis, 2] = 1.0    # vertical
    tilt = Rotation.from_rotvec(rng.normal(0, np.deg2rad(4), 3)).as_matrix()
    return tilt @ permutation


def _daily_variation(rng: np.random.Generator) -> Factors:
    jitter = lambda scale: 1 + scale * rng.standard_normal()  # noqa: E731
    return Factors(
        cadence=jitter(0.015), vertical=jitter(0.03), forward=jitter(0.03), lateral=jitter(0.03)
    )


def between_subject_factors(rng: np.random.Generator) -> Factors:
    """Diferencias de marcha entre personas distintas."""
    return Factors(
        cadence=1 + 0.06 * rng.standard_normal(),
        vertical=1 + 0.10 * rng.standard_normal(),
        forward=1 + 0.10 * rng.standard_normal(),
        lateral=1 + 0.10 * rng.standard_normal(),
        asymmetry=rng.uniform(0.5, 1.5),
        jitter=rng.uniform(0.7, 1.4),
    )


@DATA_SOURCES.register("synthetic")
class SyntheticGaitSource(DataSource):
    def __init__(
        self,
        scenario: Scenario | None = None,
        profile: SubjectProfile | None = None,
        fs: float = 50.0,
    ) -> None:
        self.scenario = scenario or Scenario()
        self.profile = profile or SubjectProfile()
        self.fs = fs

    def days(self) -> Iterator[list[Recording]]:
        """Las grabaciones de cada día (todos los contextos)."""
        rng = np.random.default_rng(self.scenario.seed)
        for day in range(self.scenario.n_days):
            level = self.scenario.deterioration(day)
            yield [
                self.simulate(day, context, level, self.scenario.seconds_for_day(rng), rng)
                for context in self.scenario.contexts
            ]

    def recordings(self) -> Iterator[Recording]:
        return chain.from_iterable(self.days())

    def simulate(
        self, day: int, context: Context, level: float, seconds: float, rng: np.random.Generator
    ) -> Recording:
        factors = (
            PLACEMENT_FACTORS[context.placement]
            * TERRAIN_FACTORS[context.terrain]
            * deterioration_factors(level)
            * _daily_variation(rng)
        )
        profile = self.profile.apply(factors)
        n = int(seconds * self.fs)
        rotation = _device_rotation(context.placement, rng)
        gravity = rotation @ np.array([0.0, 0.0, _GRAVITY])
        signal = _world_signal(profile, n, self.fs, rng) @ rotation.T + gravity
        signal = signal + profile.noise * rng.standard_normal((n, 3))
        return Recording(signal, self.fs, day, profile.subject_id, context)
