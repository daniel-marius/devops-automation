import time
from typing import Any

import psutil

from devops_automation.interaction_with_os.processes.models import ProcessModel

ATTRIBUTES = ["pid", "name", "cpu_percent", "memory_percent"]


class CollectProcesses:
    def collect_processes(self) -> list[ProcessModel]:
        # Prime psutil's CPU counters before sampling them after the delay.
        list(psutil.process_iter(ATTRIBUTES))
        time.sleep(1)
        records: list[ProcessModel] = [
            self._format_process(raw_process=info)
            for info in (p.info for p in psutil.process_iter(ATTRIBUTES))
        ]
        return self._sort_records(records=records)

    def _format_process(self, raw_process: dict[str, Any]) -> ProcessModel:
        return ProcessModel.model_validate(
            {
                "PID": str(raw_process["pid"]),
                "Process": raw_process["name"] or "?",
                "CPU": raw_process["cpu_percent"] or 0.0,
                "Memory": round(raw_process["memory_percent"] or 0.0, 2),
            },
        )

    def _sort_records(self, records: list[ProcessModel]) -> list[ProcessModel]:
        return sorted(records, key=lambda v: v.Memory, reverse=True)
