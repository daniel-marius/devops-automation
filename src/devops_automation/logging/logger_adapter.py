"""Logger adapter for brace-style message formatting."""

import logging
from collections.abc import Mapping
from typing import Any


class Message:
    """Lazily format a brace-style logging message."""

    def __init__(self, fmt: str, args: tuple[object, ...]) -> None:
        self.fmt = fmt
        self.args = args

    def __str__(self) -> str:
        return self.fmt.format(*self.args)


class StyleAdapter(logging.LoggerAdapter):
    """Adapt a logger to use ``str.format`` style message placeholders."""

    def __init__(
        self,
        logger: logging.Logger,
        extra: Mapping[str, object] | None = None,
        merge_extra: bool = False,
    ) -> None:
        super().__init__(logger, extra, merge_extra)

    def log(
        self,
        level: int,
        msg: object,
        *args: object,
        exc_info: Any = None,
        stack_info: bool = False,
        stacklevel: int = 1,
        extra: Mapping[str, object] | None = None,
        **kwargs: object,
    ) -> None:
        """Log a brace-formatted message at the requested level."""

        if not self.isEnabledFor(level):
            return

        if "stack_level" in kwargs:
            alias_stacklevel = kwargs.pop("stack_level")
            if isinstance(alias_stacklevel, int):
                stacklevel = alias_stacklevel

        formatted_msg = str(msg)
        processed_msg, processed_kwargs = self.process(
            formatted_msg,
            {
                "exc_info": exc_info,
                "stack_info": stack_info,
                "stacklevel": stacklevel + 1,
                "extra": extra,
                **kwargs,
            },
        )
        self.logger.log(
            level,
            Message(processed_msg, tuple(args)),
            **processed_kwargs,
        )
