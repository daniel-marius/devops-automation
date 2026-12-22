from pathlib import Path

from devops_automation.interaction_with_os.filesystem.find_files import find_files


def test_find_files_matches_case_insensitively_and_recursively(
    tmp_path: Path,
) -> None:
    nested = tmp_path / "nested"
    nested.mkdir()
    matching_file = nested / "Report.TXT"
    matching_file.write_text("report")
    (tmp_path / "notes.csv").write_text("notes")
    (tmp_path / "folder.txt").mkdir()

    # Match filenames at any depth, without treating matching directory names as files.
    result = find_files("*.txt", [tmp_path])

    assert result == [matching_file]


def test_find_files_deduplicates_overlapping_roots_and_sorts_results(
    tmp_path: Path,
) -> None:
    nested = tmp_path / "nested"
    nested.mkdir()
    first = tmp_path / "a.log"
    first.write_text("first")
    second = nested / "b.log"
    second.write_text("second")

    # The nested file is discovered from both roots but should appear only once.
    result = find_files("*.log", [nested, tmp_path])

    assert result == [first, second]


def test_find_files_ignores_missing_and_non_directory_roots(
    tmp_path: Path,
) -> None:
    file_path = tmp_path / "not-a-directory.txt"
    file_path.write_text("contents")
    missing_folder = tmp_path / "missing"

    # Missing paths and regular files are skipped instead of raising.
    result = find_files("*.txt", [missing_folder, file_path])

    assert result == []


def test_find_files_returns_empty_list_when_pattern_has_no_matches(
    tmp_path: Path,
) -> None:
    (tmp_path / "notes.csv").write_text("notes")

    # An empty result represents a successful search with no matching files.
    assert find_files("*.txt", [tmp_path]) == []
