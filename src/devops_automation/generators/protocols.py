"""Protocol definitions for pipeline interfaces."""

from collections.abc import Iterable, Iterator, Mapping
from typing import Protocol


class PipelineInterface(Protocol):
    """Protocol for pipeline operations on log data."""

    def extract_from_logs(
        self,
        logs: Iterable[Mapping[str, object]],
        field: str = "message",
    ) -> Iterator[str]:
        """Yield stripped values from the requested log field."""
        ...

    def filter_from_logs(
        self,
        logs: Iterable[Mapping[str, str]],
        level: str | None = None,
        message_substring: str | None = None,
    ) -> Iterator[Mapping[str, str]]:
        """Yield logs matching the optional level and message filters."""
        ...

    def read_from_logs(self, file_path: str) -> Iterator[object]:
        """Yield JSON values read from a log file."""
        ...
