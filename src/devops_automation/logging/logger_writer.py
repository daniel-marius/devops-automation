"""File-like adapter that forwards writes to a standard logger."""

import logging


class LoggerWriter:
    """Forward non-empty-line writes to a logger at a fixed level."""

    def __init__(self, logger: logging.Logger, level: int) -> None:
        self.logger = logger
        self.level = level

    def write(self, message: str) -> None:
        """Log a message unless it is only a newline."""

        if message != "\n":
            self.logger.log(self.level, message)

    def flush(self) -> None:
        """Provide the no-op flush method expected by file-like consumers."""

    def close(self) -> None:
        """Provide the no-op close method expected by file-like consumers."""
