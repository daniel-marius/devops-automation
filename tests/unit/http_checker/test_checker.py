import socket

import pytest
import requests
from pytest_mock import MockerFixture

from devops_automation.http_checker.checker import _sanitize_url, check_urls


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
    mock_requests_get = mocker.patch(
        "devops_automation.http_checker.checker.requests.get",
    )

    mock_response = mocker.MagicMock(spec=requests.Response)
    mock_response.status_code = 200
    mock_response.reason = "OK"
    mock_response.ok = True
    mock_requests_get.return_value = mock_response

    urls = ["https://www.example.com"]
    results = check_urls(urls=urls)

    # requests.get is synchronous, so assert the normal call rather than await it.
    mock_requests_get.assert_called_once_with(
        url=urls[0],
        timeout=5,
        allow_redirects=False,
    )
    assert results[urls[0]] == "200 OK"


def test_check_urls_client_error(mocker: MockerFixture) -> None:
    mock_requests_get = mocker.patch(
        "devops_automation.http_checker.checker.requests.get"
    )

    mock_response = mocker.MagicMock(spec=requests.Response)
    mock_response.status_code = 404
    mock_response.reason = "Not Found"
    mock_response.ok = False
    mock_requests_get.return_value = mock_response

    urls = ["https://www.example.com/nonexistent"]
    results = check_urls(urls)

    mock_requests_get.assert_called_once_with(
        url=urls[0],
        timeout=5,
        allow_redirects=False,
    )
    assert results[urls[0]] == "404 Not Found"


@pytest.mark.parametrize(
    "error_exception, expected_status",
    [
        (requests.exceptions.Timeout, "TIMEOUT"),
        (
            requests.exceptions.ConnectionError,
            "CONNECTION_ERROR",
        ),
        (
            requests.exceptions.RequestException,
            "REQUEST_ERROR: RequestException",
        ),
    ],
)
def test_check_urls_request_exceptions(
    mocker: MockerFixture,
    error_exception: type[requests.exceptions.RequestException],
    expected_status: str,
) -> None:
    mock_requests_get = mocker.patch(
        "devops_automation.http_checker.checker.requests.get"
    )
    mock_requests_get.side_effect = error_exception(f"Simulated {expected_status}")

    urls = ["https://www.problem.com"]
    results = check_urls(urls)

    mock_requests_get.assert_called_once_with(
        url=urls[0],
        timeout=5,
        allow_redirects=False,
    )
    assert results[urls[0]] == expected_status


def test_check_urls_with_multiple_urls(mocker: MockerFixture):
    mock_requests_get = mocker.patch(
        "devops_automation.http_checker.checker.requests.get"
    )

    # First call: OK
    mock_response_ok = mocker.MagicMock(spec=requests.Response)
    mock_response_ok.status_code = 200
    mock_response_ok.reason = "OK"
    mock_response_ok.ok = True

    # Second call: Timeout
    timeout_exception = requests.exceptions.Timeout("Simulated timeout")

    # Third call: 500 Server Error
    mock_response_fail = mocker.MagicMock(spec=requests.Response)
    mock_response_fail.status_code = 500
    mock_response_fail.reason = "Server Error"
    mock_response_fail.ok = False

    mock_requests_get.side_effect = [
        mock_response_ok,
        timeout_exception,
        mock_response_fail,
    ]

    urls = [
        "https://success.com",
        "https://timeout.com",
        "https://servererror.com",
    ]
    results = check_urls(urls)

    assert len(results) == 3
    assert mock_requests_get.call_count == 3
    assert results["https://success.com"] == "200 OK"
    assert results["https://timeout.com"] == "TIMEOUT"
    assert results["https://servererror.com"] == "500 Server Error"


def test_check_urls_empty_list():
    results = check_urls([])
    assert results == {}


def test_check_urls_custom_timeout(mocker: MockerFixture):
    mock_requests_get = mocker.patch(
        "devops_automation.http_checker.checker.requests.get"
    )

    mock_response = mocker.MagicMock(spec=requests.Response)
    mock_response.status_code = 200
    mock_response.reason = "OK"
    mock_response.ok = True
    mock_requests_get.return_value = mock_response

    urls = ["https://www.example.com"]
    custom_timeout = 10
    results = check_urls(urls, timeout=custom_timeout)

    mock_requests_get.assert_called_once_with(
        url=urls[0],
        timeout=custom_timeout,
        allow_redirects=False,
    )
    assert results[urls[0]] == "200 OK"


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
    mock_requests_get = mocker.patch(
        "devops_automation.http_checker.checker.requests.get"
    )

    results = check_urls([url])

    assert results[url].startswith("BLOCKED:")
    mock_requests_get.assert_not_called()


def test_check_urls_blocks_redirect_to_private_address(
    mocker: MockerFixture,
) -> None:
    mock_requests_get = mocker.patch(
        "devops_automation.http_checker.checker.requests.get"
    )
    mock_response = mocker.MagicMock(spec=requests.Response)
    mock_response.status_code = 302
    mock_response.headers = {"Location": "http://127.0.0.1/admin"}
    mock_requests_get.return_value = mock_response

    url = "https://www.example.com/start"
    results = check_urls([url])

    assert results[url].startswith("BLOCKED:")
    mock_requests_get.assert_called_once_with(
        url=url,
        timeout=5,
        allow_redirects=False,
    )


def test__sanitize_url_redacts_credentials_and_sensitive_parameters() -> None:
    sanitized = _sanitize_url(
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
