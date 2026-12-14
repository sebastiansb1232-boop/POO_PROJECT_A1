from __future__ import annotations

import numpy as np

from gaitguard.exceptions import ConfigError

from .base import MODELS, AnomalyModel

_MIN_STD = 1e-8
_MIN_EIG = 1e-6


@MODELS.register("pca")
class PCAMonitorModel(AnomalyModel):
    """Monitoreo multivariado clásico: T^2 de Hotelling (cambios dentro del
    subespacio normal) + SPE/Q (patrones que rompen las correlaciones normales).
    Ambos terminos se escalan para pesar ~1 en datos normales."""

    def __init__(self, variance: float = 0.9) -> None:
        if not 0 < variance <= 1:
            raise ConfigError("variance debe estar en (0, 1]")
        self.variance = variance

    def _fit(self, X: np.ndarray) -> None:
        self._mean = X.mean(axis=0)
        self._std = np.maximum(X.std(axis=0), _MIN_STD)
        Z = (X - self._mean) / self._std
        _, s, vt = np.linalg.svd(Z, full_matrices=False)
        eigenvalues = s**2 / max(len(Z) - 1, 1)
        explained = np.cumsum(eigenvalues) / eigenvalues.sum()
        k = int(np.searchsorted(explained, self.variance)) + 1
        k = min(max(k, 1), max(Z.shape[1] - 1, 1))
        self._components = vt[:k]
        self._eigenvalues = np.maximum(eigenvalues[:k], _MIN_EIG)
        self._spe_ref = max(float(self._spe(Z).mean()), _MIN_EIG)

    def _project(self, Z: np.ndarray) -> np.ndarray:
        return Z @ self._components.T

    def _spe(self, Z: np.ndarray) -> np.ndarray:
        residual = Z - self._project(Z) @ self._components
        return (residual**2).sum(axis=1)

    def _score(self, X: np.ndarray) -> np.ndarray:
        Z = (X - self._mean) / self._std
        t2 = ((self._project(Z) ** 2) / self._eigenvalues).sum(axis=1) / len(self._eigenvalues)
        return t2 + self._spe(Z) / self._spe_ref
