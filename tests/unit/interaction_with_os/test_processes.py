import csv
import logging
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, call

import pytest

import devops_automation.interaction_with_os.processes.collect_processes as collector_module
from devops_automation.interaction_with_os.processes.collect_processes import (
    ATTRIBUTES,
    CollectProcesses,
)
from devops_automation.interaction_with_os.processes.create_report import CreateReport
from devops_automation.interaction_with_os.processes.data_pipeline import DataPipeline
from devops_automation.interaction_with_os.processes.models import ProcessModel
from devops_automation.interaction_with_os.processes.monitor_processes import (
    TOP,
    MonitorProcesses,
)

MONITOR_LOGGER = "devops_automation.interaction_with_os.processes.monitor_processes"
PIPELINE_LOGGER = "devops_automation.interaction_with_os.processes.data_pipeline"


def test_collect_processes_primes_cpu_counters_and_sorts_by_memory(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    process_info = [
        {"pid": 101, "name": "low", "cpu_percent": None, "memory_percent": 0.1},
        {"pid": 202, "name": None, "cpu_percent": 1.5, "memory_percent": 2.345},
        {"pid": 303, "name": "high", "cpu_percent": 12.0, "memory_percent": 5.6789},
    ]
    process_iter = Mock(
        side_effect=[
            iter([SimpleNamespace(info={})]),
            iter([SimpleNamespace(info=info) for info in process_info]),
        ]
    )
    sleep = Mock()
    monkeypatch.setattr(collector_module.psutil, "process_iter", process_iter)
    monkeypatch.setattr(collector_module.time, "sleep", sleep)

    records = CollectProcesses().collect_processes()

    process_iter.assert_has_calls([call(ATTRIBUTES), call(ATTRIBUTES)])
    sleep.assert_called_once_with(1)
    assert [
        (record.PID, record.Process, record.CPU, record.Memory) for record in records
    ] == [
        ("303", "high", 12.0, 5.68),
        ("202", "?", 1.5, 2.35),
        ("101", "low", 0.0, 0.1),
    ]


def test_monitor_logs_at_most_top_processes(
    caplog: pytest.LogCaptureFixture,
) -> None:
    records = [
        ProcessModel(
            PID=str(pid),
            Process=f"process-{pid}",
            CPU=0.0,
            Memory=float(TOP + 3 - pid),
        )
        for pid in range(1, TOP + 3)
    ]

    with caplog.at_level(logging.INFO, logger=MONITOR_LOGGER):
        MonitorProcesses().monitor_processes(records)

    assert caplog.messages[0] == "Process monitor summary:"
    assert len(caplog.messages) == TOP + 1
    assert any("process-15" in message for message in caplog.messages)
    assert not any("process-16" in message for message in caplog.messages)


def test_create_report_writes_process_records_as_csv(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    records = [
        ProcessModel(PID="42", Process="worker", CPU=1.5, Memory=2.25),
        ProcessModel(PID="84", Process="api", CPU=0.0, Memory=0.75),
    ]

    filename = CreateReport().create_report(records)

    with (tmp_path / filename).open(newline="", encoding="utf-8") as report:
        rows = list(csv.DictReader(report))

    assert rows == [
        {"PID": "42", "Process": "worker", "CPU": "1.5", "Memory": "2.25"},
        {"PID": "84", "Process": "api", "CPU": "0.0", "Memory": "0.75"},
    ]


def test_data_pipeline_passes_collected_records_through_in_order(
    caplog: pytest.LogCaptureFixture,
) -> None:
    events: list[object] = []
    records = [ProcessModel(PID="42", Process="worker")]

    class FakeCollector:
        def collect_processes(self) -> list[ProcessModel]:
            events.append("collect")
            return records

    class FakeMonitor:
        def monitor_processes(self, records: list[ProcessModel]) -> None:
            events.append(("monitor", records))

    class FakeReport:
        def create_report(self, records: list[ProcessModel]) -> str:
            events.append(("report", records))
            return "report.csv"

    pipeline = DataPipeline(
        collect_p=FakeCollector(),
        create_r=FakeReport(),
        monitor_p=FakeMonitor(),
    )

    with caplog.at_level(logging.INFO, logger=PIPELINE_LOGGER):
        pipeline.run()

    assert events == ["collect", ("monitor", records), ("report", records)]
    assert "File report.csv created successfully" in caplog.messages
