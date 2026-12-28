"""Demonstrate interaction with environment variables in the OS."""

import logging
import os
import subprocess
import sys
from collections.abc import Sequence

logger = logging.getLogger(__name__)

VARIABLE_NAME = "MY_CUSTOM_VAR"


def demonstrate_environment_variables(
    argv: Sequence[str] | None = None,
) -> None:
    """Show inherited, modified, child-process, and restored environment values."""

    del argv  # Kept explicit for a conventional script entry point.
    original_value: str | None = os.environ.get(VARIABLE_NAME)
    logger.info("Initial %s: %s", VARIABLE_NAME, original_value)

    os.environ[VARIABLE_NAME] = "SetByOurScript"
    logger.info("Updated %s: %s", VARIABLE_NAME, os.environ[VARIABLE_NAME])

    # Environment variables are inherited by child processes; output is captured
    # so it can be safely exposed through the application logger.
    child_code = f'import os\nprint(os.getenv("{VARIABLE_NAME}"))\n'
    result: subprocess.CompletedProcess[str] = subprocess.run(
        [sys.executable, "-c", child_code],
        check=True,
        capture_output=True,
        text=True,
    )
    logger.info("Child sees %s: %s", VARIABLE_NAME, result.stdout.strip())

    # Restore the process exactly as it was instead of leaving test or caller
    # state changed.
    if original_value is None:
        del os.environ[VARIABLE_NAME]
    else:
        os.environ[VARIABLE_NAME] = original_value

    logger.info("Restored %s: %s", VARIABLE_NAME, os.environ.get(VARIABLE_NAME))


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    demonstrate_environment_variables()


if __name__ == "__main__":
    main()
