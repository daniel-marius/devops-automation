import errno
import logging
import os
import stat
from pathlib import Path

import pytest

from devops_automation.interaction_with_os.filesystem.os_directories import (
    SecureDirectories,
)

LOGGER_NAME = "devops_automation.interaction_with_os.filesystem.os_directories"
pytestmark = pytest.mark.skipif(os.name != "posix", reason="POSIX is required")


def test_create_directory_rejects_existing_directory(tmp_path: Path) -> None:
    directory = tmp_path / "created"
    with SecureDirectories(tmp_path) as directories:
        directories.secure_mkdir(directory)
        with pytest.raises(FileExistsError):
            directories.secure_mkdir(directory)

    assert directory.is_dir()


def test_create_directory_does_not_change_the_process_working_directory(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    with SecureDirectories() as directories:
        directories.secure_mkdir("target")

    assert Path.cwd() == tmp_path
    assert (tmp_path / "target").is_dir()


def test_delete_file_preserves_other_files(tmp_path: Path) -> None:
    original = tmp_path / "original.txt"
    original.write_text("contents")
    other = tmp_path / "other.txt"
    other.write_text("keep")

    with SecureDirectories(tmp_path) as directories:
        directories.secure_remove(original)
    assert not original.exists()
    assert other.read_text() == "keep"


def test_delete_rejects_file_outside_allowed_root(tmp_path: Path) -> None:
    allowed_root = tmp_path / "allowed"
    allowed_root.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("keep")

    with (
        SecureDirectories(allowed_root) as directories,
        pytest.raises(ValueError, match="outside allowed root"),
    ):
        directories.secure_remove(outside)

    assert outside.read_text() == "keep"


def test_delete_rejects_symlink(tmp_path: Path) -> None:
    outside = tmp_path / "outside.txt"
    outside.write_text("keep")
    link = tmp_path / "linked.txt"
    link.symlink_to(outside)

    with (
        SecureDirectories(tmp_path) as directories,
        pytest.raises(ValueError, match="regular file"),
    ):
        directories.secure_remove(link)

    assert link.is_symlink()
    assert outside.read_text() == "keep"


def test_traverse_logs_nested_files(
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    nested_directory = tmp_path / "nested"
    nested_directory.mkdir()
    top_level_file = tmp_path / "top.txt"
    top_level_file.write_text("top")
    nested_file = nested_directory / "nested.txt"
    nested_file.write_text("nested")
    with (
        SecureDirectories(tmp_path) as directories,
        caplog.at_level(logging.INFO, logger=LOGGER_NAME),
    ):
        directories.traverse(tmp_path)

    assert f"Dir: {nested_directory}" in caplog.messages
    assert f"File: {top_level_file}" in caplog.messages
    assert f"File: {nested_file}" in caplog.messages


def test_paths_cannot_escape_or_use_parent_components(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.write_text("keep")

    with SecureDirectories(root) as directories:
        for path in ("../outside", outside, root / "missing" / ".." / "file"):
            with pytest.raises(ValueError):
                directories.secure_remove(path)

    assert outside.read_text() == "keep"


def test_symlinks_are_not_followed(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    root = tmp_path / "root"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    target = outside / "target"
    target.write_text("keep")
    (root / "link").symlink_to(outside, target_is_directory=True)
    (root / "file-link").symlink_to(target)

    with SecureDirectories(root) as directories:
        with pytest.raises(OSError):
            directories.secure_remove("link/target")
        with pytest.raises(OSError):
            directories.secure_mkdir("link/new")
        with pytest.raises(ValueError, match="regular file"):
            directories.secure_remove("file-link")
        with caplog.at_level(logging.INFO):
            directories.traverse()

    assert target.read_text() == "keep"
    assert not (outside / "new").exists()
    assert not any("target" in message for message in caplog.messages)


def test_remove_rejects_special_files(tmp_path: Path) -> None:
    fifo = tmp_path / "pipe"
    os.mkfifo(fifo)

    with (
        SecureDirectories(tmp_path) as directories,
        pytest.raises(ValueError, match="regular file"),
    ):
        directories.secure_remove("pipe")

    assert fifo.exists()


def test_create_remove_and_traverse(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    with SecureDirectories(tmp_path) as directories:
        directories.secure_mkdir("nested")
        nested = tmp_path / "nested"
        assert stat.S_IMODE(nested.stat().st_mode) & 0o077 == 0
        target = nested / "target"
        target.write_text("contents")
        with caplog.at_level(logging.INFO):
            directories.traverse()
        assert "File: ./nested/target" in caplog.messages
        directories.secure_remove("nested/target")
        assert not target.exists()


def test_close_is_idempotent_and_operations_fail_after_close(tmp_path: Path) -> None:
    directories = SecureDirectories(tmp_path)
    root_fd = directories.root_fd
    directories.close()
    directories.close()

    assert root_fd is not None
    with pytest.raises(OSError):
        os.fstat(root_fd)
    with pytest.raises(ValueError, match="closed"):
        directories.traverse()


def test_context_closes_root_when_body_raises(tmp_path: Path) -> None:
    root_fd = None
    with (
        pytest.raises(RuntimeError, match="failure"),
        SecureDirectories(tmp_path) as directories,
    ):
        root_fd = directories.root_fd
        raise RuntimeError("failure")

    assert root_fd is not None
    with pytest.raises(OSError):
        os.fstat(root_fd)


def test_initialization_closes_root_when_stat_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    original_fstat = os.fstat
    original_open = os.open
    opened_fds: list[int] = []

    def track_open(
        path: str | os.PathLike[str], flags: int, *args: int, **kwargs: int
    ) -> int:
        fd = original_open(path, flags, *args, **kwargs)
        if path == tmp_path and flags & os.O_DIRECTORY:
            opened_fds.append(fd)
        return fd

    def fail_fstat(fd: int) -> os.stat_result:
        if fd in opened_fds:
            raise OSError("stat failed")
        return original_fstat(fd)

    monkeypatch.setattr(os, "open", track_open)
    monkeypatch.setattr(os, "fstat", fail_fstat)
    with pytest.raises(OSError, match="stat failed"):
        SecureDirectories(tmp_path)

    assert len(opened_fds) == 1
    with pytest.raises(OSError) as exc_info:
        original_fstat(opened_fds[0])
    assert exc_info.value.errno == errno.EBADF
