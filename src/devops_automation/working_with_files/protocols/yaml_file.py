"""YAML pipeline stages for server records."""

from pathlib import Path
from typing import Final

from devops_automation.working_with_files.abc.yaml_file import ServerYamlFile
from devops_automation.working_with_files.models import FileExtensionEnum, Server
from devops_automation.working_with_files.protocols.file_io import (
    read_text_file,
    write_text_file,
)

YAML_EXTENSION: Final[FileExtensionEnum] = FileExtensionEnum.YAML


class YamlFileReader:
    """Read raw YAML text from a path."""

    def read(self, path: Path) -> str:
        return read_text_file(path, YAML_EXTENSION)


class YamlFileParser:
    """Parse YAML text into validated server models."""

    def __init__(self) -> None:
        self._codec = ServerYamlFile()

    def parse(self, raw: str) -> list[Server]:
        return self._codec.parse(raw)


class YamlFileSerializer:
    """Serialize server models as YAML text."""

    def __init__(self) -> None:
        self._codec = ServerYamlFile()

    def serialize(self, model: list[Server]) -> str:
        return self._codec.serialize(model)


class YamlFileWriter:
    """Write serialized YAML text to a path."""

    def write(self, path: Path, output: str) -> None:
        write_text_file(path, output, YAML_EXTENSION)
