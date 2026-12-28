"""Custom context managers for exception handling and directory management."""

import logging
import os
from contextlib import contextmanager

logger = logging.getLogger(__name__)


@contextmanager
def change_directory(new_directory: str):
    """Context manager to temporarily change the working directory."""

    original_directory = os.getcwd()
    try:
        logger.info(f"Changing directory from {original_directory} to {new_directory}")
        os.makedirs(new_directory, exist_ok=True)
        os.chdir(new_directory)
        yield new_directory
    finally:
        os.chdir(original_directory)
        logger.info(f"Reverted directory back to {original_directory}")


def main() -> None:
    logger.info(f"Start: {os.getcwd()}")

    with change_directory("temp_dir") as new_dir:
        logger.info(f"Inside: {new_dir}")

    logger.info(f"End: {os.getcwd()}")
