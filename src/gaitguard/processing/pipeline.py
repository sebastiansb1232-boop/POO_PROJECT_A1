from __future__ import annotations

from typing import Any, Mapping, Sequence

from gaitguard.config import SignalConfig

from .base import STEPS, PipelineStep


class Pipeline:
    """Cadena de pasos; se puede armar desde una especificación declarativa."""

    def __init__(self, steps: Sequence[PipelineStep]) -> None:
        self.steps = list(steps)

    def __call__(self, data: Any) -> Any:
        for step in self.steps:
            data = step(data)
        return data

    @classmethod
    def from_spec(cls, spec: Sequence[Mapping[str, Any]]) -> "Pipeline":
        steps = []
        for item in spec:
            params = dict(item)
            steps.append(STEPS.create(params.pop("name"), **params))
        return cls(steps)


def default_pipeline(cfg: SignalConfig | None = None) -> Pipeline:
    cfg = cfg or SignalConfig()
    return Pipeline.from_spec(
        [
            {"name": "lowpass", "cutoff_hz": cfg.cutoff_hz},
            {"name": "windower", "window_s": cfg.window_s, "overlap": cfg.overlap},
            {"name": "context", "detector": cfg.context_detector},
            {"name": "features"},
        ]
    )
