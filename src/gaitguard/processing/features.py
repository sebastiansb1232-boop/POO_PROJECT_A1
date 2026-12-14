"""Características de marcha por ventana.

Cada característica se declara una sola vez con ``@_feature``; el orden de
declaración define el orden del vector, y ``FEATURE_NAMES`` se deriva solo.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np
from scipy.signal import find_peaks

from gaitguard.signals import decompose, dominant_frequency, power_spectrum, rms

_EPS = 1e-9
_FEATURES: dict[str, Callable[["GaitSignals"], float]] = {}


def _feature(name: str):
    def decorator(fn: Callable[["GaitSignals"], float]):
        _FEATURES[name] = fn
        return fn

    return decorator


@dataclass(frozen=True, eq=False)
class GaitSignals:
    """Calculos compartidos entre características (se hacen una sola vez)."""

    vertical: np.ndarray
    horizontal: np.ndarray
    fs: float
    freqs: np.ndarray
    spectrum: np.ndarray
    cadence: float

    @classmethod
    def from_data(cls, data: np.ndarray, fs: float) -> "GaitSignals":
        parts = decompose(data)
        freqs, spectrum = power_spectrum(parts.vertical, fs)
        cadence = dominant_frequency(freqs, spectrum, 0.8, 3.5)
        return cls(parts.vertical, parts.horizontal, fs, freqs, spectrum, cadence)

    @property
    def step_lag(self) -> float:
        return self.fs / self.cadence


def _autocorr_peak(x: np.ndarray, center_lag: float, tol: float = 0.25) -> float:
    x = x - x.mean()
    energy = float(x @ x)
    n = len(x)
    lo, hi = max(1, int(center_lag * (1 - tol))), min(n - 2, int(np.ceil(center_lag * (1 + tol))))
    if energy <= 0 or lo > hi:
        return 0.0
    best = max(float(x[:-lag] @ x[lag:]) * n / (n - lag) for lag in range(lo, hi + 1))
    return best / energy


@_feature("cadence_hz")
def _cadence(g: GaitSignals) -> float:
    return g.cadence


@_feature("vertical_rms")
def _vertical_rms(g: GaitSignals) -> float:
    return rms(g.vertical)


@_feature("horizontal_rms")
def _horizontal_rms(g: GaitSignals) -> float:
    return rms(g.horizontal)


@_feature("step_regularity")
def _step_regularity(g: GaitSignals) -> float:
    return _autocorr_peak(g.vertical, g.step_lag)


@_feature("stride_regularity")
def _stride_regularity(g: GaitSignals) -> float:
    return _autocorr_peak(g.vertical, 2 * g.step_lag)


@_feature("symmetry_gap")
def _symmetry_gap(g: GaitSignals) -> float:
    return _stride_regularity(g) - _step_regularity(g)


@_feature("harmonic_ratio")
def _harmonic_ratio(g: GaitSignals) -> float:
    amplitudes = np.sqrt(g.spectrum)
    stride_freq = g.cadence / 2
    values = [np.interp(h * stride_freq, g.freqs, amplitudes) for h in range(1, 9)]
    odd, even = sum(values[0::2]), sum(values[1::2])
    return float(np.log((even + _EPS) / (odd + _EPS)))


@_feature("spectral_entropy")
def _spectral_entropy(g: GaitSignals) -> float:
    band = g.spectrum[(g.freqs >= 0.5) & (g.freqs <= 6.0)]
    p = band / (band.sum() + _EPS)
    return float(-(p * np.log(p + _EPS)).sum() / np.log(len(p)))


@_feature("jerk_rms")
def _jerk_rms(g: GaitSignals) -> float:
    return rms(np.diff(g.vertical) * g.fs)


@_feature("step_time_cv")
def _step_time_cv(g: GaitSignals) -> float:
    peaks, _ = find_peaks(
        g.vertical,
        distance=max(1, int(0.6 * g.step_lag)),
        prominence=0.3 * g.vertical.std(),
    )
    if len(peaks) < 3:
        return 0.0
    intervals = np.diff(peaks) / g.fs
    return float(intervals.std() / (intervals.mean() + _EPS))


FEATURE_NAMES: tuple[str, ...] = tuple(_FEATURES)


def extract_features(data: np.ndarray, fs: float) -> np.ndarray:
    signals = GaitSignals.from_data(data, fs)
    return np.array([fn(signals) for fn in _FEATURES.values()], dtype=float)
