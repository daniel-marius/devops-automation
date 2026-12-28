"""JSON pipeline stages for server records."""

from pathlib import Path
from typing import Final

from devops_automation.working_with_files.abc.json_file import ServerJsonFile
from devops_automation.working_with_files.models import FileExtensionEnum, Server
from devops_automation.working_with_files.protocols.file_io import (
    read_text_file,
    write_text_file,
)

JSON_EXTENSION: Final[FileExtensionEnum] = FileExtensionEnum.JSON


class JsonFileReader:
    """Read raw JSON text from a path."""

    def read(self, path: Path) -> str:
        """Read a JSON file after validating its suffix."""

        return read_text_file(path=path, extension=JSON_EXTENSION)


class JsonFileParser:
    """Parse JSON text into validated server models."""

    def __init__(self) -> None:
        self._codec = ServerJsonFile()

    def parse(self, raw: str) -> list[Server]:
        """Validate raw JSON records as server models."""

        return self._codec.parse(content=raw)


class JsonFileSerializer:
    """Serialize server models as JSON text."""

    def __init__(self) -> None:
        self._codec = ServerJsonFile()

    def serialize(self, model: list[Server]) -> str:
        """Serialize server models as JSON text."""

        return self._codec.serialize(data=model)


class JsonFileWriter:
    """Write serialized JSON text to a path."""

    def write(self, path: Path, output: str) -> None:
        """Write JSON text after validating the destination suffix."""

        write_text_file(path=path, content=output, extension=JSON_EXTENSION)
