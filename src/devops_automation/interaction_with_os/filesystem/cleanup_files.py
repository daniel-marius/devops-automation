"""Clean old files using descriptor-relative filesystem operations."""

import logging
import os
import stat
import time
from pathlib import Path

logger = logging.getLogger(__name__)


def clean_old_files(
    folder: str | os.PathLike[str],
    days: int = 30,
    delete: bool = False,
) -> None:
    """
    CWE-367 - Time-of-check Time-of-use (TOCTOU) Race Condition
    Clean old files without following symlinks in the root path or tree.
    Logs the files that would be deleted or have been deleted.
    Directory ancestors and scanned directories must not be movable or writable
    by untrusted users. A file can be replaced between its final check and
    unlink, so the checks cannot guarantee which entry is removed.
    Parameters:
    - folder: The directory to scan for old files.
    - days: The age threshold in days for files to be considered old.
    - delete: If True, old files will be deleted; otherwise, only logged.
    """

    if not isinstance(days, int) or isinstance(days, bool):
        raise TypeError("days must be an integer")

    if days < 1:
        raise ValueError("days must be a positive integer")

    if not hasattr(os, "O_NOFOLLOW") or os.open not in os.supports_dir_fd:
        raise NotImplementedError(
            "This implementation requires POSIX O_NOFOLLOW and dir_fd support"
        )

    root_input: Path = Path(folder)
    if ".." in root_input.parts:
        raise ValueError("Root path must not contain parent components")
    root: Path = Path(os.path.abspath(root_input))
    flags: int = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    root_fd: int = os.open(root.anchor, flags)
    try:
        for component in root.parts[1:]:
            next_fd = os.open(component, flags, dir_fd=root_fd)
            os.close(root_fd)
            root_fd = next_fd
    except NotADirectoryError as exc:
        os.close(root_fd)
        raise NotADirectoryError(f"{root_input} is not a directory") from exc
    except BaseException:
        os.close(root_fd)
        raise

    cutoff: float = time.time() - days * 86400
    count: int = 0
    total_bytes: int = 0

    def scan_directory(directory_fd: int, relative_directory: Path = Path()) -> None:
        """Recursively scan the directory for old files and optionally delete them."""

        nonlocal count, total_bytes

        for name in os.listdir(directory_fd):
            relative_path: Path = relative_directory / name
            absolute_path: Path = root / relative_path
            try:
                # Inspect the directory entry without following symlinks.
                initial = os.stat(
                    name,
                    dir_fd=directory_fd,
                    follow_symlinks=False,
                )

                # Skip symbolic links.
                if stat.S_ISLNK(initial.st_mode):
                    continue

                # Handle subdirectories using their own file descriptors.
                if stat.S_ISDIR(initial.st_mode):
                    child_fd = os.open(
                        name,
                        os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                        dir_fd=directory_fd,
                    )

                    try:
                        child_info = os.fstat(child_fd)

                        # Ensure the opened directory matches the entry inspected.
                        if (
                            initial.st_dev == child_info.st_dev
                            and initial.st_ino == child_info.st_ino
                        ):
                            scan_directory(child_fd, relative_path)
                    finally:
                        os.close(child_fd)

                    continue

                # Only regular files are eligible.
                if not stat.S_ISREG(initial.st_mode):
                    continue

                if initial.st_atime >= cutoff:
                    continue

                if not delete:
                    total_bytes += initial.st_size
                    logger.info("Path: %s", absolute_path)
                    continue

                # Open the file without following symbolic links.
                file_fd = os.open(
                    name,
                    os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                    dir_fd=directory_fd,
                )

                try:
                    opened = os.fstat(file_fd)

                    # Verify that the opened file is the original file.
                    if (
                        not stat.S_ISREG(opened.st_mode)
                        or initial.st_dev != opened.st_dev
                        or initial.st_ino != opened.st_ino
                    ):
                        continue

                    # Check the directory entry again.
                    current = os.stat(
                        name,
                        dir_fd=directory_fd,
                        follow_symlinks=False,
                    )

                    if (
                        current.st_dev != opened.st_dev
                        or current.st_ino != opened.st_ino
                        or not stat.S_ISREG(current.st_mode)
                    ):
                        continue

                    # Remove the entry relative to the open directory.
                    os.unlink(name, dir_fd=directory_fd)

                    count += 1
                    total_bytes += opened.st_size
                    logger.info("File deleted: %s", absolute_path)

                finally:
                    os.close(file_fd)

            except FileNotFoundError:
                logger.warning("File disappeared during cleanup: %s", name)

            except OSError as error:
                logger.error("File ignored: %s: %s", name, error)

    try:
        scan_directory(directory_fd=root_fd)
    finally:
        os.close(fd=root_fd)

    if delete:
        logger.info("Number of files deleted: %d", count)
        logger.info("Space freed: %.2f MiB", total_bytes / 1024**2)
    else:
        logger.info("Cleanup finished")
        logger.info("Space to free: %.2f MiB", total_bytes / 1024**2)
