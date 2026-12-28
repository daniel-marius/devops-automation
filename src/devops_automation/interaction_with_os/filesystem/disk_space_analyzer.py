"""Disk space analyzer to find the largest files in a directory."""

import heapq
import os
from pathlib import Path


def format_size(size: float) -> str:
    """Format a file size in bytes into a human-readable string."""

    for unit in ["B", "KB", "MB", "GB"]:
        # Convert in 1024-byte steps until the value fits the current unit.
        if size < 1024:
            return f"{size:.2f} {unit}"
        size /= 1024
    return f"{size:.2f} TB"


def find_largest(
    folder: str | os.PathLike[str],
    limit: int,
) -> tuple[list[tuple[int, str]], int, int]:
    """Recursively scan a directory and find the largest files.

    Parameters:
    - folder: The directory path to scan.
    - limit: The maximum number of largest files to retain.

    Returns:
    - A tuple containing:
      - A list of tuples (size, path) of the largest files, sorted largest-first.
      - The total number of files scanned.
      - The total number of errors encountered.
    """

    # bool is an int subclass, but it is not a meaningful result limit.
    if isinstance(limit, bool) or not isinstance(limit, int):
        raise TypeError("limit must be an integer")
    if limit < 0:
        raise ValueError("limit cannot be negative")

    root_path: Path = Path(folder)
    if not root_path.is_dir():
        raise NotADirectoryError(f"{root_path} is not a directory")

    heap: list[tuple[int, str]] = []
    scanned: int = 0
    errors: int = 0
    for root, _, files in os.walk(root_path):
        for name in files:
            path: Path = Path(root) / name
            try:
                # Ignore symlinks so their targets are not counted as separate files.
                if not path.is_symlink():
                    size: int = path.stat().st_size
                    # Count readable files even when limit is zero.
                    scanned += 1

                    if limit > 0:
                        heapq.heappush(heap, (size, str(path)))

                        # The heap root is the smallest retained file; discard it past the limit.
                        if len(heap) > limit:
                            heapq.heappop(heap)
            except OSError:
                # Continue scanning after a file cannot be inspected.
                errors += 1
    # Return files largest-first, followed by scan and error counts.
    return sorted(heap, reverse=True), scanned, errors
