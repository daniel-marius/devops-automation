import logging
from pathlib import Path

from devops_automation.interaction_with_os.filesystem.protocols import (
    CopyDirectoryProtocol,
    CreateDirectoryProtocol,
    ListDirectoriesProtocol,
    RemoveDirectoryProtocol,
)

logger: logging.Logger = logging.getLogger(__name__)


class DataPipeline:
    def __init__(
        self,
        copy_directory: CopyDirectoryProtocol,
        create_directory: CreateDirectoryProtocol,
        list_directories: ListDirectoriesProtocol,
        remove_directory: RemoveDirectoryProtocol,
    ) -> None:
        self.copy_dir = copy_directory
        self.create_dir = create_directory
        self.list_dir = list_directories
        self.remove_dir = remove_directory

    def run(self, src_path: Path, dst_path: Path) -> None:
        # String paths preserve absolute targets while satisfying the directory helpers.
        self.create_dir.create_directory(dir_name=str(src_path))
        self.create_dir.create_directory(dir_name=str(dst_path))
        list_dirs: list[str] = self.list_dir.list_directories(path=Path("."))
        logger.info("List directories: %s", list_dirs)
        self.copy_dir.copy_directory(src=src_path, dst=dst_path)
        self.remove_dir.remove_directory(dir_name=str(src_path))
        self.remove_dir.remove_directory(dir_name=str(dst_path))
        list_dirs: list[str] = self.list_dir.list_directories(path=Path("."))
        logger.info("List directories: %s", list_dirs)
