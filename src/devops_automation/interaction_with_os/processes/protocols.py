"""Define protocols for process collection, monitoring, and reporting."""

from typing import Protocol, TypeVar

ModelT = TypeVar("ModelT")


class CollectProcessesProtocol[ModelT](Protocol):
    """Protocol for collecting process information."""

    def collect_processes(self) -> list[ModelT]: ...


class CreateReportProtocol[ModelT](Protocol):
    """Protocol for creating reports from process information."""

    def create_report(self, records: list[ModelT]) -> str: ...


class MonitorProcessesProtocol[ModelT](Protocol):
    """Protocol for monitoring process information."""

    def monitor_processes(self, records: list[ModelT]) -> None: ...
