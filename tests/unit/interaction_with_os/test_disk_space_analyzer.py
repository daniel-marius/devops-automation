import os
from pathlib import Path

import pytest

from devops_automation.interaction_with_os.filesystem.disk_space_analyzer import (
    find_largest,
    format_size,
)


@pytest.mark.parametrize(
    ("size", "expected"),
    [
        (0, "0.00 B"),
        (1023, "1023.00 B"),
        (1024, "1.00 KB"),
        (1024**2, "1.00 MB"),
        (1024**3, "1.00 GB"),
        (1024**4, "1.00 TB"),
    ],
)
def test_format_size_uses_binary_units(size: int, expected: str) -> None:
    # Check each unit boundary so conversion uses 1024 consistently.
    assert format_size(size) == expected


def test_find_largest_returns_top_files_and_skips_symlinks(tmp_path: Path) -> None:
    root = tmp_path / "files"
    root.mkdir()
    largest = root / "largest.bin"
    largest.write_bytes(b"a" * 10)
    smaller = root / "smaller.bin"
    smaller.write_bytes(b"b" * 5)
    smallest = root / "smallest.bin"
    smallest.write_bytes(b"c" * 2)
    symlink_target = tmp_path / "outside.bin"
    symlink_target.write_bytes(b"d" * 20)
    (root / "linked.bin").symlink_to(symlink_target)

    # Only the two largest regular files should be returned.
    result, scanned, errors = find_largest(root, limit=2)

    assert result == [
        (10, str(largest)),
        (5, str(smaller)),
    ]
    assert scanned == 3
    assert errors == 0


def test_find_largest_counts_stat_errors(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    good_file = tmp_path / "good.bin"
    good_file.write_bytes(b"good")
    unreadable_file = tmp_path / "unreadable.bin"
    unreadable_file.write_bytes(b"unreadable")
    original_stat = Path.stat

    def stat_with_error(path: Path) -> os.stat_result:
        if path.name == unreadable_file.name:
            raise PermissionError("permission denied")
        return original_stat(path)

    # Simulate one inaccessible file without changing real filesystem permissions.
    monkeypatch.setattr(Path, "stat", stat_with_error)

    result, scanned, errors = find_largest(str(tmp_path), limit=5)

    assert result == [(4, str(good_file))]
    assert scanned == 1
    assert errors == 1


def test_find_largest_allows_zero_limit(tmp_path: Path) -> None:
    (tmp_path / "file.bin").write_bytes(b"content")

    # A zero limit still scans files but intentionally returns no entries.
    result, scanned, errors = find_largest(tmp_path, limit=0)

    assert result == []
    assert scanned == 1
    assert errors == 0


def test_find_largest_rejects_non_directory_paths(tmp_path: Path) -> None:
    file_path = tmp_path / "file.txt"
    file_path.write_text("contents")

    with pytest.raises(NotADirectoryError, match="is not a directory"):
        find_largest(file_path, limit=1)


def test_find_largest_rejects_negative_limit(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="cannot be negative"):
        find_largest(tmp_path, limit=-1)
