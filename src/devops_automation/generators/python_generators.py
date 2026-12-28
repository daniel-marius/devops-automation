"""Python generators for log processing."""

import logging
import sys
from collections.abc import Iterable, Iterator, Mapping

from devops_automation.generators.protocols import PipelineInterface

logger = logging.getLogger(__name__)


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
        return {name: sys.getsizeof(value) for name, value in dicts.items()}
