from pathlib import Path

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
    CopyDirectory().copy_directory(source, destination)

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
    CopyDirectory().copy_directory(source, destination)

    assert (destination / "current.txt").read_text() == "current"
    assert not (destination / "stale.txt").exists()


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
