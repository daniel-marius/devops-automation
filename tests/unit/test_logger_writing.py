import logging

import pytest

from devops_automation.logging.logger_writer import LoggerWriter


def test_logger_writer_logs_at_configured_levels(
    caplog: pytest.LogCaptureFixture,
) -> None:
    logger = logging.getLogger("test.logger_writer.levels")
    info_writer = LoggerWriter(logger=logger, level=logging.INFO)
    debug_writer = LoggerWriter(logger=logger, level=logging.DEBUG)

    with caplog.at_level(logging.DEBUG, logger=logger.name):
        info_writer.write("info output")
        debug_writer.write("debug output")

    assert [(record.levelno, record.getMessage()) for record in caplog.records] == [
        (logging.INFO, "info output"),
        (logging.DEBUG, "debug output"),
    ]


def test_logger_writer_ignores_a_bare_newline(
    caplog: pytest.LogCaptureFixture,
) -> None:
    logger = logging.getLogger("test.logger_writer.newline")
    writer = LoggerWriter(logger=logger, level=logging.INFO)

    with caplog.at_level(logging.INFO, logger=logger.name):
        writer.write("\n")

    assert caplog.records == []


def test_logger_writer_flush_and_close_are_safe() -> None:
    writer = LoggerWriter(
        logger=logging.getLogger("test.logger_writer.lifecycle"),
        level=logging.INFO,
    )

    writer.flush()
    writer.close()
