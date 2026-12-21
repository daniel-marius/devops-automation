"""RFC 5424 formatting for Python's standard syslog handler."""

from __future__ import annotations

import datetime as dt
import logging
import logging.handlers
import socket
from collections.abc import Mapping


class SysLogHandler5424(logging.handlers.SysLogHandler):
    """Emit RFC 5424 messages using the standard syslog transport."""

    def __init__(
        self,
        address: str | tuple[str, int] = ("localhost", 514),
        facility: int = logging.handlers.SysLogHandler.LOG_USER,
        socktype: socket.SocketKind | None = None,
        timeout: float | None = None,
        *,
        appname: str | None = None,
        msgid: str | None = None,
    ) -> None:
        super().__init__(
            address=address,
            facility=facility,
            socktype=socktype,
            timeout=timeout,
        )
        self.appname = appname
        self.msgid = msgid
        # RFC 5424 messages don't use the legacy NUL terminator.
        self.append_nul = False

    def format(self, record: logging.LogRecord) -> str:
        """Format a record as the VERSION-through-MSG portion of RFC 5424."""
        timestamp = dt.datetime.fromtimestamp(record.created).astimezone().isoformat()
        hostname = socket.gethostname() or "-"
        appname = self.appname or "-"
        procid = str(record.process) if record.process is not None else "-"
        msgid = self.msgid or "-"
        structured_data = _format_structured_data(
            getattr(record, "structured_data", None)
        )
        message = super().format(record)
        return (
            f"1 {timestamp} {hostname} {appname} {procid} "
            f"{msgid} {structured_data} {message}"
        )


def _format_structured_data(data: object) -> str:
    """Serialize structured data and escape the three RFC-reserved characters."""
    if data is None:
        return "-"
    if not isinstance(data, Mapping):
        raise TypeError("structured_data must be a mapping of SD-IDs to parameters")
    if not data:
        return "-"

    elements: list[str] = []
    for sd_id, parameters in data.items():
        if not isinstance(parameters, Mapping):
            raise TypeError(f"structured data element {sd_id!r} must be a mapping")
        serialized_parameters = []
        for name, value in parameters.items():
            # RFC 5424 requires backslash, quote, and closing bracket escaping.
            escaped_value = (
                str(value)
                .replace("\\", "\\\\")
                .replace('"', '\\"')
                .replace("]", "\\]")
            )
            serialized_parameters.append(f' {name}="{escaped_value}"')
        elements.append(f"[{sd_id}{''.join(serialized_parameters)}]")
    return "".join(elements)
