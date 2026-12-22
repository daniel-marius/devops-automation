import logging
import os

import pytest

from devops_automation.interaction_with_os.environment_vars import (
    VARIABLE_NAME,
    demonstrate_environment_variables,
)

LOGGER_NAME = "devops_automation.interaction_with_os.environment_vars"


def test_environment_demo_logs_inherited_and_child_values(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    monkeypatch.setenv(VARIABLE_NAME, "from-dotenv")

    # Verify both the temporary override and restoration of the original value.
    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        demonstrate_environment_variables()

    assert f"Initial {VARIABLE_NAME}: from-dotenv" in caplog.messages
    assert f"Updated {VARIABLE_NAME}: SetByOurScript" in caplog.messages
    assert f"Child sees {VARIABLE_NAME}: SetByOurScript" in caplog.messages
    assert f"Restored {VARIABLE_NAME}: from-dotenv" in caplog.messages
    assert os.environ[VARIABLE_NAME] == "from-dotenv"


def test_environment_demo_restores_missing_variable(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    monkeypatch.delenv(VARIABLE_NAME, raising=False)

    # Restoration should leave the variable absent when it was absent initially.
    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        demonstrate_environment_variables()

    assert f"Initial {VARIABLE_NAME}: None" in caplog.messages
    assert f"Restored {VARIABLE_NAME}: None" in caplog.messages
    assert VARIABLE_NAME not in os.environ
