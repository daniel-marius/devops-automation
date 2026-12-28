"""Data pipeline for creating, listing, and removing directories."""

import logging
from pathlib import Path

from devops_automation.interaction_with_os.filesystem.protocols import (
    CreateDirectoryProtocol,
    ListDirectoriesProtocol,
    RemoveDirectoryProtocol,
)

logger: logging.Logger = logging.getLogger(__name__)


class DataPipeline:
    """Data pipeline for creating, listing, and removing directories."""

    def __init__(
        self,
        create_directory: CreateDirectoryProtocol,
        list_directories: ListDirectoriesProtocol,
        remove_directory: RemoveDirectoryProtocol,
    ) -> None:
        self.create_dir = create_directory
        self.list_dir = list_directories
        self.remove_dir = remove_directory

    def run(self, src_path: Path, dst_path: Path) -> None:
        """Run the data pipeline to create, list, and remove directories.

        Parameters:
        - src_path: The source directory path to create and remove.
        - dst_path: The destination directory path to create and remove.
        """

        # String paths preserve absolute targets while satisfying the directory helpers.
        self.create_dir.create_directory(dir_name=str(src_path))
        self.create_dir.create_directory(dir_name=str(dst_path))
        list_dirs: list[str] = self.list_dir.list_directories(path=Path("."))
        logger.info("List directories: %s", list_dirs)
        self.remove_dir.remove_directory(dir_name=str(src_path))
        self.remove_dir.remove_directory(dir_name=str(dst_path))
        list_dirs: list[str] = self.list_dir.list_directories(path=Path("."))
        logger.info("List directories: %s", list_dirs)
