import pytest
from click.testing import CliRunner
from pytest_mock import MockerFixture

from devops_automation.http_checker.cli import main


def test_no_urls() -> None:
    # No positional arguments should produce a successful usage hint.
    runner = CliRunner()
    result = runner.invoke(main, [])

    assert result.exit_code == 0
    assert "Usage: check-urls" in result.output


def test_main_single_url_success(mocker: MockerFixture) -> None:
    # Patch the CLI boundary so no real HTTP request is made.
    url = "https://www.example.com"
    mock_check = mocker.patch("devops_automation.http_checker.cli.check_urls")
    mock_check.return_value = {url: "200 OK"}

    runner = CliRunner()
    result = runner.invoke(main, [url])

    assert result.exit_code == 0
    mock_check.assert_called_once_with((url,), 5)

    assert "--- Results ---" in result.output
    assert url in result.output
    assert "-> 200 OK" in result.output


def test_main_timeout_option(mocker: MockerFixture) -> None:
    # Verify that Click parses --timeout as an integer and forwards it.
    url = "https://www.timeout.com"
    mock_check = mocker.patch("devops_automation.http_checker.cli.check_urls")
    mock_check.return_value = {url: "TIMEOUT"}

    runner = CliRunner()
    result = runner.invoke(main, [url, "--timeout", "10"])

    assert result.exit_code == 0
    mock_check.assert_called_once_with((url,), 10)

    assert "--- Results ---" in result.output
    assert url in result.output
    assert "TIMEOUT" in result.output


@pytest.mark.parametrize("timeout", ["0", "-1", "301"])
def test_main_rejects_out_of_range_timeout(timeout: str) -> None:
    runner = CliRunner()
    result = runner.invoke(main, ["https://www.example.com", "--timeout", timeout])

    assert result.exit_code != 0
    assert "Invalid value for '--timeout'" in result.output
