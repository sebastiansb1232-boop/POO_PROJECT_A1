from dataclasses import replace

import pytest

from gaitguard import FleetMonitor, FleetSource, Scenario, Settings, StreamEngine
from gaitguard.data import DataSource


def fingerprint(reports):
    return [(r.subject_id, r.day, str(r.context), r.severity.name, round(r.z_slow or 0.0, 9)) for r in reports]


@pytest.fixture(scope="module")
def source_args():
    scenario = replace(Scenario(), n_days=10, drift_start=6, drift_end=9)
    return dict(n_subjects=2, scenario=scenario, seed=3)


def test_parallel_engine_matches_serial_engine(source_args):
    serial = StreamEngine(FleetMonitor(Settings()), workers=0).run(FleetSource(**source_args))
    parallel = StreamEngine(FleetMonitor(Settings()), workers=2).run(FleetSource(**source_args))
    assert serial and fingerprint(serial) == fingerprint(parallel)


def test_each_subject_is_processed_in_chronological_order(source_args):
    reports = StreamEngine(FleetMonitor(Settings()), workers=2, max_in_flight=2).run(FleetSource(**source_args))
    for subject in {r.subject_id for r in reports}:
        days = [r.day for r in reports if r.subject_id == subject]
        assert days == sorted(days)


def test_fleet_keeps_subjects_independent(source_args):
    fleet = FleetMonitor(Settings())
    StreamEngine(fleet, workers=0).run(FleetSource(**source_args))
    assert fleet.subjects == ["sub-00", "sub-01"]
    assert fleet.monitor_for("sub-00") is not fleet.monitor_for("sub-01")


class FailingSource(DataSource):
    def __init__(self, good: DataSource) -> None:
        self.good = good

    def recordings(self):
        for i, recording in enumerate(self.good.recordings()):
            if i == 4:
                raise RuntimeError("fallo del origen de datos")
            yield recording


@pytest.mark.parametrize("workers", [0, 2])
def test_errors_in_the_producer_propagate_instead_of_hanging(source_args, workers):
    engine = StreamEngine(FleetMonitor(Settings()), workers=workers, max_in_flight=2)
    with pytest.raises(RuntimeError, match="fallo del origen"):
        engine.run(FailingSource(FleetSource(**source_args)))
