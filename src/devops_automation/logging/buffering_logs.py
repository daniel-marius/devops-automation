"""Logging decorator that buffers records until an error occurs."""

from __future__ import annotations

import logging
import sys
from collections.abc import Callable
from functools import wraps
from logging.handlers import MemoryHandler
from typing import ParamSpec, TypeVar

logger = logging.getLogger(__name__)
logger.addHandler(logging.NullHandler())

P = ParamSpec("P")
T = TypeVar("T")


def log_if_errors(
    logger: logging.Logger,
    target_handler: logging.Handler | None = None,
    flush_level: int | None = None,
    capacity: int | None = None,
) -> Callable[[Callable[P, T]], Callable[P, T]]:
    """Buffer successful-call logs and emit them when an error is logged."""

    if target_handler is None:
        target_handler = logging.StreamHandler()
    target = target_handler
    configured_flush_level = logging.ERROR if flush_level is None else flush_level
    configured_capacity = 100 if capacity is None else capacity

    def decorator(fn: Callable[P, T]) -> Callable[P, T]:
        """Decorator that buffers logs until an error occurs."""

        @wraps(fn)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            """Wrapper that buffers logs until an error occurs."""
            handler: MemoryHandler = MemoryHandler(
                capacity=configured_capacity,
                flushLevel=configured_flush_level,
                target=target,
            )
            logger.addHandler(hdlr=handler)
            try:
                return fn(*args, **kwargs)
            except Exception:
                logger.exception("Call failed")
                raise
            finally:
                logger.removeHandler(hdlr=handler)
                if handler.lock is not None:
                    with handler.lock:
                        handler.buffer.clear()
                else:
                    handler.buffer.clear()
                handler.close()

        return wrapper

    return decorator


def write_line(text: object) -> None:
    """Write a diagnostic line to stderr."""

    sys.stderr.write(f"{text}\n")


def foo(fail: bool = False) -> bool:
    """Emit sample records and optionally raise an error level record."""

    write_line("about to log at DEBUG ...")
    logger.debug("Actually logged at DEBUG")
    write_line("about to log at INFO ...")
    logger.info("Actually logged at INFO")
    write_line("about to log at WARNING ...")
    logger.warning("Actually logged at WARNING")
    if fail:
        write_line("about to log at ERROR ...")
        logger.error("Actually logged at ERROR")
        write_line("about to log at CRITICAL ...")
        logger.critical("Actually logged at CRITICAL")
    return fail


decorated_foo = log_if_errors(logger)(foo)
