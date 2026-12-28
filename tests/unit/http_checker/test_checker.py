import http.client
import socket

import pytest
from pytest_mock import MockerFixture

from devops_automation.http_checker.checker import check_urls
from devops_automation.http_checker.helper_methods import (
    MAX_RESPONSE_BODY_SIZE,
    sanitize_url,
    send_http_request,
    validate_url,
)
from devops_automation.http_checker.models import HttpResult


@pytest.fixture(autouse=True)
def public_dns(mocker: MockerFixture) -> None:
    mocker.patch(
        "devops_automation.http_checker.checker.socket.getaddrinfo",
        return_value=[
            (
                socket.AF_INET,
                socket.SOCK_STREAM,
                socket.IPPROTO_TCP,
                "",
                ("93.184.216.34", 443),
            )
        ],
    )


def test_check_urls_success(mocker: MockerFixture) -> None:
    mock_send = mocker.patch(
        "devops_automation.http_checker.checker._send_http_request",
        return_value=HttpResult(status_code=200, reason="OK", headers={}),
    )

    urls = ["https://www.example.com"]
    results = check_urls(urls=urls)

    # requests.get is synchronous, so assert the normal call rather than await it.
    mock_send.assert_called_once_with(
        url=urls[0],
        hostname="www.example.com",
        address="93.184.216.34",
        port=443,
        timeout=5,
    )
    assert results[urls[0]] == "200 OK"


def test_check_urls_client_error(mocker: MockerFixture) -> None:
    mock_send = mocker.patch(
        "devops_automation.http_checker.checker._send_http_request",
        return_value=HttpResult(
            status_code=404,
            reason="Not Found",
            headers={},
        ),
    )

    urls = ["https://www.example.com/nonexistent"]
    results = check_urls(urls)

    mock_send.assert_called_once_with(
        url=urls[0],
        hostname="www.example.com",
        address="93.184.216.34",
        port=443,
        timeout=5,
    )
    assert results[urls[0]] == "404 Not Found"


@pytest.mark.parametrize(
    "error_exception, expected_status",
    [
        (TimeoutError("timed out"), "TIMEOUT"),
        (ConnectionError("connection failed"), "CONNECTION_ERROR"),
        (OSError("request failed"), "CONNECTION_ERROR"),
    ],
)
def test_check_urls_request_exceptions(
    mocker: MockerFixture,
    error_exception: BaseException,
    expected_status: str,
) -> None:
    mock_send = mocker.patch(
        "devops_automation.http_checker.checker._send_http_request",
        side_effect=error_exception,
    )

    urls = ["https://www.problem.com"]
    results = check_urls(urls)

    mock_send.assert_called_once_with(
        url=urls[0],
        hostname="www.problem.com",
        address="93.184.216.34",
        port=443,
        timeout=5,
    )
    assert results[urls[0]] == expected_status


def test_check_urls_with_multiple_urls(mocker: MockerFixture):
    mock_send = mocker.patch(
        "devops_automation.http_checker.checker._send_http_request",
        side_effect=[
            HttpResult(status_code=200, reason="OK", headers={}),
            TimeoutError("Simulated timeout"),
            HttpResult(status_code=500, reason="Server Error", headers={}),
        ],
    )

    urls = [
        "https://success.com",
        "https://timeout.com",
        "https://servererror.com",
    ]
    results = check_urls(urls)

    assert len(results) == 3
    assert mock_send.call_count == 3
    assert results["https://success.com"] == "200 OK"
    assert results["https://timeout.com"] == "TIMEOUT"
    assert results["https://servererror.com"] == "500 Server Error"


def test_check_urls_empty_list():
    results = check_urls([])
    assert results == {}


def test_check_urls_custom_timeout(mocker: MockerFixture):
    mock_send = mocker.patch(
        "devops_automation.http_checker.checker._send_http_request",
        return_value=HttpResult(status_code=200, reason="OK", headers={}),
    )

    urls = ["https://www.example.com"]
    custom_timeout = 10
    results = check_urls(urls, timeout=custom_timeout)

    mock_send.assert_called_once_with(
        url=urls[0],
        hostname="www.example.com",
        address="93.184.216.34",
        port=443,
        timeout=custom_timeout,
    )
    assert results[urls[0]] == "200 OK"


