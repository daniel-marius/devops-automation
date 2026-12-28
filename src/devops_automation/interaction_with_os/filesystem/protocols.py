"""Protocols for filesystem operations."""

from pathlib import Path
from typing import Protocol


class CreateDirectoryProtocol(Protocol):
    """Protocol for creating directories."""

    def create_directory(self, dir_name: str) -> Path: ...


class ListDirectoriesProtocol(Protocol):
    """Protocol for listing directories."""

    def list_directories(self, path: Path) -> list[str]: ...


class RemoveDirectoryProtocol(Protocol):
    """Protocol for removing directories."""

    def remove_directory(self, dir_name: str) -> Path | None: ...
