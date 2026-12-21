import logging
import os

import pytest

from devops_automation.exception_handling.custom_context_managers import (
    change_directory,
)


def test_change_directory_changes_and_restores_directory(tmp_path) -> None:
    original_directory = os.getcwd()
    target_directory = tmp_path / "temporary"

    with change_directory(str(target_directory)) as new_directory:
        assert new_directory == str(target_directory)
        assert os.getcwd() == str(target_directory)
        assert target_directory.is_dir()

    assert os.getcwd() == original_directory


def test_change_directory_restores_directory_after_exception(tmp_path) -> None:
    original_directory = os.getcwd()
    target_directory = tmp_path / "temporary"

    with (
        pytest.raises(RuntimeError, match="unexpected failure"),
        change_directory(str(target_directory)),
    ):
        raise RuntimeError("unexpected failure")

    assert os.getcwd() == original_directory


def test_change_directory_logs_directory_changes(tmp_path, caplog) -> None:
    original_directory = os.getcwd()
    target_directory = tmp_path / "temporary"

    with (
        caplog.at_level(
            logging.INFO,
            logger="devops_automation.exception_handling.custom_context_managers",
        ),
        change_directory(str(target_directory)),
    ):
        pass

    assert f"Changing directory from {original_directory} to {target_directory}" in (
        caplog.messages
    )
    assert f"Reverted directory back to {original_directory}" in caplog.messages
