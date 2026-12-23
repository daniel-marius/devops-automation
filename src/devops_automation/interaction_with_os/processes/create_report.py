from csv import DictWriter
from datetime import datetime
from typing import Any

from devops_automation.interaction_with_os.processes.models import ProcessModel

FIELDS = ["PID", "Process", "CPU", "Memory"]


class CreateReport:
    def create_report(self, records: list[ProcessModel]) -> str:
        filename: str = datetime.now().strftime("process_report_%Y%m%d_%H%M%S.csv")
        with open(file=filename, mode="w", newline="", encoding="utf-8") as file:
            writer: DictWriter[str] = DictWriter(f=file, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(
                [self._convert_model_to_raw(record=record) for record in records]
            )
        return filename

    def _convert_model_to_raw(self, record: ProcessModel) -> dict[str, Any]:
        return {
            "PID": record.PID,
            "Process": record.Process,
            "CPU": record.CPU,
            "Memory": record.Memory,
        }
