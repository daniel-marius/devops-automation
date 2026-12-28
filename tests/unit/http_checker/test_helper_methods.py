import socket
import ssl

import pytest
from pytest_mock import MockerFixture

from devops_automation.exception_handling.exceptions import UnsafeUrlError
from devops_automation.http_checker.helper_methods import (
    MAX_RESPONSE_BODY_SIZE,
    create_tls_context,
    sanitize_terminal_output,
    sanitize_url,
    send_http_request,
    validate_timeout,
    validate_url,
)


def test_create_tls_context_requires_modern_tls() -> None:
    context = create_tls_context()

    assert context.minimum_version == ssl.TLSVersion.TLSv1_2
    assert context.maximum_version == ssl.TLSVersion.TLSv1_3
    assert context.check_hostname is True
    assert context.verify_mode == ssl.CERT_REQUIRED


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("normal text", "normal text"),
        ("\x1b[31mred\x1b[0m", "red"),
        ("Hello\r\nWorld\x00", "HelloWorld"),
    ],
)
def test_sanitize_terminal_output(value: str, expected: str) -> None:
    assert sanitize_terminal_output(value) == expected


def test_sanitize_url_redacts_credentials_and_sensitive_query() -> None:
    sanitized = sanitize_url(
        "https://user:password@example.com/path?token=secret&view=full&api_key=hidden"
    )

    assert sanitized == (
        "https://example.com/path?token=REDACTED&view=full&api_key=REDACTED"
    )


@pytest.mark.parametrize(
    "url",
    ["", "example.com", "https://", "https://example.com:invalid"],
)
def test_sanitize_url_rejects_invalid_output(url: str) -> None:
    assert sanitize_url(url) == "[REDACTED URL]"


@pytest.mark.parametrize("timeout", [1, 5, 300])
def test_validate_timeout_accepts_bounds(timeout: int) -> None:
    assert validate_timeout(timeout) == timeout


@pytest.mark.parametrize("timeout", [True, 0, 301, "5", None])
def test_validate_timeout_rejects_invalid_values(timeout: object) -> None:
    with pytest.raises(UnsafeUrlError):
        validate_timeout(timeout)


@pytest.mark.parametrize(
    ("url", "message"),
    [
        ("ftp://example.com", "Only HTTP"),
        ("https:///path", "hostname"),
        ("https://user:pass@example.com", "credentials"),
        ("https://example.com:70000", "Invalid URL"),
    ],
)
def test_validate_url_rejects_invalid_urls(url: str, message: str) -> None:
    with pytest.raises(UnsafeUrlError, match=message):
        validate_url(url)


def test_validate_url_rejects_control_characters() -> None:
    with pytest.raises(UnsafeUrlError, match="control"):
        validate_url("https://example.com/\r\nInjected")


def test_validate_url_rejects_zone_identifier() -> None:
    with pytest.raises(UnsafeUrlError, match="Zone"):
        validate_url("http://[fe80::1%25eth0]")


def test_validate_url_uses_direct_public_ip() -> None:
    hostname, address, port = validate_url("https://93.184.216.34:8443/path")

    assert hostname == "93.184.216.34"
    assert address == "93.184.216.34"
    assert port == 8443


def test_validate_url_rejects_empty_dns_result(mocker: MockerFixture) -> None:
    mocker.patch(
        "devops_automation.http_checker.helper_methods.socket.getaddrinfo",
        return_value=[],
    )

    with pytest.raises(UnsafeUrlError, match="did not resolve"):
        validate_url("https://www.example.com")


def test_validate_url_rejects_private_dns_answer(mocker: MockerFixture) -> None:
    mocker.patch(
        "devops_automation.http_checker.helper_methods.socket.getaddrinfo",
        return_value=[
            (
                socket.AF_INET,
                socket.SOCK_STREAM,
                socket.IPPROTO_TCP,
                "",
                ("127.0.0.1", 443),
            )
        ],
    )

    with pytest.raises(UnsafeUrlError, match="non-public"):
        validate_url("https://www.example.com")


def test_send_http_request_builds_http_request(mocker: MockerFixture) -> None:
    connection = mocker.patch(
        "devops_automation.http_checker.helper_methods.http.client.HTTPConnection"
    ).return_value
    response = connection.getresponse.return_value
    response.status = 200
    response.reason = "OK"
    response.getheaders.return_value = [("X-Test", "value")]
    response.read.return_value = b"body"

    result = send_http_request(
        url="http://www.example.com:8080/path?view=full",
        hostname="www.example.com",
        address="93.184.216.34",
        port=8080,
        timeout=5,
    )

    connection.request.assert_called_once_with(
        "GET",
        "/path?view=full",
        headers={"Host": "www.example.com:8080"},
    )
    response.read.assert_called_once_with(MAX_RESPONSE_BODY_SIZE + 1)
    connection.close.assert_called_once_with()
    assert result.status_code == 200
    assert result.headers == {"x-test": "value"}


def test_send_http_request_rejects_private_address() -> None:
    with pytest.raises(UnsafeUrlError, match="publicly routable"):
        send_http_request(
            url="http://www.example.com",
            hostname="www.example.com",
            address="127.0.0.1",
            port=80,
            timeout=5,
        )
