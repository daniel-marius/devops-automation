import logging
import os
import time
from pathlib import Path

logger: logging.Logger = logging.getLogger(__name__)


def clean_old_files(
    folder: str | os.PathLike[str],
    days: int = 30,
    delete: bool = False,
) -> None:
    if not isinstance(days, int) or isinstance(days, bool):
        raise TypeError("days must be an integer")
    if days < 1:
        raise ValueError("days must be a positive integer")

    root = Path(folder)
    if not root.is_dir():
        raise NotADirectoryError(f"{root} is not a directory")

    # Files are considered old based on their last-access time.
    cutoff: float = time.time() - days * 86400
    count: int = 0
    total_bytes: int = 0

    for path in root.rglob("*"):
        # Skip symlinks so cleanup cannot remove a target outside the selected tree.
        if path.is_symlink() or not path.is_file():
            continue

        try:
            info = path.stat()
            if info.st_atime >= cutoff:
                continue

            if delete:
                path.unlink()
                count += 1
                total_bytes += info.st_size
                logger.info("File deleted: %s", path)
            else:
                total_bytes += info.st_size
                logger.info("Path: %s", path)
        except OSError as error:
            logger.error("File ignored: %s: %s", path, error)

    if delete:
        logger.info("Number of files deleted: %d", count)
        logger.info("Space freed: %.2f MiB", total_bytes / 1024**2)
    else:
        logger.info("Cleanup finished")
        logger.info("Space to free: %.2f MiB", total_bytes / 1024**2)
