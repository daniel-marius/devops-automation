"""Data pipeline for collecting, monitoring, and reporting process information."""

import logging

from devops_automation.interaction_with_os.processes.protocols import (
    CollectProcessesProtocol,
    CreateReportProtocol,
    MonitorProcessesProtocol,
)

logger = logging.getLogger(__name__)


class DataPipeline[ModelT]:
    """Class to orchestrate the collection, monitoring, and reporting of process information."""

    def __init__(
        self,
        collect_p: CollectProcessesProtocol[ModelT],
        create_r: CreateReportProtocol[ModelT],
        monitor_p: MonitorProcessesProtocol[ModelT],
    ) -> None:
        self.collect_p = collect_p
        self.create_r = create_r
        self.monitor_p = monitor_p

    def run(self) -> None:
        """Run the data pipeline: collect processes, monitor them, and create a report."""

        processes: list[ModelT] = self.collect_p.collect_processes()
        self.monitor_p.monitor_processes(records=processes)
        file = self.create_r.create_report(records=processes)
        logger.info("File %s created successfully", file)
