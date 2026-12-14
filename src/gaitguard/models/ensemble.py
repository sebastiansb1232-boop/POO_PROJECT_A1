from __future__ import annotations

from typing import Sequence

import numpy as np

from gaitguard.exceptions import ConfigError

from .base import MODELS, AnomalyModel

_EPS = 1e-9
_MAD_TO_SIGMA = 1.4826
_MAX_Z = 50.0  # evita overflow en exp()


@MODELS.register("ensemble")
class EnsembleModel(AnomalyModel):
    """Composite: combina cualquier lista de modelos del registro.

    Cada miembro se lleva a z-score robusto con sus propios puntajes de
    entrenamiento y el resultado es ``exp(media de z)``, que es positivo y
    conserva el orden (el z final lo recalcula ``Reference`` con su holdout).
    """

    def __init__(self, members: Sequence[str] = ("pca", "iforest")) -> None:
        if not members:
            raise ConfigError("el ensamble necesita al menos un miembro")
        self.members = tuple(members)

    def _fit(self, X: np.ndarray) -> None:
        self._models = [MODELS.create(name).fit(X) for name in self.members]
        self._scales = []
        for model in self._models:
            logs = np.log(model.score(X) + _EPS)
            center = float(np.median(logs))
            spread = _MAD_TO_SIGMA * float(np.median(np.abs(logs - center)))
            self._scales.append((center, max(spread, 1e-3)))

    def _score(self, X: np.ndarray) -> np.ndarray:
        z = [
            (np.log(model.score(X) + _EPS) - center) / spread
            for model, (center, spread) in zip(self._models, self._scales)
        ]
        return np.exp(np.minimum(np.mean(z, axis=0), _MAX_Z))
