"""Manage OS directories with secure operations and logging."""

import logging
import os
import stat
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
from types import TracebackType
from typing import Self

logger: logging.Logger = logging.getLogger(__name__)


class SecureDirectories:
    """Operate relative to a trusted root directory on POSIX systems.

    The root and directories under it must not be renamed by untrusted users
    while operations are in progress. Concurrent replacement of a file between
    its type check and removal may cause a different directory entry to be
    unlinked, although symbolic links are never followed.
    """

    def __init__(self, allowed_root: Path | None = None) -> None:
        """Initialize the secure directories manager."""

        if os.name != "posix":
            raise NotImplementedError("POSIX is required")

        self.allowed_root: Path = (
            allowed_root if allowed_root is not None else Path.cwd()
        ).resolve(strict=True)

        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        flags |= getattr(os, "O_CLOEXEC", 0)

        self.root_fd: int | None = os.open(self.allowed_root, flags)

        try:
            if not stat.S_ISDIR(os.fstat(self.root_fd).st_mode):
                raise NotADirectoryError(self.allowed_root)
        except BaseException:
            os.close(self.root_fd)
            raise

    def close(self) -> None:
        """Close the root directory file descriptor."""

        if self.root_fd is not None:
            os.close(self.root_fd)
            self.root_fd = None

    def __enter__(self) -> Self:
        """Enter the context manager."""

        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Exit the context manager."""

        self.close()

    def traverse(
        self,
        path: str | os.PathLike[str] = ".",
    ) -> None:
        """Traverse the directory tree starting from the given path."""

        parts = self._parts(path, allow_root=True)
        directory_fd = self._open_dir(parts)

        try:
            self._walk(directory_fd, str(path))
        finally:
            os.close(directory_fd)

    def secure_mkdir(
        self,
        directory_path: str | os.PathLike[str],
    ) -> None:
        """Create a secure directory with restricted permissions."""

        with self._parent(directory_path) as (parent_fd, dirname):
            os.mkdir(
                dirname,
                mode=0o700,
                dir_fd=parent_fd,
            )

            logger.info("Created directory: %s", dirname)

    def secure_remove(
        self,
        file_path: str | os.PathLike[str],
    ) -> None:
        """Securely remove a regular file."""

        with self._parent(file_path) as (parent_fd, filename):
            info = os.stat(
                filename,
                dir_fd=parent_fd,
                follow_symlinks=False,
            )

            if not stat.S_ISREG(info.st_mode):
                raise ValueError("Target must be a regular file")

            os.unlink(filename, dir_fd=parent_fd)

            logger.info("Removed: %s", filename)

    def _parts(
        self,
        path: str | os.PathLike[str],
        allow_root: bool = False,
    ) -> tuple[str, ...]:

        path = Path(path)

        if ".." in path.parts:
            raise ValueError("Invalid path component")

        if path.is_absolute():
            absolute = Path(os.path.abspath(path))

            try:
                path = absolute.relative_to(self.allowed_root)
            except ValueError as exc:
                raise ValueError("Path outside allowed root") from exc

        parts = path.parts

        if any(part in {"..", ".", ""} for part in parts):
            raise ValueError("Invalid path component")

        if not parts and not allow_root:
            raise ValueError("Root cannot be used as a file")

        return parts

    def _open_dir(self, parts: tuple[str, ...]) -> int:
        if self.root_fd is None:
            raise ValueError("SecureDirectories is closed")

        fd = os.dup(self.root_fd)

        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        flags |= getattr(os, "O_CLOEXEC", 0)

        try:
            for part in parts:
                next_fd = os.open(
                    part,
                    flags,
                    dir_fd=fd,
                )

                os.close(fd)
                fd = next_fd

            return fd

        except Exception:
            os.close(fd)
            raise

    @contextmanager
    def _parent(
        self,
        path: str | os.PathLike[str],
    ) -> Generator[tuple[int, str]]:

        parts = self._parts(path)

        parent_fd = self._open_dir(parts[:-1])

        try:
            yield parent_fd, parts[-1]
        finally:
            os.close(parent_fd)

    def _walk(self, directory_fd: int, display_path: str) -> None:

        scan_fd = os.dup(directory_fd)

        try:
            with os.scandir(scan_fd) as entries:
                for entry in entries:
                    try:
                        info = os.stat(
                            entry.name,
                            dir_fd=directory_fd,
                            follow_symlinks=False,
                        )
                    except FileNotFoundError:
                        continue

                    if stat.S_ISLNK(info.st_mode):
                        logger.warning(
                            "Skipping symbolic link: %s",
                            entry.name,
                        )
                        continue

                    if stat.S_ISDIR(info.st_mode):
                        logger.info(
                            "Dir: %s",
                            os.path.join(display_path, entry.name),
                        )

                        flags = (
                            os.O_RDONLY
                            | os.O_DIRECTORY
                            | os.O_NOFOLLOW
                            | getattr(os, "O_CLOEXEC", 0)
                        )

                        try:
                            child_fd = os.open(
                                entry.name,
                                flags,
                                dir_fd=directory_fd,
                            )
                        except (FileNotFoundError, NotADirectoryError, OSError) as exc:
                            logger.warning(
                                "Cannot safely open directory %s: %s",
                                entry.name,
                                exc,
                            )
                            continue

                        try:
                            if stat.S_ISDIR(os.fstat(child_fd).st_mode):
                                self._walk(
                                    child_fd,
                                    os.path.join(display_path, entry.name),
                                )
                        finally:
                            os.close(child_fd)

                    elif stat.S_ISREG(info.st_mode):
                        logger.info(
                            "File: %s",
                            os.path.join(display_path, entry.name),
                        )

                    else:
                        logger.warning(
                            "Skipping special filesystem entry: %s",
                            entry.name,
                        )
        finally:
            os.close(scan_fd)
