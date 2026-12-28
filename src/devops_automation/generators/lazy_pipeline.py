"""Lazy pipeline implementation for log processing."""

import json
import logging
from collections.abc import Iterable, Iterator, Mapping
from typing import Any

logger = logging.getLogger(__name__)


class LazyPipeline:
    """Lazy pipeline for processing log data."""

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
