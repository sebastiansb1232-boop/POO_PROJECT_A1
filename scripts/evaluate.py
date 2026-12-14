"""Evalua varias configuraciones sobre muchos sujetos simulados (en paralelo).

    py scripts/evaluate.py --seeds 3 --subjects 4 --days 50
"""
from __future__ import annotations

import argparse
import time
from dataclasses import replace

from gaitguard import Scenario, Settings, SignalConfig
from gaitguard.analysis import EvalCase, Evaluator, format_table


def build_cases(base: Settings, n_contexts: int) -> list[EvalCase]:
    def with_model(model: str) -> Settings:
        return replace(base, baseline=replace(base.baseline, model=model))

    no_context = replace(
        base,
        signal=SignalConfig(context_detector="single"),
        baseline=replace(base.baseline, calibration_windows=base.baseline.calibration_windows * n_contexts),
    )
    return [
        EvalCase("pca (con contexto)", with_model("pca")),
        EvalCase("pca (sin contexto)", no_context),
        EvalCase("iforest", with_model("iforest")),
        EvalCase("ensemble pca+iforest", with_model("ensemble")),
        EvalCase("autoencoder (red neuronal)", with_model("autoencoder")),
    ]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=3)
    parser.add_argument("--subjects", type=int, default=4)
    parser.add_argument("--days", type=int, default=50)
    parser.add_argument("--workers", type=int, default=None)
    parser.add_argument("--mix-variation", type=float, default=0.0)
    args = parser.parse_args()

    scenario = replace(
        Scenario(), n_days=args.days, drift_start=args.days * 2 // 5, drift_end=args.days * 9 // 10,
        mix_variation=args.mix_variation,
    )
    evaluator = Evaluator(scenario, args.subjects, seeds=range(args.seeds), workers=args.workers)
    n_subjects = args.subjects * args.seeds
    print(f"{n_subjects} sujetos por configuración ({n_subjects // 2} con deriva desde el día "
          f"{scenario.drift_start}, {n_subjects - n_subjects // 2} sanos), {args.days} días\n")

    start = time.perf_counter()
    results = evaluator.run(build_cases(Settings(), len(scenario.contexts)))
    print(format_table(results))
    print(f"\n({time.perf_counter() - start:.0f} s)")


if __name__ == "__main__":
    main()
