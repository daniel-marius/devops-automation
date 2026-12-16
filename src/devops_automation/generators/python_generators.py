import json
import logging
import sys
from collections.abc import Iterable, Iterator, Mapping
from typing import Any, Protocol

logger = logging.getLogger(__name__)


class PipelineInterface(Protocol):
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


class LazyPipeline:
    def extract_from_logs(
        self,
        logs: Iterable[Mapping[str, object]],
        field: str = "message",
    ) -> Iterator[str]:
        """Yield stripped values from the requested log field."""
        for log in logs:
            value = log.get(field, "")
            yield "" if value is None else str(value).strip()

    def filter_from_logs(
        self,
        logs: Iterable[Mapping[str, str]],
        level: str | None = None,
        message_substring: str | None = None,
    ) -> Iterator[Mapping[str, str]]:
        """Yield logs matching the optional filters without loading them eagerly."""
        for log in logs:
            if level is not None and log.get("level", "").lower() != level.lower():
                continue
            if (
                message_substring is not None
                and message_substring.lower() not in log.get("message", "").lower()
            ):
                continue

            yield log

    def read_from_logs(self, file_path: str) -> Iterator[object]:
        """Yield JSON values from nonblank lines and log malformed lines."""
        with open(file_path, "r") as file:
            for line in file:
                line: str = line.strip()
                if not line:
                    continue
                try:
                    log_entry: Any = json.loads(line)
                    yield log_entry
                except json.JSONDecodeError:
                    logger.error("Error decoding JSON from line: %s", line)


class LazyPipelineService:
    def __init__(self, pipeline: PipelineInterface) -> None:
        """Create a service that delegates pipeline operations to its dependency."""
        self.pipeline = pipeline

    def extract_from_logs(
        self,
        logs: Iterable[Mapping[str, object]],
        field: str = "message",
    ) -> Iterator[str]:
        """Delegate log-field extraction to the injected pipeline."""
        return self.pipeline.extract_from_logs(logs=logs, field=field)

    def filter_from_logs(
        self,
        logs: Iterable[Mapping[str, str]],
        level: str | None = None,
        message_substring: str | None = None,
    ) -> Iterator[Mapping[str, str]]:
        """Delegate filtered log iteration to the injected pipeline."""
        return self.pipeline.filter_from_logs(
            logs=logs, level=level, message_substring=message_substring
        )

    def read_from_logs(self, file_path: str) -> Iterator[object]:
        """Delegate reading and decoding logs to the injected pipeline."""
        return self.pipeline.read_from_logs(file_path=file_path)

    def get_first_n_logs(
        self,
        logs: Iterable[Mapping[str, object]],
        n: int = 10,
    ) -> Iterator[Mapping[str, object]]:
        """Yield at most n logs from an iterable."""
        for count, log in enumerate(logs):
            if count >= n:
                break
            yield log

    def generate_object_size(
        self,
        dicts: Mapping[str, object],
    ) -> dict[str, int]:
        """Return shallow byte sizes for named objects without consuming them."""
        return {
            name: sys.getsizeof(value)
            for name, value in dicts.items()
        }
