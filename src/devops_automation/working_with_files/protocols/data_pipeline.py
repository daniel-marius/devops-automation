"""Pipeline orchestration for file-reading and serialization stages."""

from pathlib import Path

from devops_automation.working_with_files.protocols.protocols import (
    Parser,
    Reader,
    Serializer,
    Writer,
)


class DataPipeline[RawT, ModelT, OutputT]:
    """Run reader, parser, serializer, and writer stages in order."""

    def __init__(
        self,
        reader: Reader[RawT],
        parser: Parser[RawT, ModelT],
        serializer: Serializer[ModelT, OutputT],
        writer: Writer[OutputT],
    ) -> None:
        self.reader = reader
        self.parser = parser
        self.serializer = serializer
        self.writer = writer

    def run(self, input_path: Path, output_path: Path) -> ModelT:
        """Process one file and return the parsed model."""

        raw_data = self.reader.read(path=input_path)
        model = self.parser.parse(raw=raw_data)
        output = self.serializer.serialize(model=model)
        self.writer.write(path=output_path, output=output)
        return model
