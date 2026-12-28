"""Demonstrate request context propagation in log records."""

from __future__ import annotations

import logging
from contextvars import ContextVar
from ipaddress import IPv4Address
from typing import Final

logger = logging.getLogger(__name__)
root = logging.getLogger()
root.setLevel(logging.DEBUG)


class Request:
    """A sample HTTP request with the fields used by the logging filter."""

    def __init__(self, method: str, ip: IPv4Address, user: str) -> None:
        self.method = method
        self.ip = ip
        self.user = user


REQUESTS: Final[tuple[Request, ...]] = (
    Request("GET", IPv4Address("192.168.2.20"), "jim"),
    Request("POST", IPv4Address("192.168.3.20"), "fred"),
    Request("GET", IPv4Address("192.168.2.21"), "sheila"),
    Request("POST", IPv4Address("192.168.3.21"), "jim"),
    Request("GET", IPv4Address("192.168.2.22"), "fred"),
    Request("POST", IPv4Address("192.168.3.22"), "sheila"),
)

FORMAT: Final[str] = (
    "%(threadName)-11s %(appName)s %(name)-9s %(user)-6s "
    "%(ip)s %(method)-4s %(message)s"
)
formatter = logging.Formatter(FORMAT)

ctx_request: ContextVar[Request | None] = ContextVar("request", default=None)
ctx_appname: ContextVar[str | None] = ContextVar("appname", default=None)


class InjectingFilter(logging.Filter):
    """Inject request context and accept records for one web application."""

    def __init__(self, app: WebApp) -> None:
        super().__init__()
        self.app = app

    def filter(self, record: logging.LogRecord) -> bool:
        """Inject request context into the log record and filter by app name."""

        request = ctx_request.get()
        app_name = ctx_appname.get()
        if request is None or app_name is None:
            return False

        record.method = request.method
        record.ip = str(request.ip)
        record.user = request.user
        record.appName = app_name
        return app_name == self.app.name


class WebApp:
    """A dummy web application with an app-specific file handler."""

    def __init__(self, name: str) -> None:
        self.name = name
        handler = logging.FileHandler(name + ".log", "w")
        handler.setFormatter(formatter)
        handler.addFilter(InjectingFilter(self))
        root.addHandler(handler)
        self.num_requests = 0

    def process_request(self, request: Request) -> None:
        """Store request context, process it, and restore the context afterward."""

        request_token = ctx_request.set(request)
        app_name_token = ctx_appname.set(self.name)
        self.num_requests += 1
        try:
            logger.debug("Request processing started")
            logger.debug("Useful request processing")
            logger.debug("Request processing finished")
        finally:
            ctx_appname.reset(app_name_token)
            ctx_request.reset(request_token)
