import logging
from pathlib import Path

from devops_automation.interaction_with_os.filesystem.copy_directory import (
    CopyDirectory,
)
from devops_automation.interaction_with_os.filesystem.create_directory import (
    CreateDirectory,
)
from devops_automation.interaction_with_os.filesystem.data_pipeline import (
    DataPipeline,
)
from devops_automation.interaction_with_os.filesystem.list_directories import (
    ListDirectories,
)
from devops_automation.interaction_with_os.filesystem.remove_directory import (
    RemoveDirectory,
)

LOGGER_NAME = "devops_automation.interaction_with_os.filesystem.data_pipeline"


def test_data_pipeline_creates_copies_and_removes_directories(
    tmp_path: Path,
    monkeypatch,
    caplog,
) -> None:
    # Keep the helpers' working-directory operations inside pytest's temporary directory.
    monkeypatch.chdir(tmp_path)
    source = tmp_path / "source"
    destination = tmp_path / "destination"
    pipeline = DataPipeline(
        copy_directory=CopyDirectory(tmp_path),
        create_directory=CreateDirectory(),
        list_directories=ListDirectories(),
        remove_directory=RemoveDirectory(),
    )

    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        # The pipeline logs the directories before and after it removes them.
        pipeline.run(src_path=source, dst_path=destination)

    assert not source.exists()
    assert not destination.exists()
    assert len(caplog.messages) == 4
    assert str(source) not in caplog.messages
    assert str(destination) not in caplog.messages
