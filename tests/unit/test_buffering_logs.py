import io
import logging

import pytest

from devops_automation.logging.buffering_logs import (
    foo,
    log_if_errors,
    write_line,
)


def make_target() -> tuple[logging.StreamHandler, io.StringIO]:
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(logging.Formatter("%(levelname)s:%(message)s"))
    return handler, stream


def test_write_line_writes_to_stderr(capsys) -> None:
    write_line("diagnostic")

    assert capsys.readouterr().err == "diagnostic\n"


def test_foo_returns_failure_flag() -> None:
    assert foo(False) is False
    assert foo(True) is True


def test_decorator_discards_buffer_after_successful_call() -> None:
    test_logger = logging.getLogger("test.buffering.success")
    test_logger.setLevel(logging.DEBUG)
    test_logger.propagate = False
    target, stream = make_target()

    @log_if_errors(test_logger, target_handler=target)
    def successful_call() -> str:
        test_logger.debug("debug message")
        test_logger.info("info message")
        return "complete"

    assert successful_call() == "complete"
    assert stream.getvalue() == ""


def test_decorator_flushes_buffer_when_exception_is_logged() -> None:
    test_logger = logging.getLogger("test.buffering.error")
    test_logger.setLevel(logging.DEBUG)
    test_logger.propagate = False
    target, stream = make_target()

    @log_if_errors(test_logger, target_handler=target)
    def failing_call() -> None:
        test_logger.debug("before failure")
        raise RuntimeError("unexpected failure")

    with pytest.raises(RuntimeError, match="unexpected failure"):
        failing_call()

    assert "ERROR:Call failed" in stream.getvalue()
    assert "DEBUG:before failure" in stream.getvalue()


def test_memory_handler_flushed_at_error_level() -> None:
    test_logger = logging.getLogger("test.buffering.error_record")
    test_logger.setLevel(logging.DEBUG)
    test_logger.propagate = False
    target, stream = make_target()

    @log_if_errors(test_logger, target_handler=target)
    def call_with_error_record() -> None:
        test_logger.debug("debug before error")
        test_logger.info("info before error")
        test_logger.error("error occurred")

    call_with_error_record()

    assert "debug before error" in stream.getvalue()
    assert "info before error" in stream.getvalue()
    assert "ERROR:error occurred" in stream.getvalue()
