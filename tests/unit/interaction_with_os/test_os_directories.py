import logging
from pathlib import Path

import pytest

from devops_automation.interaction_with_os.filesystem.os_directories import (
    Action,
    OsDirectories,
)

LOGGER_NAME = "devops_automation.interaction_with_os.filesystem.os_directories"


def test_create_directory_is_idempotent(tmp_path: Path) -> None:
    directory = tmp_path / "created"
    os_directories = OsDirectories(tmp_path)

    # Creating the same directory twice should remain safe.
    os_directories.create_ch_dir(directory)
    os_directories.create_ch_dir(directory)

    assert directory.is_dir()


def test_change_directory_changes_the_process_working_directory(
    tmp_path: Path,
    monkeypatch,
) -> None:
    # monkeypatch restores the original working directory when the test ends.
    monkeypatch.chdir(tmp_path)
    target = tmp_path / "target"
    target.mkdir()

    # CHANGE updates the process cwd; monkeypatch restores it during teardown.
    OsDirectories().create_ch_dir(target, Action.CHANGE)

    assert Path.cwd() == target


def test_rename_and_delete_file_actions(tmp_path: Path) -> None:
    original = tmp_path / "original.txt"
    original.write_text("contents")
    renamed = tmp_path / "rename.txt"
    os_directories = OsDirectories(tmp_path)

    # RENAME uses the default target name, then DELETE removes the renamed file.
    os_directories.rename_delete_files(original, Action.RENAME)

    assert not original.exists()
    assert renamed.read_text() == "contents"

    os_directories.rename_delete_files(renamed)

    assert not renamed.exists()


def test_delete_rejects_file_outside_allowed_root(tmp_path: Path) -> None:
    allowed_root = tmp_path / "allowed"
    allowed_root.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("keep")

    with pytest.raises(ValueError, match="must be inside allowed root"):
        OsDirectories(allowed_root).rename_delete_files(outside)

    assert outside.read_text() == "keep"


def test_rename_rejects_symlink_destination(tmp_path: Path) -> None:
    source = tmp_path / "source.txt"
    source.write_text("contents")
    outside = tmp_path / "outside.txt"
    outside.write_text("keep")
    destination = tmp_path / "linked.txt"
    destination.symlink_to(outside)

    with pytest.raises(ValueError, match="must not be a symlink"):
        OsDirectories(tmp_path).rename_delete_files(
            source,
            Action.RENAME,
            new_name="linked.txt",
        )

    assert source.read_text() == "contents"
    assert outside.read_text() == "keep"


def test_traverse_logs_nested_files_in_both_modes(
    tmp_path: Path,
    caplog,
) -> None:
    nested_directory = tmp_path / "nested"
    nested_directory.mkdir()
    top_level_file = tmp_path / "top.txt"
    top_level_file.write_text("top")
    nested_file = nested_directory / "nested.txt"
    nested_file.write_text("nested")
    os_directories = OsDirectories()

    # Default traversal includes directories and recursively logs their files.
    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        os_directories.traverse(tmp_path)

    assert f"Dir: {nested_directory}" in caplog.messages
    assert str(top_level_file) in caplog.messages
    assert str(nested_file) in caplog.messages

    caplog.clear()
    # tr_all uses os.walk and logs file names from every depth.
    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        os_directories.traverse(tmp_path, tr_all=True)

    assert set(caplog.messages) == {"File top.txt", "File nested.txt"}
