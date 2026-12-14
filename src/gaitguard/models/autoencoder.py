from __future__ import annotations

import warnings

import numpy as np
from sklearn.exceptions import ConvergenceWarning
from sklearn.neural_network import MLPRegressor

from .base import MODELS, AnomalyModel

_MIN_STD = 1e-8


@MODELS.register("autoencoder")
class AutoencoderModel(AnomalyModel):
    """Red neuronal que aprende a reconstruir la marcha normal; si no puede, la ventana es rara.

    Arquitectura 10 -> 8 -> 3 -> 8 -> 10 (cuello de botella de 3 neuronas). Se entrena para
    copiar su entrada; como solo vio marcha normal, el error de reconstrucción crece cuando la
    marcha cambia. Usa ``MLPRegressor`` de scikit-learn para no exigir TensorFlow ni PyTorch.
    """

    def __init__(self, hidden: tuple[int, ...] = (8, 3, 8), max_iter: int = 150, seed: int = 0) -> None:
        self.hidden = tuple(hidden)
        self.max_iter = max_iter
        self.seed = seed

    def _fit(self, X: np.ndarray) -> None:
        self._mean = X.mean(axis=0)
        self._std = np.maximum(X.std(axis=0), _MIN_STD)
        Z = self._standardize(X)
        self._net = MLPRegressor(
            hidden_layer_sizes=self.hidden, activation="tanh", alpha=1e-3,
            max_iter=self.max_iter, early_stopping=len(Z) >= 50, random_state=self.seed,
        )
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", ConvergenceWarning)
            self._net.fit(Z, Z)

    def _score(self, X: np.ndarray) -> np.ndarray:
        Z = self._standardize(X)
        return np.mean((self._net.predict(Z) - Z) ** 2, axis=1)

    def _standardize(self, X: np.ndarray) -> np.ndarray:
        return (X - self._mean) / self._std

    @property
    def loss_curve(self) -> list[float]:
        """Pérdida por época del entrenamiento (para graficar la convergencia)."""
        return list(getattr(self._net, "loss_curve_", []))
