from . import autoencoder, ensemble, iforest, pca  # noqa: F401  (registran los modelos)
from .base import MODELS, AnomalyModel

__all__ = ["MODELS", "AnomalyModel"]
