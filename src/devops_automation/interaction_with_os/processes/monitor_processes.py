import logging

from devops_automation.interaction_with_os.processes.models import ProcessModel

TOP = 15

logger = logging.getLogger(__name__)


class MonitorProcesses:
    def monitor_processes(self, records: list[ProcessModel]) -> None:
        logger.info("Process monitor summary:")
        for p in records[:TOP]:
            logger.info(
                f"{p.PID:>7} | {p.Process:<22} | RAM: {p.Memory:>5}% | CPU: {p.CPU:>5}%"
            )
