import logging

from devops_automation.interaction_with_os.processes.protocols import (
    CollectProcessesProtocol,
    CreateReportProtocol,
    MonitorProcessesProtocol,
)

logger = logging.getLogger(__name__)


class DataPipeline[ModelT]:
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
        processes: list[ModelT] = self.collect_p.collect_processes()
        self.monitor_p.monitor_processes(records=processes)
        file = self.create_r.create_report(records=processes)
        logger.info("File %s created successfully", file)
