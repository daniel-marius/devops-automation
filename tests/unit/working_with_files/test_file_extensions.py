from collections.abc import Sequence
from pathlib import Path

import pytest

from devops_automation.working_with_files.abc.csv_file import ServerCsvFile
from devops_automation.working_with_files.abc.file_read_write import FileReadWrite
from devops_automation.working_with_files.abc.json_file import ServerJsonFile
from devops_automation.working_with_files.abc.yaml_file import ServerYamlFile
from devops_automation.working_with_files.models import Server


@pytest.mark.parametrize(
    ("file_handler", "valid_extension", "invalid_extension"),
    [
        (ServerCsvFile(), ".csv", ".json"),
        (ServerJsonFile(), ".json", ".csv"),
        (ServerYamlFile(), ".yaml", ".json"),
    ],
)
def test_file_handlers_reject_mismatched_extensions(
    tmp_path: Path,
    file_handler: FileReadWrite[list[Server], Sequence[Server]],
    valid_extension: str,
    invalid_extension: str,
) -> None:
    invalid_path = tmp_path / f"servers{invalid_extension}"

    with pytest.raises(
        ValueError,
        match=f"requires a '{valid_extension}' file",
    ):
        file_handler.read(invalid_path)

    with pytest.raises(
        ValueError,
        match=f"requires a '{valid_extension}' file",
    ):
        file_handler.write(invalid_path, [])


@pytest.mark.parametrize(
    ("file_handler", "uppercase_extension"),
    [
        (ServerCsvFile(), ".CSV"),
        (ServerJsonFile(), ".JSON"),
        (ServerYamlFile(), ".YAML"),
    ],
)
def test_file_handlers_accept_uppercase_extension(
    tmp_path: Path,
    file_handler: FileReadWrite[list[Server], Sequence[Server]],
    uppercase_extension: str,
) -> None:
    path = tmp_path / f"servers{uppercase_extension}"

    file_handler.write(path, [])

    assert path.is_file()
