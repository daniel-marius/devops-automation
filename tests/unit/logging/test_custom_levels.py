import json
import logging

import pytest

from devops_automation.logging.custom_levels import (
    CONFIG,
    filter_maker,
    setup_logging,
)


def test_filter_maker_accepts_records_at_or_below_specified_level() -> None:
    warning_filter = filter_maker("WARNING")

    info_record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="This is an info message.",
        args=(),
        exc_info=None,
    )

    warning_record = logging.LogRecord(
        name="test",
        level=logging.WARNING,
        pathname=__file__,
        lineno=2,
        msg="This is a warning message.",
        args=(),
        exc_info=None,
    )

    error_record = logging.LogRecord(
        name="test",
        level=logging.ERROR,
        pathname=__file__,
        lineno=3,
        msg="This is an error message.",
        args=(),
        exc_info=None,
    )

    assert warning_filter(info_record) is True
    assert warning_filter(warning_record) is True
    assert warning_filter(error_record) is False


def test_filter_maker_raises_value_error_for_unknown_level() -> None:
    with pytest.raises(ValueError, match="Unknown logging level: UNKNOWN"):
        filter_maker("UNKNOWN")


def test_config_is_valid_and_references_package_callable() -> None:
    config = json.loads(CONFIG)

    assert config["version"] == 1
    assert config["filters"]["warnings_and_below"]["()"] == (
        "devops_automation.logging.custom_levels.filter_maker"
    )
    assert "stdout" in config["handlers"]
    assert "stderr" in config["handlers"]
    assert "file" in config["handlers"]


def test_setup_logging_applies_configuration(tmp_path, monkeypatch, capsys) -> None:
    root_logger = logging.getLogger()
    original_handlers = root_logger.handlers.copy()
    original_level = root_logger.level

    try:
        monkeypatch.chdir(tmp_path)
        setup_logging()
        logger = logging.getLogger("test.custom_levels")
        logger.warning("warning message")
        logger.error("error message")

        captured = capsys.readouterr()
        assert "WARNING - warning message" in captured.out
        assert "ERROR - error message" in captured.err
        assert (tmp_path / "app.log").is_file()
    finally:
        for handler in root_logger.handlers:
            if handler not in original_handlers:
                handler.close()
        root_logger.handlers = original_handlers
        root_logger.setLevel(original_level)
