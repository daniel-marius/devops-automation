from pathlib import Path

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
