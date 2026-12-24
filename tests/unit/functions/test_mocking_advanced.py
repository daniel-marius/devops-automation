import subprocess
from unittest.mock import MagicMock

import pytest
from pytest_mock import MockerFixture

from devops_automation.functions.functions import (
    check_file_exists,
    fetch_both_endpoints,
    get_current_user,
)


def test_check_file_exists_side_effect_list(
    mocker: MockerFixture,
) -> None:
    mock_exists = mocker.patch(
        "devops_automation.functions.functions.os.path.exists",
        side_effect=[True, False],
    )

    assert check_file_exists("some/path/one") is True
    assert check_file_exists("some/path/two") is False

    assert mock_exists.call_count == 2

    assert [call.args for call in mock_exists.call_args_list] == [
        ("some/path/one",),
        ("some/path/two",),
    ]


def test_fetch_both_endpoints_by_url(mocker: MockerFixture) -> None:
    fake_responses: dict[str, MagicMock] = {}

    for url, data in [
        ("https://api.example.com/first", {"first": "data"}),
        ("https://api.example.com/second", {"second": "data"}),
    ]:
        resp = mocker.MagicMock()
        resp.status_code = 200
        resp.json.return_value = data

        fake_responses[url] = resp

    def _fake_get(url: str) -> MagicMock:
        return fake_responses[url]

    mocker.patch(
        "devops_automation.functions.functions.requests.get",
        side_effect=_fake_get,
    )

    result = fetch_both_endpoints()

    assert result == ({"first": "data"}, {"second": "data"})


def test_get_current_user_command_fails(mocker: MockerFixture) -> None:
    mock_run = mocker.patch("devops_automation.functions.functions.subprocess.run")
    mock_run.side_effect = subprocess.CalledProcessError(
        returncode=1,
        cmd=["whoami"],
    )
    result = get_current_user()

    assert result is None


def test_context_manager_with_mock(mocker: MockerFixture) -> None:
    file_name = "somefile.txt"

    fake_cm = mocker.Mock()
    mock_open = mocker.patch("builtins.open")
    mock_open.return_value = fake_cm

    with (
        pytest.raises(
            TypeError,
            match="does not support the context manager protocol",
        ),
        open(file_name),
    ):
        pass

    mock_open.assert_called_once_with(file_name)


def test_context_manager_with_magicmock(mocker: MockerFixture) -> None:
    file_name = "somefile.txt"
    file_contents = "file contents"

    fake_cm = mocker.MagicMock()
    fake_cm.__enter__.return_value = fake_cm
    fake_cm.read.return_value = file_contents

    mock_open = mocker.patch("builtins.open")
    mock_open.return_value = fake_cm

    with open(file_name) as f:
        contents = f.read()

    mock_open.assert_called_once_with(file_name)
    assert contents == file_contents
