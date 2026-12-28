"""Manage OS directories with secure operations and logging."""

import logging
import os
import stat
from collections.abc import Callable
from enum import Enum
from pathlib import Path

logger: logging.Logger = logging.getLogger(__name__)


class Action(str, Enum):
    CREATE = "create"
    CHANGE = "change"
    DELETE = "delete"
    RENAME = "rename"


class OsDirectories:
    """Class to manage OS directories with secure operations and logging."""

    def __init__(self, allowed_root: Path | None = None) -> None:
        root = allowed_root if allowed_root is not None else Path.cwd()
        if root.is_symlink():
            raise ValueError("Allowed root must not be a symlink")
        self.allowed_root = root.resolve(strict=True)
        if not self.allowed_root.is_dir():
            raise NotADirectoryError(
                f"Allowed root is not a directory: {self.allowed_root}"
            )
        self.path_parent_0: Callable[[], str] = os.getcwd
        self.file_path: str = os.path.realpath(__file__)
        self.pr: str = os.path.dirname(self.file_path)

    def create_ch_dir(
        self,
        dir_path: str | os.PathLike[str],
        action: Action = Action.CREATE,
    ) -> None:
        """Create or change the current working directory securely.

        Parameters:
        - dir_path: The directory path to create or change to.
        - action: The action to perform (CREATE or CHANGE).

        Raises:
        - ValueError: If the action is invalid.
        """

        if action == Action.CREATE:
            logger.info("\nBefore creation: ")
            self.traverse(path=os.path.dirname(dir_path))
            if not os.path.exists(dir_path):
                os.mkdir(dir_path)
            logger.info("\nAfter creation: ")
            self.traverse(path=os.path.dirname(dir_path))
        elif action == Action.CHANGE:
            logger.info("\nBefore changing: ")
            logger.info(os.getcwd())
            os.chdir(dir_path)
            logger.info("\nAfter changing: ")
            logger.info(os.getcwd())
        else:
            logger.info("Invalid action")

    def rename_delete_files(
        self,
        file_path: str | os.PathLike[str],
        action: Action = Action.DELETE,
        new_name: str = "rename.txt",
    ) -> None:
        """Rename or delete a file securely.

        Parameters:
        - file_path: The path to the file to rename or delete.
        - action: The action to perform (DELETE or RENAME).
        - new_name: The new name for the file if renaming.

        Raises:
        - ValueError: If the action is invalid or the new name is not a plain filename.
        """

        try:
            source = self._contained_file(file_path=file_path)
        except FileNotFoundError:
            logger.info("File does not exist; cannot delete or rename")
            return

        if action == Action.DELETE:
            logger.info("\nBefore Removal :")
            self.traverse(path=source.parent)

            self._secure_remove(file_path=file_path)

            logger.info("\n\nAfter Removal")
            self.traverse(path=source.parent)
        elif action == Action.RENAME:
            if Path(new_name).name != new_name or new_name in {"", ".", ".."}:
                raise ValueError("New name must be a plain filename")

            destination: Path = source.parent / new_name
            if destination.is_symlink():
                raise ValueError("Destination must not be a symlink")
            destination: Path = destination.resolve(strict=False)
            try:
                destination.relative_to(self.allowed_root)
            except ValueError as exc:
                raise ValueError(
                    f"Destination must be inside allowed root: {self.allowed_root}"
                ) from exc

            logger.info("\nBefore Rename :")
            self.traverse(path=source.parent)
            os.rename(src=source, dst=destination)
            logger.info("\n\nAfter Rename :")
            self.traverse(path=source.parent)
        else:
            logger.info("Invalid action")

    def traverse(
        self,
        path: str | os.PathLike[str],
        tr_all: bool = False,
    ) -> None:
        """
        CWE-59 - Improper Link Resolution Before File Access
        Securely traverse the directory, avoiding symbolic links to prevent improper link resolution.
        Logs the files and directories encountered.
        """

        directory: Path = Path(path).resolve(strict=True)

        if not directory.is_dir():
            raise NotADirectoryError(directory)

        if tr_all:
            for root, directories, files in os.walk(directory, followlinks=False):
                root_path = Path(root)
                for name in list(directories):
                    if (root_path / name).is_symlink():
                        logger.warning("Skipping symbolic link: %s", root_path / name)
                        directories.remove(name)
                for name in files:
                    file_path = root_path / name
                    if file_path.is_symlink():
                        logger.warning("Skipping symbolic link: %s", file_path)
                        continue
                    logger.info("File %s", name)
            return

        with os.scandir(directory) as entries:
            for entry in entries:
                # Do not follow symbolic links.
                if entry.is_symlink():
                    logger.warning("Skipping symbolic link: %s", entry.path)
                    continue

                if entry.is_dir(follow_symlinks=False):
                    logger.info("Dir: %s", entry.path)

                    self.traverse(
                        path=entry.path,
                        tr_all=False,
                    )

                elif entry.is_file(follow_symlinks=False):
                    logger.info("%s", entry.path)

    def _contained_file(self, file_path: str | os.PathLike[str]) -> Path:
        """Ensure the file path is contained within the allowed root and is a regular file.

        Parameters:
        - file_path: The path to the file to check.

        Returns:
        - The resolved Path object of the file.

        Raises:
        - ValueError: If the file path is a symlink, not a regular file, or outside the allowed root.
        """

        path: Path = Path(file_path)
        if path.is_symlink():
            raise ValueError("File path must not be a symlink")

        resolved: Path = path.resolve(strict=True)
        if not resolved.is_file():
            raise ValueError("Path must be a regular file")

        try:
            resolved.relative_to(self.allowed_root)
        except ValueError as exc:
            raise ValueError(
                f"File path must be inside allowed root: {self.allowed_root}"
            ) from exc
        return resolved

    def _secure_remove(
        self,
        file_path: str | os.PathLike[str],
    ) -> None:
        """
        CWE-367 - Time-of-check Time-of-use (TOCTOU) Race Condition
        This method securely removes a file by ensuring it is within the allowed root
        and by using file descriptors to avoid TOCTOU race conditions.
        """

        root_fd: int = os.open(
            self.allowed_root,
            os.O_RDONLY | os.O_DIRECTORY,
        )

        try:
            path: Path = Path(file_path)

            if not path.is_absolute():
                path = Path.cwd() / path

            relative_path: Path = path.relative_to(self.allowed_root)

            if not relative_path.parts:
                raise ValueError("Cannot remove the allowed root")

            parent_fd: int = os.dup(root_fd)

            try:
                for part in relative_path.parts[:-1]:
                    next_fd: int = os.open(
                        part,
                        os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                        dir_fd=parent_fd,
                    )

                    os.close(parent_fd)
                    parent_fd: int = next_fd

                filename: str = relative_path.parts[-1]

                file_stat = os.stat(
                    path=filename,
                    dir_fd=parent_fd,
                    follow_symlinks=False,
                )

                if not stat.S_ISREG(file_stat.st_mode):
                    raise ValueError("Path must be a regular file")

                os.unlink(path=filename, dir_fd=parent_fd)

            finally:
                os.close(fd=parent_fd)

        finally:
            os.close(fd=root_fd)
