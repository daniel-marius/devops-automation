"""Main entry point for the process monitoring and reporting application."""

import logging

from devops_automation.interaction_with_os.processes.collect_processes import (
    CollectProcesses,
)
from devops_automation.interaction_with_os.processes.create_report import CreateReport
from devops_automation.interaction_with_os.processes.data_pipeline import DataPipeline
from devops_automation.interaction_with_os.processes.monitor_processes import (
    MonitorProcesses,
)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    collect_processes: CollectProcesses = CollectProcesses()
    create_report: CreateReport = CreateReport()
    monitor_processes: MonitorProcesses = MonitorProcesses()

    data_pipeline: DataPipeline = DataPipeline(
        collect_p=collect_processes,
        create_r=create_report,
        monitor_p=monitor_processes,
    )

    data_pipeline.run()


if __name__ == "__main__":
    main()