def test_check_urls_sanitizes_server_reason(mocker: MockerFixture) -> None:
    mock_send = mocker.patch(
        "devops_automation.http_checker.checker._send_http_request",
        return_value=HttpResult(
            status_code=500,
            reason="Server\x1b[31m Error\r\nInjected",
            headers={},
        ),
    )

    url = "https://www.example.com"
    results = check_urls([url])

    assert results[url] == "500 Server ErrorInjected"
    mock_send.assert_called_once()


def test_check_urls_rejects_invalid_timeout(mocker: MockerFixture) -> None:
    mock_send = mocker.patch(
        "devops_automation.http_checker.checker._send_http_request"
    )
    url = "https://www.example.com"

    results = check_urls([url], timeout=-1)

    assert results[url].startswith("BLOCKED:")
    mock_send.assert_not_called()


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1/",
        "https://10.0.0.1/",
        "https://169.254.169.254/latest/meta-data/",
        "ftp://example.com/file",
        "https://user:password@example.com/",
    ],
)
def test_check_urls_blocks_unsafe_urls(
    mocker: MockerFixture,
    url: str,
) -> None:
    mock_send = mocker.patch(
        "devops_automation.http_checker.checker._send_http_request"
    )

    results = check_urls([url])

    assert results[url].startswith("BLOCKED:")
    mock_send.assert_not_called()


def test_check_urls_blocks_redirect_to_private_address(
    mocker: MockerFixture,
) -> None:
    mock_send = mocker.patch(
        "devops_automation.http_checker.checker._send_http_request",
        return_value=HttpResult(
            status_code=302,
            reason="Found",
            headers={"location": "http://127.0.0.1/admin"},
        ),
    )

    url = "https://www.example.com/start"
    results = check_urls([url])

    assert results[url].startswith("BLOCKED:")
    mock_send.assert_called_once_with(
        url=url,
        hostname="www.example.com",
        address="93.184.216.34",
        port=443,
        timeout=5,
    )


def test__sanitize_url_redacts_credentials_and_sensitive_parameters() -> None:
    sanitized = sanitize_url(
        "https://user:password@www.example.com/path"
        "?token=abc&api_key=def&view=full#fragment"
    )

    assert "user" not in sanitized
    assert "password" not in sanitized
    assert "abc" not in sanitized
    assert "def" not in sanitized
    assert "fragment" not in sanitized
    assert sanitized == (
        "https://www.example.com/path?token=REDACTED&api_key=REDACTED&view=full"
    )


def test_validate_url_returns_resolved_address_for_pinned_request(
    mocker: MockerFixture,
) -> None:
    getaddrinfo = mocker.patch(
        "devops_automation.http_checker.checker.socket.getaddrinfo",
        return_value=[
            (
                socket.AF_INET,
                socket.SOCK_STREAM,
                socket.IPPROTO_TCP,
                "",
                ("93.184.216.34", 443),
            )
        ],
    )

    hostname, address, port = validate_url("https://www.example.com/path")

    assert hostname == "www.example.com"
    assert address == "93.184.216.34"
    assert port == 443
    getaddrinfo.assert_called_once_with(
        "www.example.com",
        443,
        type=socket.SOCK_STREAM,
    )


def test_send_http_request_bounds_response_body(mocker: MockerFixture) -> None:
    connection = mocker.patch(
        "devops_automation.http_checker.helper_methods.http.client.HTTPConnection"
    ).return_value
    response = connection.getresponse.return_value
    response.status = 200
    response.reason = "OK"
    response.getheaders.return_value = []
    response.read.return_value = b"x" * (MAX_RESPONSE_BODY_SIZE + 1)

    with pytest.raises(http.client.HTTPException, match="body too large"):
        send_http_request(
            url="http://www.example.com/",
            hostname="www.example.com",
            address="93.184.216.34",
            port=80,
            timeout=5,
        )

    response.read.assert_called_once_with(MAX_RESPONSE_BODY_SIZE + 1)
