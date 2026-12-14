from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np

from gaitguard.exceptions import NotFittedError
from gaitguard.registry import Registry


class AnomalyModel(ABC):
    """Template Method: la validación y el control de estado viven aquí;
    las subclases solo implementan ``_fit`` y ``_score``."""

    _fitted = False

    def fit(self, X: np.ndarray) -> "AnomalyModel":
        self._fit(self._validate(X))
        self._fitted = True
        return self

    def score(self, X: np.ndarray) -> np.ndarray:
        """Puntaje de anomalia por muestra (mayor = más raro)."""
        if not self._fitted:
            raise NotFittedError(f"{type(self).__name__} no esta entrenado")
        return self._score(self._validate(X))

    @staticmethod
    def _validate(X: np.ndarray) -> np.ndarray:
        X = np.asarray(X, dtype=float)
        if X.ndim != 2:
            raise ValueError(f"X debe ser 2D, recibi forma {X.shape}")
        if not np.isfinite(X).all():
            raise ValueError("X contiene NaN o infinitos")
        return X

    @abstractmethod
    def _fit(self, X: np.ndarray) -> None: ...

    @abstractmethod
    def _score(self, X: np.ndarray) -> np.ndarray: ...


MODELS: Registry[AnomalyModel] = Registry("modelo")
