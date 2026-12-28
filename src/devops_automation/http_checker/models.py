"""Models for the HTTP checker."""

from pydantic import BaseModel, ConfigDict


class HttpResult(BaseModel):
    """A small immutable result returned across the HTTP helper boundary.

    The model gives status parsing, header handling, and caller code a stable
    shape while Pydantic validation prevents invalid status data in this layer.
    It is frozen so an HTTP result cannot be modified after a network response
    has been converted into application data.
    """

    model_config = ConfigDict(frozen=True)

    status_code: int
    reason: str
    headers: dict[str, str]
