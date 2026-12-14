"""Motor concurrente: productor -> cola acotada -> procesos -> consumidor ordenado.

    hilo productor ──submit──> [cola de futuros, tamaño max_in_flight] ──> consumidor
         (lee grabaciones)        │ los workers calculan características     (monitor con
                                  └ en procesos distintos (sin GIL)           estado, en orden)

- La cola acotada da *backpressure*: el productor se frena si los workers van atrasados.
- Se guardan futuros en orden de envio, asi el consumidor procesa cada sujeto en
  orden cronológico aunque los workers terminen desordenados.
- Solo la etapa sin estado (características) corre en paralelo; la que tiene
  estado (línea base, deriva) es secuencial por diseno.
"""
from __future__ import annotations

import multiprocessing
import os
import queue
import threading
from concurrent.futures import Future, ProcessPoolExecutor
from itertools import groupby
from typing import Any, Callable, Iterator

from .config import SignalConfig
from .data.base import DataSource
from .domain import DayFeatures, DayReport, Recording
from .featurizer import featurize_recordings
from .fleet import FleetMonitor
from .processing import Pipeline, default_pipeline

_PIPELINE: Pipeline | None = None  # una por proceso worker
_DONE = object()


def _init_worker(signal_cfg: SignalConfig) -> None:
    global _PIPELINE
    _PIPELINE = default_pipeline(signal_cfg)


def _featurize_task(recordings: list[Recording]) -> DayFeatures:
    return featurize_recordings(_PIPELINE, recordings)


class SerialExecutor:
    """Misma interfaz que ``ProcessPoolExecutor`` pero ejecuta en el proceso
    actual: sirve para depurar, para pruebas deterministas y como referencia."""

    def __init__(self, initializer: Callable[..., None] | None = None, initargs: tuple = ()) -> None:
        if initializer:
            initializer(*initargs)

    def submit(self, fn: Callable[..., Any], *args: Any) -> Future:
        future: Future = Future()
        try:
            future.set_result(fn(*args))
        except BaseException as exc:  # el consumidor la relanza al pedir el resultado
            future.set_exception(exc)
        return future

    def shutdown(self, wait: bool = True) -> None:
        pass

    def __enter__(self) -> "SerialExecutor":
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.shutdown()


def make_executor(workers: int | None, initializer=None, initargs: tuple = ()):
    """``workers=0`` -> serial; ``None`` -> un proceso por nucleo."""
    if workers == 0:
        return SerialExecutor(initializer, initargs)
    # "spawn" en todos los sistemas: es lo que usa Windows y evita hacer fork() desde
    # un proceso con hilos (el productor), que en Linux puede provocar bloqueos.
    return ProcessPoolExecutor(
        max_workers=workers or os.cpu_count() or 1,
        mp_context=multiprocessing.get_context("spawn"),
        initializer=initializer,
        initargs=initargs,
    )


def _groups_by_subject_day(source: DataSource) -> Iterator[list[Recording]]:
    for _, group in groupby(source.recordings(), key=lambda r: (r.subject_id, r.day)):
        yield list(group)


class StreamEngine:
    def __init__(self, fleet: FleetMonitor, workers: int | None = None, max_in_flight: int = 32) -> None:
        self.fleet = fleet
        self.workers = workers
        self.max_in_flight = max_in_flight

    def run(self, source: DataSource) -> list[DayReport]:
        in_flight: queue.Queue = queue.Queue(maxsize=self.max_in_flight)
        stop = threading.Event()
        executor = make_executor(self.workers, _init_worker, (self.fleet.settings.signal,))
        with executor:
            producer = threading.Thread(
                target=self._produce, args=(source, executor, in_flight, stop), daemon=True
            )
            producer.start()
            try:
                return self._consume(in_flight)
            finally:
                stop.set()
                producer.join()

    def _produce(self, source: DataSource, executor, in_flight: queue.Queue, stop: threading.Event) -> None:
        try:
            for group in _groups_by_subject_day(source):
                if not self._put(in_flight, executor.submit(_featurize_task, group), stop):
                    return
        except BaseException as exc:  # se propaga al consumidor
            self._put(in_flight, exc, stop)
        finally:
            self._put(in_flight, _DONE, stop)

    @staticmethod
    def _put(in_flight: queue.Queue, item: object, stop: threading.Event) -> bool:
        while not stop.is_set():
            try:
                in_flight.put(item, timeout=0.1)
                return True
            except queue.Full:
                continue
        return False

    def _consume(self, in_flight: queue.Queue) -> list[DayReport]:
        reports: list[DayReport] = []
        while (item := in_flight.get()) is not _DONE:
            if isinstance(item, BaseException):
                raise item
            reports.extend(self.fleet.observe(item.result()))
        return reports
