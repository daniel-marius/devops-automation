"""Shared text-file operations for protocol-based pipeline stages."""

from pathlib import Path

from devops_automation.working_with_files.models import FileExtensionEnum


def read_text_file(path: Path, extension: FileExtensionEnum) -> str:
    """Validate the suffix and read a UTF-8 text file."""
    _validate_extension(path, extension)
    with path.open(mode="r", encoding="utf-8", newline="") as file:
        return file.read()


def write_text_file(
    path: Path,
    content: str,
    extension: FileExtensionEnum,
) -> None:
    """Validate the suffix and write UTF-8 text."""
    _validate_extension(path, extension)
    with path.open(mode="w", encoding="utf-8", newline="") as file:
        file.write(content)


def _validate_extension(path: Path, extension: FileExtensionEnum) -> None:
    if path.suffix.lower() != extension.value:
        raise ValueError(
            f"Expected a '{extension.value}' file, got '{path.name}'"
        )
