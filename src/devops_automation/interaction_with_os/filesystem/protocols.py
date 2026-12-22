from pathlib import Path
from typing import Protocol


class CopyDirectoryProtocol(Protocol):
    def copy_directory(self, src: Path, dst: Path) -> None: ...


class CreateDirectoryProtocol(Protocol):
    def create_directory(self, dir_name: str) -> Path: ...


class ListDirectoriesProtocol(Protocol):
    def list_directories(self, path: Path) -> list[str]: ...


class RemoveDirectoryProtocol(Protocol):
    def remove_directory(self, dir_name: str) -> Path | None: ...
