from pathlib import Path

import pytest

from devops_automation.working_with_files.abc.csv_file import ServerCsvFile
from devops_automation.working_with_files.protocols.csv_file import (
    ServerCsvFileReader,
    ServerCsvFileWriter,
)


@pytest.mark.parametrize(
    "read",
    [
        lambda path: ServerCsvFile().read(path),
        lambda path: ServerCsvFileReader().read(path),
    ],
)
def test_read_reports_missing_input_file(
    tmp_path: Path,
    read,
) -> None:
    missing_path = tmp_path / "missing.csv"

    with pytest.raises(
        FileNotFoundError,
        match=f"Input file not found: '{missing_path}'",
    ) as exc_info:
        read(missing_path)

    assert isinstance(exc_info.value.__cause__, FileNotFoundError)


@pytest.mark.parametrize(
    "write",
    [
        lambda path: ServerCsvFile().write(path, []),
        lambda path: ServerCsvFileWriter().write(path, ""),
    ],
)
def test_write_reports_missing_parent_directory(
    tmp_path: Path,
    write,
) -> None:
    missing_path = tmp_path / "missing-directory" / "output.csv"

    with pytest.raises(
        FileNotFoundError,
        match=(
            f"Cannot write '{missing_path}': parent directory "
            f"'{missing_path.parent}' does not exist"
        ),
    ) as exc_info:
        write(missing_path)

    assert isinstance(exc_info.value.__cause__, FileNotFoundError)
