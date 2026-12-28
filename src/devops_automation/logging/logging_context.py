"""Temporary logging level and handler context manager."""

from __future__ import annotations

import logging
from types import TracebackType
from typing import Self


class LoggingContext:
    """Temporarily change a logger's level or add a handler."""

    def __init__(
        self,
        logger: logging.Logger,
        level: int | None = None,
        handler: logging.Handler | None = None,
        close: bool = True,
    ) -> None:
        self.logger = logger
        self.level = level
        self.handler = handler
        self.close = close
        self.old_level: int | None = None

    def __enter__(self) -> Self:
        """Enter the logging context, applying the temporary level and handler."""

        if self.level is not None:
            self.old_level = self.logger.level
            self.logger.setLevel(self.level)
        if self.handler is not None:
            self.logger.addHandler(self.handler)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> bool:
        """Exit the logging context, restoring the original level and removing the handler."""

        if self.level is not None and self.old_level is not None:
            self.logger.setLevel(self.old_level)
        if self.handler is not None:
            self.logger.removeHandler(self.handler)
        if self.handler is not None and self.close:
            self.handler.close()
        return False
