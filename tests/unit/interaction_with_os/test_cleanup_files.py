import logging
import os
import time
from pathlib import Path

import pytest

from devops_automation.interaction_with_os.filesystem.cleanup_files import (
    clean_old_files,
)

LOGGER_NAME = "devops_automation.interaction_with_os.filesystem.cleanup_files"


def test_cleanup_dry_run_logs_old_files_without_deleting_them(
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    old_file = tmp_path / "nested" / "old.txt"
    old_file.parent.mkdir()
    old_file.write_text("old")
    recent_file = tmp_path / "recent.txt"
    recent_file.write_text("recent")

    # Backdate both timestamps so the file is unambiguously older than the cutoff.
    old_timestamp = time.time() - 31 * 86400
    os.utime(old_file, (old_timestamp, old_timestamp))

    # A dry run reports the candidate without removing either file.
    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        clean_old_files(tmp_path, days=30)

    assert old_file.is_file()
    assert recent_file.is_file()
    assert caplog.messages == [
        f"Path: {old_file}",
        "Cleanup finished",
        "Space to free: 0.00 MiB",
    ]


def test_cleanup_deletes_old_files_and_skips_symlinks(
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    root = tmp_path / "cleanup"
    root.mkdir()
    old_file = root / "old.txt"
    old_file.write_text("old")
    recent_file = root / "recent.txt"
    recent_file.write_text("recent")
    symlink_target = tmp_path / "outside.txt"
    symlink_target.write_text("outside")
    link = root / "linked.txt"
    link.symlink_to(symlink_target)

    old_timestamp = time.time() - 31 * 86400
    os.utime(old_file, (old_timestamp, old_timestamp))
    os.utime(symlink_target, (old_timestamp, old_timestamp))

    # Delete only the old regular file; the symlink and its external target must survive.
    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        clean_old_files(root, days=30, delete=True)

    assert not old_file.exists()
    assert recent_file.is_file()
    assert link.is_symlink()
    assert symlink_target.is_file()
    assert caplog.messages == [
        f"File deleted: {old_file}",
        "Number of files deleted: 1",
        "Space freed: 0.00 MiB",
    ]


def test_cleanup_rejects_non_directory_paths(tmp_path: Path) -> None:
    file_path = tmp_path / "file.txt"
    file_path.write_text("contents")

    # Reject a file as the cleanup root rather than scanning it.
    with pytest.raises(NotADirectoryError, match="is not a directory"):
        clean_old_files(file_path)


@pytest.mark.parametrize("days", [0, -1])
def test_cleanup_rejects_non_positive_days(tmp_path: Path, days: int) -> None:
    # Non-positive retention periods are invalid for every cleanup mode.
    with pytest.raises(ValueError, match="positive integer"):
        clean_old_files(tmp_path, days=days)


def test_cleanup_rejects_non_integer_days(tmp_path: Path) -> None:
    # bool is an int subclass, but it is not a meaningful number of days.
    with pytest.raises(TypeError, match="must be an integer"):
        clean_old_files(tmp_path, days=True)
