"""Utilidades de señal compartidas por el detector de contexto y las features."""
from __future__ import annotations

from typing import NamedTuple

import numpy as np

_EPS = 1e-9


class Decomposition(NamedTuple):
    gravity: np.ndarray     # vector gravedad estimado, forma (3,)
    vertical: np.ndarray    # aceleración dinámica a lo largo de la gravedad
    horizontal: np.ndarray  # magnitud de la aceleración dinámica perpendicular


def decompose(data: np.ndarray) -> Decomposition:
    """Separa la señal en componente vertical y horizontal sin depender de la
    orientación del telefono: usa la gravedad media de la ventana como vertical."""
    gravity = data.mean(axis=0)
    g_hat = gravity / (np.linalg.norm(gravity) + _EPS)
    dynamic = data - gravity
    vertical = dynamic @ g_hat
    horizontal = np.linalg.norm(dynamic - np.outer(vertical, g_hat), axis=1)
    return Decomposition(gravity, vertical, horizontal)


def resample_uniform(
    t: np.ndarray, xyz: np.ndarray, fs: float, start: float, duration: float, max_gap_s: float = 0.3
) -> np.ndarray | None:
    """Lleva muestras con tiempos irregulares (como las del navegador) a una
    grilla uniforme. Devuelve None si la ventana no esta bien cubierta."""
    n = int(round(duration * fs))
    grid = start + np.arange(n) / fs
    inside = t[(t >= start - max_gap_s) & (t <= start + duration + max_gap_s)]
    if len(inside) < 0.5 * n or inside[0] > grid[0] + max_gap_s or inside[-1] < grid[-1] - max_gap_s:
        return None
    if np.diff(inside).max() > max_gap_s:
        return None
    return np.column_stack([np.interp(grid, t, xyz[:, axis]) for axis in range(3)])


def rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.square(x))))


def power_spectrum(x: np.ndarray, fs: float, nfft: int = 2048) -> tuple[np.ndarray, np.ndarray]:
    windowed = (x - x.mean()) * np.hanning(len(x))
    spectrum = np.abs(np.fft.rfft(windowed, n=nfft)) ** 2
    return np.fft.rfftfreq(nfft, 1.0 / fs), spectrum


def dominant_frequency(freqs: np.ndarray, spectrum: np.ndarray, fmin: float, fmax: float) -> float:
    band = (freqs >= fmin) & (freqs <= fmax)
    return float(freqs[band][np.argmax(spectrum[band])])
