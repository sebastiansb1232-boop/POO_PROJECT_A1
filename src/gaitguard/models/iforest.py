from __future__ import annotations

import numpy as np
from sklearn.ensemble import IsolationForest

from .base import MODELS, AnomalyModel

_MIN_STD = 1e-8


@MODELS.register("iforest")
class IsolationForestModel(AnomalyModel):
    """Aislamiento de puntos raros: no supone correlaciones lineales como PCA."""

    def __init__(self, n_estimators: int = 60, seed: int = 0) -> None:
        self.n_estimators = n_estimators
        self.seed = seed

    def _fit(self, X: np.ndarray) -> None:
        self._mean = X.mean(axis=0)
        self._std = np.maximum(X.std(axis=0), _MIN_STD)
        self._forest = IsolationForest(n_estimators=self.n_estimators, random_state=self.seed)
        self._forest.fit((X - self._mean) / self._std)

    def _score(self, X: np.ndarray) -> np.ndarray:
        # score_samples es mayor cuanto más normal; se invierte para que mayor = más raro.
        return -self._forest.score_samples((X - self._mean) / self._std)
