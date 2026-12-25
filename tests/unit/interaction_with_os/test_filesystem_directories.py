from pathlib import Path

import pytest

from devops_automation.interaction_with_os.filesystem.copy_directory import (
    CopyDirectory,
)
from devops_automation.interaction_with_os.filesystem.create_directory import (
    CreateDirectory,
)
from devops_automation.interaction_with_os.filesystem.list_directories import (
    ListDirectories,
)
from devops_automation.interaction_with_os.filesystem.remove_directory import (
    RemoveDirectory,
)


def test_create_directory_creates_directory_in_current_working_directory(
    tmp_path: Path,
    monkeypatch,
) -> None:
    # Temporarily use the test directory as cwd; pytest restores it after the test.
    monkeypatch.chdir(tmp_path)

    result = CreateDirectory().create_directory("new-directory")

    assert result == tmp_path
    assert (tmp_path / "new-directory").is_dir()


def test_create_directory_does_not_fail_when_directory_already_exists(
    tmp_path: Path,
    monkeypatch,
    capsys,
) -> None:
    # Temporarily use the test directory as cwd; pytest restores it after the test.
    monkeypatch.chdir(tmp_path)
    directory = tmp_path / "existing-directory"
    directory.mkdir()

    result = CreateDirectory().create_directory(directory.name)

    assert result == tmp_path
    assert capsys.readouterr().out == ""


def test_remove_directory_removes_existing_empty_directory(
    tmp_path: Path,
    monkeypatch,
) -> None:
    # Temporarily use the test directory as cwd; pytest restores it after the test.
    monkeypatch.chdir(tmp_path)
    directory = tmp_path / "to-remove"
    directory.mkdir()

    result = RemoveDirectory().remove_directory(directory.name)

    assert result == tmp_path
    assert not directory.exists()


def test_remove_directory_returns_none_when_directory_is_missing(
    tmp_path: Path,
    monkeypatch,
) -> None:
    # Temporarily use the test directory as cwd; pytest restores it after the test.
    monkeypatch.chdir(tmp_path)

    result = RemoveDirectory().remove_directory("missing-directory")

    assert result is None


def test_copy_directory_copies_contents_and_preserves_source(
    tmp_path: Path,
) -> None:
    source = tmp_path / "source"
    (source / "nested").mkdir(parents=True)
    (source / "top-level.txt").write_text("source")
    (source / "nested" / "nested.txt").write_text("nested")
    destination = tmp_path / "destination"

    # Copy nested content while leaving the source tree unchanged.
    CopyDirectory(tmp_path).copy_directory(source, destination)

    assert (destination / "top-level.txt").read_text() == "source"
    assert (destination / "nested" / "nested.txt").read_text() == "nested"
    assert (source / "top-level.txt").read_text() == "source"
    assert (source / "nested" / "nested.txt").read_text() == "nested"


def test_copy_directory_replaces_existing_destination(tmp_path: Path) -> None:
    source = tmp_path / "source"
    source.mkdir()
    (source / "current.txt").write_text("current")
    destination = tmp_path / "destination"
    destination.mkdir()
    (destination / "stale.txt").write_text("stale")

    # Replacing a destination should remove files that were not in the source.
    CopyDirectory(tmp_path).copy_directory(source, destination)

    assert (destination / "current.txt").read_text() == "current"
    assert not (destination / "stale.txt").exists()


def test_copy_directory_rejects_destination_outside_allowed_root(
    tmp_path: Path,
) -> None:
    allowed_root = tmp_path / "allowed"
    allowed_root.mkdir()
    source = allowed_root / "source"
    source.mkdir()
    outside = tmp_path / "outside"

    with pytest.raises(ValueError, match="must be inside allowed root"):
        CopyDirectory(allowed_root).copy_directory(source, outside)

    assert not outside.exists()


def test_copy_directory_rejects_allowed_root_destination(tmp_path: Path) -> None:
    source = tmp_path / "source"
    source.mkdir()

    with pytest.raises(ValueError, match="cannot be the allowed root"):
        CopyDirectory(tmp_path).copy_directory(source, tmp_path)


def test_copy_directory_rejects_symlink_destination(tmp_path: Path) -> None:
    source = tmp_path / "source"
    source.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    destination = tmp_path / "destination"
    destination.symlink_to(outside, target_is_directory=True)

    with pytest.raises(ValueError, match="must not be a symlink"):
        CopyDirectory(tmp_path).copy_directory(source, destination)

    assert outside.is_dir()


@pytest.mark.parametrize("symlink_type", ["file", "directory"])
def test_copy_directory_rejects_nested_symlinks(
    tmp_path: Path,
    symlink_type: str,
) -> None:
    source = tmp_path / "source"
    source.mkdir()
    outside = tmp_path / "outside"

    if symlink_type == "file":
        outside.write_text("outside")
        (source / "nested-link").symlink_to(outside)
    else:
        outside.mkdir()
        (source / "nested-link").symlink_to(outside, target_is_directory=True)

    destination = tmp_path / "destination"

    with pytest.raises(ValueError, match="Source contains a symlink"):
        CopyDirectory(tmp_path).copy_directory(source, destination)

    assert outside.exists()
    assert not destination.exists()


def test_list_directories_returns_only_direct_subdirectories(tmp_path: Path) -> None:
    nested_directory = tmp_path / "nested"
    nested_directory.mkdir()
    (tmp_path / "file.txt").write_text("not a directory")
    (nested_directory / "child").mkdir()

    # Listing is non-recursive and should exclude ordinary files.
    result = ListDirectories().list_directories(tmp_path)

    assert result == [str(nested_directory)]


def test_list_directories_returns_empty_for_empty_directory(tmp_path: Path) -> None:
    # An existing directory with no subdirectories has an empty listing.
    assert ListDirectories().list_directories(tmp_path) == []


def test_list_directories_returns_empty_for_missing_path(tmp_path: Path) -> None:
    missing_directory = tmp_path / "missing"

    # A missing path is treated as an empty result by this helper.
    assert ListDirectories().list_directories(missing_directory) == []
