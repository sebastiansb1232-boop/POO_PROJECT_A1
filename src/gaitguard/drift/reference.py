from __future__ import annotations

import numpy as np

from gaitguard.exceptions import InsufficientDataError, NotFittedError
from gaitguard.models import MODELS

_EPS = 1e-9
_MAD_TO_SIGMA = 1.4826
_MIN_SCALE = 1e-3


class Reference:
    """Un modelo + la escala para convertir sus puntajes en z-scores robustos.

    Se reutiliza tal cual para la línea base lenta (se entrena una vez) y la
    rápida (se reentrena cada día): lo único que cambia es *cuando* se llama fit.
    Los puntajes se normalizan con una parte reservada (holdout) que el modelo
    no vio, para que el z-score no salga artificialmente bajo.
    """

    def __init__(
        self,
        model: str = "pca",
        holdout_fraction: float = 0.3,
        min_windows: int = 40,
        **model_params,
    ) -> None:
        self.model_name = model
        self.model_params = model_params
        self.holdout_fraction = holdout_fraction
        self.min_windows = min_windows
        self._model = None

    @property
    def is_fitted(self) -> bool:
        return self._model is not None

    def fit(self, X: np.ndarray) -> "Reference":
        if len(X) < self.min_windows:
            raise InsufficientDataError(f"se necesitan {self.min_windows} ventanas, hay {len(X)}")
        split = int(len(X) * (1 - self.holdout_fraction))
        model = MODELS.create(self.model_name, **self.model_params).fit(X[:split])
        held_out = self._to_log(model.score(X[split:]))
        self._center = float(np.median(held_out))
        mad = float(np.median(np.abs(held_out - self._center)))
        self._scale = max(_MAD_TO_SIGMA * mad, _MIN_SCALE)
        self._model = model
        return self

    def zscores(self, X: np.ndarray) -> np.ndarray:
        if self._model is None:
            raise NotFittedError("la referencia no esta entrenada")
        return (self._to_log(self._model.score(X)) - self._center) / self._scale

    @staticmethod
    def _to_log(scores: np.ndarray) -> np.ndarray:
        return np.log(scores + _EPS)
