import os
from collections.abc import Iterable
from fnmatch import fnmatch
from pathlib import Path


def find_files(
    pattern: str,
    folders: Iterable[str | os.PathLike[str]],
) -> list[Path]:
    """Find matching regular files recursively, using case-insensitive patterns."""
    matches: set[Path] = set()
    normalized_pattern = pattern.lower()

    for folder in folders:
        root: Path = Path(folder).expanduser()

        # Ignore missing paths and non-directories while searching other roots.
        if not root.is_dir():
            continue

        for path in root.rglob("*"):
            try:
                if fnmatch(path.name.lower(), normalized_pattern) and path.is_file():
                    matches.add(path)
            except OSError:
                # A file may disappear or become inaccessible during the scan.
                continue

    # Sets deduplicate overlapping roots; sorting makes the result deterministic.
    return sorted(matches)
