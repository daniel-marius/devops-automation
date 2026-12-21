"""CSV pipeline stages for server records."""

from pathlib import Path
from typing import Final

from devops_automation.working_with_files.abc.csv_file import ServerCsvFile
from devops_automation.working_with_files.models import FileExtensionEnum, Server
from devops_automation.working_with_files.protocols.file_io import (
    read_text_file,
    write_text_file,
)

CSV_EXTENSION: Final[FileExtensionEnum] = FileExtensionEnum.CSV


class ServerCsvFileReader:
    """Read raw CSV text from a path."""

    def read(self, path: Path) -> str:
        return read_text_file(path, CSV_EXTENSION)


class ServerCsvFileParser:
    """Parse CSV text into validated server models."""

    def __init__(self) -> None:
        self._codec = ServerCsvFile()

    def parse(self, raw: str) -> list[Server]:
        return self._codec.parse(raw)


class ServerCsvFileSerializer:
    """Serialize server models as CSV text."""

    def __init__(self) -> None:
        self._codec = ServerCsvFile()

    def serialize(self, model: list[Server]) -> str:
        return self._codec.serialize(model)


class ServerCsvFileWriter:
    """Write serialized CSV text to a path."""

    def write(self, path: Path, output: str) -> None:
        write_text_file(path, output, CSV_EXTENSION)
