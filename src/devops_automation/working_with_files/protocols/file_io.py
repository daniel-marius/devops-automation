"""Shared text-file operations for protocol-based pipeline stages."""

from pathlib import Path

from devops_automation.working_with_files.models import FileExtensionEnum


def read_text_file(path: Path, extension: FileExtensionEnum) -> str:
    """Validate the suffix and read a UTF-8 text file.
    Raises ``FileNotFoundError`` with the input path when the file is absent.
    """

    _validate_extension(path=path, extension=extension)
    try:
        with path.open(mode="r", encoding="utf-8", newline="") as file:
            return file.read()
    except FileNotFoundError as error:
        raise FileNotFoundError(f"Input file not found: '{path}'") from error


def write_text_file(
    path: Path,
    content: str,
    extension: FileExtensionEnum,
) -> None:
    """Validate the suffix and write UTF-8 text.
    Raises ``FileNotFoundError`` with the missing parent directory.
    """

    _validate_extension(path=path, extension=extension)
    try:
        with path.open(mode="w", encoding="utf-8", newline="") as file:
            file.write(content)
    except FileNotFoundError as error:
        raise FileNotFoundError(
            f"Cannot write '{path}': parent directory '{path.parent}' does not exist"
        ) from error


def _validate_extension(path: Path, extension: FileExtensionEnum) -> None:
    """Validate that the file has the expected extension."""

    if path.suffix.lower() != extension.value:
        raise ValueError(f"Expected a '{extension.value}' file, got '{path.name}'")
