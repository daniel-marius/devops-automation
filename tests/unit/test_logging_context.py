import io
import logging

import pytest

from devops_automation.logging.logging_context import LoggingContext


def test_logging_context() -> None:
    logger = logging.getLogger("foo")
    original_handlers = logger.handlers.copy()
    original_level = logger.level
    stream = io.StringIO()
    handler = logging.StreamHandler(stream=stream)
    logger.handlers = [handler]
    logger.setLevel(logging.INFO)

    try:
        logger.info("1. This should appear just once")
        logger.debug("2. This should not appear")
        with LoggingContext(logger=logger, level=logging.DEBUG):
            logger.debug("3. This should appear once")

        assert "1. This should appear just once" in stream.getvalue()
        assert "2. This should not appear" not in stream.getvalue()
        assert "3. This should appear once" in stream.getvalue()
        assert logger.level == logging.INFO
    finally:
        logger.handlers = original_handlers
        logger.setLevel(original_level)
        handler.close()


def test_logging_context_adds_and_removes_handler() -> None:
    logger = logging.getLogger("test.logging_context.handler")
    original_handlers = logger.handlers.copy()
    original_level = logger.level
    handler = logging.NullHandler()

    try:
        with LoggingContext(logger=logger, handler=handler, close=False):
            assert handler in logger.handlers

        assert handler not in logger.handlers
    finally:
        logger.handlers = original_handlers
        logger.setLevel(original_level)


def test_logging_context_restores_level_after_exception() -> None:
    logger = logging.getLogger("test.logging_context.exception")
    original_level = logger.level
    logger.setLevel(logging.WARNING)

    try:
        with (
            pytest.raises(RuntimeError, match="context failure"),
            LoggingContext(logger=logger, level=logging.DEBUG),
        ):
            assert logger.level == logging.DEBUG
            raise RuntimeError("context failure")

        assert logger.level == logging.WARNING
    finally:
        logger.setLevel(original_level)
