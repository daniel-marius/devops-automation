"""Structural interfaces for the data pipeline stages."""

from pathlib import Path
from typing import Protocol


class Reader[RawT](Protocol):
    """Read raw data from an input path."""

    def read(self, path: Path) -> RawT: ...


class Parser[RawT, ModelT](Protocol):
    """Convert raw input into validated application data."""

    def parse(self, raw: RawT) -> ModelT: ...


class Serializer[ModelT, OutputT](Protocol):
    """Convert application data to an output representation."""

    def serialize(self, model: ModelT) -> OutputT: ...


class Writer[OutputT](Protocol):
    """Write serialized output to a destination path."""

    def write(self, path: Path, output: OutputT) -> None: ...
