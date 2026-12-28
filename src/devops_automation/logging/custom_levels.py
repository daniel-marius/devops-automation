"""Logging configuration for the devops automation application."""

import json
import logging
import logging.config
from collections.abc import Callable
from typing import Final

CONFIG: Final[str] = """
{
    "version": 1,
    "disable_existing_loggers": false,
    "formatters": {
        "simple": {
            "format": "%(levelname)s - %(message)s"
        }
    },
    "filters": {
        "warnings_and_below": {
            "()" : "devops_automation.logging.custom_levels.filter_maker",
            "level": "WARNING"
        }
    },
    "handlers": {
        "stdout": {
            "class": "logging.StreamHandler",
            "level": "INFO",
            "formatter": "simple",
            "stream": "ext://sys.stdout",
            "filters": ["warnings_and_below"]
        },
        "stderr": {
            "class": "logging.StreamHandler",
            "level": "ERROR",
            "formatter": "simple",
            "stream": "ext://sys.stderr"
        },
        "file": {
            "class": "logging.FileHandler",
            "formatter": "simple",
            "filename": "app.log",
            "mode": "w"
        }
    },
    "root": {
        "level": "DEBUG",
        "handlers": [
            "stderr",
            "stdout",
            "file"
        ]
    }
}
"""


def filter_maker(level: str) -> Callable[[logging.LogRecord], bool]:
    """Create a log filter that accepts records up to ``level``."""

    numeric_level: int | None = logging.getLevelNamesMapping().get(level)
    if numeric_level is None:
        raise ValueError(f"Unknown logging level: {level}")

    def filter_func(record: logging.LogRecord) -> bool:
        return record.levelno <= numeric_level

    return filter_func


def setup_logging() -> None:
    """Apply the application logging configuration."""

    logging.config.dictConfig(json.loads(CONFIG))
