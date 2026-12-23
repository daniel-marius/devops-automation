from typing import Protocol


class CollectProcessesProtocol[ModelT](Protocol):
    def collect_processes(self) -> list[ModelT]: ...


class CreateReportProtocol[ModelT](Protocol):
    def create_report(self, records: list[ModelT]) -> str: ...


class MonitorProcessesProtocol[ModelT](Protocol):
    def monitor_processes(self, records: list[ModelT]) -> None: ...
