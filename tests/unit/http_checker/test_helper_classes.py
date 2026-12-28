import http.client
import io
import ssl

import pytest
from pytest_mock import MockerFixture

from devops_automation.http_checker.helper_classes import (
    LimitedHeaderReader,
    PinningHTTPSConnection,
)


def test_pinning_https_connection_connects_to_pinned_address(
    mocker: MockerFixture,
) -> None:
    create_connection = mocker.patch(
        "devops_automation.http_checker.helper_classes.socket.create_connection"
    )
    sock = create_connection.return_value
    context = ssl.create_default_context()
    wrap_socket = mocker.patch.object(context, "wrap_socket", return_value=sock)

    connection = PinningHTTPSConnection(
        address="93.184.216.34",
        port=443,
        timeout=5,
        context=context,
        server_hostname="www.example.com",
    )
    connection.connect()

    create_connection.assert_called_once_with(("93.184.216.34", 443), timeout=5)
    wrap_socket.assert_called_once_with(sock, server_hostname="www.example.com")
    sock.settimeout.assert_called_once_with(5)


def test_limited_header_reader_accepts_normal_headers() -> None:
    reader = LimitedHeaderReader(
        io.BytesIO(b"X-Test: value\r\n\r\n"),
        max_line_size=8192,
        max_total_size=32768,
        max_header_count=50,
    )

    assert reader.readline() == b"X-Test: value\r\n"
    assert reader.readline() == b"\r\n"


def test_limited_header_reader_rejects_oversized_line() -> None:
    reader = LimitedHeaderReader(
        io.BytesIO(b"x" * 20 + b"\r\n"),
        max_line_size=10,
        max_total_size=32768,
        max_header_count=50,
    )

    with pytest.raises(http.client.HTTPException, match="line too large"):
        reader.readline()


def test_limited_header_reader_rejects_total_size() -> None:
    reader = LimitedHeaderReader(
        io.BytesIO(b"A\r\nB\r\n"),
        max_line_size=8192,
        max_total_size=2,
        max_header_count=50,
    )

    with pytest.raises(http.client.HTTPException, match="too large"):
        reader.readline()


def test_limited_header_reader_rejects_too_many_headers() -> None:
    reader = LimitedHeaderReader(
        io.BytesIO(b"A: 1\r\nB: 2\r\nC: 3\r\n"),
        max_line_size=8192,
        max_total_size=32768,
        max_header_count=1,
    )

    reader.readline()
    reader.readline()
    with pytest.raises(http.client.HTTPException, match="Too many"):
        reader.readline()
