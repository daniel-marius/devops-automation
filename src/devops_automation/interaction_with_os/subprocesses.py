"""Interaction with OS subprocesses."""

import argparse
import logging
import os
import shutil
import signal
import subprocess
import sys
import time

logger = logging.getLogger(__name__)


def _validate_port(port: int) -> None:
    """Validate that the port number is within the valid TCP range."""

    if not 1 <= port <= 65535:
        raise ValueError("Port must be between 1 and 65535")


def listening_processes_by_port(port: int) -> list[int]:
    """Return PIDs listening for TCP connections on the port."""

    _validate_port(port=port)
    result = subprocess.run(
        [
            "lsof",
            "-nP",
            f"-iTCP:{port}",
            "-sTCP:LISTEN",
            "-t",
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    if result.returncode not in (0, 1):
        raise RuntimeError(result.stderr.strip() or "lsof failed")

    return sorted(
        {int(line) for line in result.stdout.splitlines() if line.strip().isdigit()}
    )


def process_exists(pid: int) -> bool:
    """Check whether a positive process ID still exists."""

    # Non-positive values make os.kill target a process group, not one process.
    if pid <= 0:
        raise ValueError("PID must be a positive integer")
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def terminate_processes(
    pids: list[int],
    force: bool = False,
    timeout: float = 5.0,
) -> list[int]:
    """Terminate processes gracefully, optionally escalating to SIGKILL."""

    if any(pid <= 0 for pid in pids):
        raise ValueError("PIDs must be positive integers")
    if timeout < 0:
        raise ValueError("Timeout cannot be negative")

    for pid in pids:
        try:
            os.kill(pid, signal.SIGTERM)
            logger.info("Sent SIGTERM to PID %s", pid)
        except ProcessLookupError:
            logger.info("PID %s no longer exists", pid)
        except PermissionError:
            logger.info("Permission denied for PID %s", pid)

    deadline: float = time.monotonic() + timeout

    while time.monotonic() < deadline:
        remaining = [pid for pid in pids if process_exists(pid=pid)]

        if not remaining:
            return []

        time.sleep(0.2)

    remaining = [pid for pid in pids if process_exists(pid=pid)]

    if force:
        for pid in remaining:
            try:
                os.kill(pid, signal.SIGKILL)
                logger.info("Sent SIGKILL to PID %s", pid)
            except ProcessLookupError:
                pass
            except PermissionError:
                logger.error("Permission denied for PID %s", pid)

        time.sleep(0.2)
        remaining = [pid for pid in pids if process_exists(pid=pid)]

    return remaining


def freeport(
    port: int,
    simulation: bool = True,
    force: bool = False,
) -> None:
    """Find and optionally terminate processes listening on a TCP port."""

    _validate_port(port=port)

    if shutil.which("lsof") is None:
        raise RuntimeError("lsof is not installed or not in PATH")

    logger.info("Checking TCP port %s...", port)

    pids = listening_processes_by_port(port)

    if not pids:
        logger.info("No listening TCP processes found.")
        return

    logger.info("Found %s listening process(es): %s", len(pids), pids)

    if simulation:
        logger.info("Simulation mode: no processes were terminated.")
        return

    remaining = terminate_processes(pids=pids, force=force)

    if remaining:
        logger.info("Processes still running: %s", remaining)
    else:
        logger.info("All identified processes have exited.")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = argparse.ArgumentParser(
        description="Find and terminate processes listening on a TCP port."
    )

    parser.add_argument("port", type=int, help="TCP port number")
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Terminate processes instead of simulating",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Use SIGKILL if processes remain after the graceful shutdown timeout",
    )

    args = parser.parse_args()

    try:
        freeport(
            port=args.port,
            simulation=not args.yes,
            force=args.force,
        )
    except (ValueError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
