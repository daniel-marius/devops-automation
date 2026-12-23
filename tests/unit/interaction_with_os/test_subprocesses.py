import logging
import signal
import subprocess
from unittest.mock import Mock, call

import pytest

from devops_automation.interaction_with_os import subprocesses

LOGGER_NAME = "devops_automation.interaction_with_os.subprocesses"


def test_listening_processes_by_port_runs_lsof_for_listeners(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run = Mock(
        return_value=subprocess.CompletedProcess(
            args=["lsof"],
            returncode=0,
            stdout="321\n123\n321\n",
            stderr="",
        )
    )
    monkeypatch.setattr(subprocesses.subprocess, "run", run)

    pids = subprocesses.listening_processes_by_port(8080)

    assert pids == [123, 321]
    run.assert_called_once_with(
        ["lsof", "-nP", "-iTCP:8080", "-sTCP:LISTEN", "-t"],
        capture_output=True,
        text=True,
        check=False,
    )


def test_listening_processes_by_port_returns_empty_when_lsof_finds_none(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        subprocesses.subprocess,
        "run",
        Mock(
            return_value=subprocess.CompletedProcess(
                args=["lsof"],
                returncode=1,
                stdout="",
                stderr="",
            )
        ),
    )

    assert subprocesses.listening_processes_by_port(8080) == []


def test_listening_processes_by_port_raises_on_lsof_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        subprocesses.subprocess,
        "run",
        Mock(
            return_value=subprocess.CompletedProcess(
                args=["lsof"],
                returncode=2,
                stdout="",
                stderr="permission denied",
            )
        ),
    )

    with pytest.raises(RuntimeError, match="permission denied"):
        subprocesses.listening_processes_by_port(8080)


def test_listening_processes_by_port_rejects_invalid_port(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run = Mock()
    monkeypatch.setattr(subprocesses.subprocess, "run", run)

    with pytest.raises(ValueError, match="between 1 and 65535"):
        subprocesses.listening_processes_by_port(65536)

    run.assert_not_called()


def test_process_exists_reports_missing_and_inaccessible_processes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    kill = Mock(side_effect=[ProcessLookupError, PermissionError])
    monkeypatch.setattr(subprocesses.os, "kill", kill)

    assert not subprocesses.process_exists(100)
    assert subprocesses.process_exists(200)
    assert kill.call_args_list == [call(100, 0), call(200, 0)]


@pytest.mark.parametrize("pid", [0, -1])
def test_process_exists_rejects_non_positive_pid(
    pid: int,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    kill = Mock()
    monkeypatch.setattr(subprocesses.os, "kill", kill)

    with pytest.raises(ValueError, match="positive"):
        subprocesses.process_exists(pid)

    kill.assert_not_called()


@pytest.mark.parametrize("pid", [0, -1])
def test_terminate_processes_rejects_non_positive_pids_before_signaling(
    pid: int,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    kill = Mock()
    monkeypatch.setattr(subprocesses.os, "kill", kill)

    with pytest.raises(ValueError, match="positive"):
        subprocesses.terminate_processes([123, pid])

    kill.assert_not_called()


def test_terminate_processes_returns_when_process_exits(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    kill = Mock()
    monkeypatch.setattr(subprocesses.os, "kill", kill)
    monkeypatch.setattr(subprocesses, "process_exists", lambda pid: False)

    assert subprocesses.terminate_processes([123]) == []

    kill.assert_called_once_with(123, signal.SIGTERM)


def test_terminate_processes_escalates_only_when_forced(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    kill = Mock()
    process_exists = Mock(side_effect=[True, False])
    sleep = Mock()
    monkeypatch.setattr(subprocesses.os, "kill", kill)
    monkeypatch.setattr(subprocesses, "process_exists", process_exists)
    monkeypatch.setattr(subprocesses.time, "monotonic", lambda: 0.0)
    monkeypatch.setattr(subprocesses.time, "sleep", sleep)

    remaining = subprocesses.terminate_processes([123], force=True, timeout=0)

    assert remaining == []
    assert kill.call_args_list == [
        call(123, signal.SIGTERM),
        call(123, signal.SIGKILL),
    ]
    sleep.assert_called_once_with(0.2)


def test_terminate_processes_rejects_negative_timeout() -> None:
    with pytest.raises(ValueError, match="Timeout cannot be negative"):
        subprocesses.terminate_processes([123], timeout=-1)


def test_freeport_simulation_does_not_terminate_processes(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    terminate = Mock()
    monkeypatch.setattr(subprocesses.shutil, "which", lambda command: "/usr/bin/lsof")
    monkeypatch.setattr(subprocesses, "listening_processes_by_port", lambda port: [123])
    monkeypatch.setattr(subprocesses, "terminate_processes", terminate)

    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        subprocesses.freeport(8080)

    terminate.assert_not_called()
    assert "Simulation mode: no processes were terminated." in caplog.messages


def test_freeport_rejects_invalid_port_before_looking_up_lsof(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    which = Mock()
    monkeypatch.setattr(subprocesses.shutil, "which", which)

    with pytest.raises(ValueError, match="between 1 and 65535"):
        subprocesses.freeport(0)

    which.assert_not_called()
