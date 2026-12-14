"""Demo: simula 60 días (deriva desde el día 25, un día anómalo en el 14).

1) Muestra la doble línea base contra un detector solo-adaptativo.
2) Ablación del contexto: con la mezcla de contextos cambiando cada día,
   compara una línea base por contexto contra una sola línea base mezclada.
"""
from __future__ import annotations

from dataclasses import replace

from gaitguard import (
    ConsoleNotifier, Context, GaitMonitor, Placement, Scenario, Settings,
    Severity, SyntheticGaitSource, Terrain,
)


def first_day(reports, predicate):
    return next((r.day for r in reports if predicate(r)), None)


def false_watches(reports, scenario):
    return sum(1 for r in reports if r.day < scenario.drift_start and r.severity >= Severity.WATCH)


def per_context_summary(reports, scenario, settings) -> None:
    for ctx in scenario.contexts:
        own = [r for r in reports if r.context == ctx]
        dual = first_day(own, lambda r: r.severity >= Severity.ALERT)
        adaptive = first_day(own, lambda r: r.fast_index is not None and r.fast_index >= settings.drift.alert_z)
        print(f"  {str(ctx):>13}: alerta doble-base = día {dual} | solo-adaptativo = día {adaptive} "
              f"| falsas vigilancias = {false_watches(own, scenario)}")


def context_ablation(scenario: Scenario, settings: Settings) -> None:
    """Misma simulación, con y sin contexto. Sin contexto la calibración se escala
    para acumular los mismos días de datos."""
    no_context = settings.without_context(len(scenario.contexts))
    for label, cfg in (("con contexto", settings), ("sin contexto", no_context)):
        reports = GaitMonitor(cfg).run(SyntheticGaitSource(scenario))
        alerts = {str(r.context): r.day for r in reversed(reports) if r.severity >= Severity.ALERT}
        print(f"  {label}: primer ALERT por línea base = {alerts or None} "
              f"| falsas vigilancias = {false_watches(reports, scenario)}")


def main() -> None:
    scenario, settings = Scenario(), Settings()
    monitor = GaitMonitor(settings)
    monitor.bus.subscribe(ConsoleNotifier())

    print(f"Simulando {scenario.n_days} días | deriva días {scenario.drift_start}-{scenario.drift_end} "
          f"| día anómalo: {scenario.acute_days}\n")
    reports = monitor.run(SyntheticGaitSource(scenario))

    main_ctx = Context(Placement.POCKET, Terrain.FLAT)
    print(f"\nEvolución en {main_ctx}  (z_slow = vs. ancla, z_fast = vs. últimos días)")
    print(f"{'día':>4} {'severidad':>10} {'z_slow':>8} {'z_fast':>8} {'índice':>8} {'idx_fast':>9}")
    for r in (r for r in reports if r.context == main_ctx and r.day % 5 == 0 and r.z_slow is not None):
        print(f"{r.day:>4} {r.severity.name:>10} {r.z_slow:>8.2f} {r.z_fast:>8.2f} "
              f"{r.drift_index:>8.2f} {r.fast_index:>9.2f}")

    print("\nResumen por contexto (mezcla de contextos constante)")
    per_context_summary(reports, scenario, settings)

    print("\nAblación de contexto, mezcla constante")
    context_ablation(scenario, settings)

    print("\nAblación de contexto, mezcla que cambia cada día (mix_variation=0.8)")
    context_ablation(replace(scenario, mix_variation=0.8), settings)


if __name__ == "__main__":
    main()
