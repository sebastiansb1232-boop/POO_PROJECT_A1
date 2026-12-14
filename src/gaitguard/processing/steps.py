from __future__ import annotations

from dataclasses import replace

from scipy.signal import butter, sosfiltfilt

from gaitguard.context import CONTEXT_DETECTORS
from gaitguard.domain import Recording, Window
from gaitguard.exceptions import ConfigError

from .base import STEPS, PipelineStep, WindowStep
from .features import extract_features


@STEPS.register("lowpass")
class LowPassFilter(PipelineStep):
    def __init__(self, cutoff_hz: float = 12.0, order: int = 4) -> None:
        self.cutoff_hz = cutoff_hz
        self.order = order

    def apply(self, recording: Recording) -> Recording:
        if self.cutoff_hz >= recording.fs / 2:
            raise ConfigError("cutoff_hz debe ser menor que la mitad de fs")
        sos = butter(self.order, self.cutoff_hz, fs=recording.fs, output="sos")
        return replace(recording, signal=sosfiltfilt(sos, recording.signal, axis=0))


@STEPS.register("windower")
class Windower(PipelineStep):
    def __init__(self, window_s: float = 4.0, overlap: float = 0.5) -> None:
        if not 0 <= overlap < 1:
            raise ConfigError("overlap debe estar en [0, 1)")
        self.window_s = window_s
        self.overlap = overlap

    def apply(self, recording: Recording) -> list[Window]:
        size = int(round(self.window_s * recording.fs))
        hop = max(1, int(round(size * (1 - self.overlap))))
        return [
            Window(
                data=recording.signal[start : start + size],
                fs=recording.fs,
                day=recording.day,
                start_s=start / recording.fs,
                subject_id=recording.subject_id,
                true_context=recording.true_context,
            )
            for start in range(0, len(recording.signal) - size + 1, hop)
        ]


@STEPS.register("context")
class ContextAnnotator(WindowStep):
    def __init__(self, detector: str = "heuristic", **detector_params) -> None:
        self.detector = CONTEXT_DETECTORS.create(detector, **detector_params)

    def transform(self, window: Window) -> Window:
        return replace(window, context=self.detector.detect(window))


@STEPS.register("features")
class FeatureExtractor(WindowStep):
    def transform(self, window: Window) -> Window:
        return replace(window, features=extract_features(window.data, window.fs))
