import datetime as dt
import logging
import socket

import pytest

from devops_automation.logging.syslog_rfc import SysLogHandler5424


def make_record(
    *,
    message: str = "sample message",
    structured_data: object = None,
) -> logging.LogRecord:
    record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg=message,
        args=(),
        exc_info=None,
    )
    record.created = 0
    record.process = 123
    if structured_data is not None:
        record.structured_data = structured_data
    return record


def test_format_emits_rfc5424_header_and_nil_structured_data(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "devops_automation.logging.syslog_rfc.socket.gethostname",
        lambda: "host.example",
    )
    handler = SysLogHandler5424(appname="service", msgid="event")
    try:
        formatted = handler.format(make_record())

        assert formatted == (
            f"1 {dt.datetime.fromtimestamp(0).astimezone().isoformat()} "
            "host.example service 123 event - sample message"
        )
    finally:
        handler.close()


def test_format_serializes_multiple_structured_data_elements(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "devops_automation.logging.syslog_rfc.socket.gethostname",
        lambda: "host",
    )
    handler = SysLogHandler5424()
    record = make_record(
        structured_data={
            "foo@12345": {"quote": 'a"b', "bracket": "a]b", "slash": "a\\b"},
            "foo@54321": {"key": "value"},
        }
    )
    try:
        formatted = handler.format(record)

        assert (
            '[foo@12345 quote="a\\"b" bracket="a\\]b" slash="a\\\\b"]'
            '[foo@54321 key="value"]'
        ) in formatted
    finally:
        handler.close()


def test_format_rejects_non_mapping_structured_data() -> None:
    handler = SysLogHandler5424()
    try:
        with pytest.raises(TypeError, match="structured_data must be a mapping"):
            handler.format(make_record(structured_data=["invalid"]))
    finally:
        handler.close()


def test_emit_sends_syslog_priority_and_rfc5424_payload() -> None:
    class CapturingSocket:
        def __init__(self) -> None:
            self.payload: bytes | None = None
            self.closed = False

        def sendto(
            self,
            payload: bytes,
            address: tuple[str, int],
        ) -> None:
            self.payload = payload

        def close(self) -> None:
            self.closed = True

    sock = CapturingSocket()
    handler = SysLogHandler5424(socktype=socket.SOCK_DGRAM)
    vars(handler)["socket"] = sock
    handler.address = ("localhost", 514)
    handler.setFormatter(logging.Formatter("%(message)s"))
    try:
        handler.emit(make_record())

        assert sock.payload is not None
        assert sock.payload.startswith(b"<14>1 ")
        assert sock.payload.endswith(b" - sample message")
        assert not sock.payload.endswith(b"\0")
    finally:
        handler.close()
