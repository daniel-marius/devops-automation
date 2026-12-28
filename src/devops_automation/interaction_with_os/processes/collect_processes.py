"""Collect and format information about running processes."""

import time
from typing import Any

import psutil

from devops_automation.interaction_with_os.processes.models import ProcessModel

ATTRIBUTES = ["pid", "name", "cpu_percent", "memory_percent"]


class CollectProcesses:
    """Class to collect and format information about running processes."""

    def collect_processes(self) -> list[ProcessModel]:
        """Collect and return a list of running processes as ProcessModel instances."""

        # Prime psutil's CPU counters before sampling them after the delay.
        list(psutil.process_iter(ATTRIBUTES))
        time.sleep(1)
        records: list[ProcessModel] = [
            self._format_process(raw_process=info)
            for info in (p.info for p in psutil.process_iter(ATTRIBUTES))
        ]
        return self._sort_records(records=records)

    def _format_process(self, raw_process: dict[str, Any]) -> ProcessModel:
        """Format a raw process dictionary into a ProcessModel instance."""

        return ProcessModel.model_validate(
            {
                "PID": str(raw_process["pid"]),
                "Process": raw_process["name"] or "?",
                "CPU": raw_process["cpu_percent"] or 0.0,
                "Memory": round(raw_process["memory_percent"] or 0.0, 2),
            },
        )

    def _sort_records(self, records: list[ProcessModel]) -> list[ProcessModel]:
        """Sort the list of ProcessModel instances by memory usage in descending order."""

        return sorted(records, key=lambda v: v.Memory, reverse=True)
