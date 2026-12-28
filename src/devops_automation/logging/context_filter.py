"""Logging filter that adds request context to log records."""

import logging
from random import choice
from typing import ClassVar


class ContextFilter(logging.Filter):
    """Inject random sample user and IP context into log records."""

    USERS: ClassVar[tuple[str, ...]] = (
        "user_a",
        "user_b",
        "user_c",
    )
    IP_ADDRESSES: ClassVar[tuple[str, ...]] = (
        "123.231.231.123",
        "127.0.0.1",
        "192.168.0.1",
    )

    def filter(self, record: logging.LogRecord) -> bool:
        """Add sample context fields and allow the record to be emitted."""

        record.ip = choice(self.IP_ADDRESSES)
        record.user = choice(self.USERS)
        return True
