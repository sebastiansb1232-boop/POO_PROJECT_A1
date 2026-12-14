"""Compara el motor serial contra el paralelo y verifica que den lo mismo.

    py scripts/benchmark.py --subjects 8 --days 40 --workers 4
"""
from __future__ import annotations

import argparse
import os
import time
from dataclasses import replace

from gaitguard import FleetMonitor, FleetSource, Scenario, Settings, StreamEngine


def run(workers: int, args) -> tuple[float, list]:
    scenario = replace(Scenario(), n_days=args.days, drift_start=args.days // 2, drift_end=args.days - 2)
    source = FleetSource(n_subjects=args.subjects, scenario=scenario, seed=args.seed)
    engine = StreamEngine(FleetMonitor(Settings()), workers=workers)
    start = time.perf_counter()
    reports = engine.run(source)
    return time.perf_counter() - start, reports


def fingerprint(reports) -> list:
    return [(r.subject_id, r.day, str(r.context), r.severity.name, round(r.z_slow or 0.0, 9)) for r in reports]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--subjects", type=int, default=6)
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--workers", type=int, default=os.cpu_count() or 2)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()

    n_recordings = args.subjects * args.days * len(Scenario().contexts)
    print(f"{args.subjects} sujetos x {args.days} días = {n_recordings} grabaciones | {os.cpu_count()} nucleos\n")

    serial_s, serial = run(0, args)
    print(f"serial        : {serial_s:6.1f} s")
    parallel_s, parallel = run(args.workers, args)
    print(f"{args.workers} procesos    : {parallel_s:6.1f} s   (aceleración x{serial_s / parallel_s:.2f})")
    print(f"resultados idénticos: {fingerprint(serial) == fingerprint(parallel)}")


if __name__ == "__main__":  # imprescindible en Windows: los procesos hijos reimportan este archivo
    main()
