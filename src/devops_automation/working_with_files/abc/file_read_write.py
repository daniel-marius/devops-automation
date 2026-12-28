"""Abstract contract for parsing and writing text-based data files."""

from abc import ABC, abstractmethod
from pathlib import Path

from devops_automation.working_with_files.models import FileExtensionEnum


class FileReadWrite[ParsedT, WritableT](ABC):
    """Define format conversion and provide shared UTF-8 text-file I/O."""

    @property
    @abstractmethod
    def file_extension(self) -> FileExtensionEnum:
        """Return the extension supported by this format implementation."""
        ...

    @abstractmethod
    def parse(self, content: str) -> ParsedT:
        """Parse raw text content into the format's Python data shape."""
        ...

    @abstractmethod
    def serialize(self, data: WritableT) -> str:
        """Serialize data into the format's raw text representation."""
        ...

    def write(self, path: Path, data: WritableT) -> None:
        """Serialize ``data`` and write UTF-8 text to ``path``.
        Raises ``FileNotFoundError`` when the parent directory is missing.
        """

        self._validate_extension(path=path)
        content = self.serialize(data)
        try:
            with path.open(mode="w", encoding="utf-8", newline="") as file:
                file.write(content)
        except FileNotFoundError as error:
            raise FileNotFoundError(
                f"Cannot write '{path}': parent directory "
                f"'{path.parent}' does not exist"
            ) from error

    def read(self, path: Path) -> ParsedT:
        """Read UTF-8 text from ``path`` and parse it.
        Raises ``FileNotFoundError`` when the input file is absent.
        """

        self._validate_extension(path=path)
        try:
            with path.open(mode="r", encoding="utf-8", newline="") as file:
                content = file.read()
        except FileNotFoundError as error:
            raise FileNotFoundError(f"Input file not found: '{path}'") from error
        return self.parse(content=content)

    def _validate_extension(self, path: Path) -> None:
        """Raise an error if ``path`` does not match this format's suffix."""

        if path.suffix.lower() != self.file_extension.value:
            raise ValueError(
                f"{type(self).__name__} requires a "
                f"'{self.file_extension.value}' file, got '{path.name}'"
            )
