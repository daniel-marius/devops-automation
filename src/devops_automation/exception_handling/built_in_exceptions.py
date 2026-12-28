"""Exception handling utilities for built-in exceptions."""

import builtins
import inspect
import logging

logger = logging.getLogger(__name__)


def file_not_found_error(file_path: str) -> None:
    """Read a file while logging and preserving the original filesystem error."""

    try:
        with open(file_path, "r") as f:
            f.read()
    except FileNotFoundError:
        logger.error(f"File not found: {file_path}")
        raise
    except PermissionError:
        logger.error(f"Permission denied: {file_path}")
        raise
    except OSError as e:
        logger.error(f"OS error occurred while accessing {file_path}: {e}")
        raise


def show_tree(base, level=0, max_depth=1) -> None:
    """Log a built-in class hierarchy below a selected base class."""

    if level > max_depth:
        return

    for name, obj in vars(builtins).items():
        if inspect.isclass(obj) and issubclass(obj, base) and obj is not base:
            logger.info("  " * level + name)
            show_tree(obj, level + 1, max_depth)
