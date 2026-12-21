import logging
from ipaddress import IPv4Address
from pathlib import Path

import pytest

from devops_automation.logging.context_vars import (
    REQUESTS,
    InjectingFilter,
    Request,
    WebApp,
    ctx_appname,
    ctx_request,
)


@pytest.fixture(autouse=True)
def reset_context() -> None:
    ctx_request.set(None)
    ctx_appname.set(None)


def test_request_sample_values_are_typed() -> None:
    request = REQUESTS[0]

    assert request.method == "GET"
    assert request.ip == IPv4Address("192.168.2.20")
    assert request.user == "jim"


def test_injecting_filter_accepts_matching_app_and_adds_context() -> None:
    app = WebApp("matching-app")
    handler = app_handler(app)
    record = logging.LogRecord(
        name="test",
        level=logging.DEBUG,
        pathname=__file__,
        lineno=1,
        msg="Test message",
        args=(),
        exc_info=None,
    )
    ctx_request.set(REQUESTS[1])
    ctx_appname.set(app.name)

    try:
        assert InjectingFilter(app).filter(record) is True
        assert vars(record)["method"] == "POST"
        assert vars(record)["ip"] == "192.168.3.20"
        assert vars(record)["user"] == "fred"
        assert vars(record)["appName"] == "matching-app"
    finally:
        logging.getLogger().removeHandler(handler)
        handler.close()


def test_injecting_filter_rejects_other_app() -> None:
    app = WebApp("one-app")
    handler = app_handler(app)
    ctx_request.set(REQUESTS[0])
    ctx_appname.set("another-app")
    record = logging.LogRecord(
        name="test",
        level=logging.DEBUG,
        pathname=__file__,
        lineno=1,
        msg="Test message",
        args=(),
        exc_info=None,
    )

    try:
        assert InjectingFilter(app).filter(record) is False
    finally:
        logging.getLogger().removeHandler(handler)
        handler.close()


def test_process_request_updates_count_and_restores_context(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    app = WebApp("test-app")
    handler = app_handler(app)
    request = Request("PATCH", IPv4Address("192.168.4.20"), "test-user")

    try:
        app.process_request(request)

        assert app.num_requests == 1
        assert ctx_request.get() is None
        assert ctx_appname.get() is None
        assert (tmp_path / "test-app.log").is_file()
    finally:
        logging.getLogger().removeHandler(handler)
        handler.close()


def app_handler(app: WebApp) -> logging.Handler:
    for handler in logging.getLogger().handlers:
        if isinstance(handler, logging.FileHandler) and handler.baseFilename.endswith(
            f"{app.name}.log"
        ):
            return handler
    raise AssertionError("WebApp file handler was not installed")
