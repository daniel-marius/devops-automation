"""Run a CSV-to-YAML conversion through the protocol pipeline."""

from pathlib import Path

from devops_automation.working_with_files.models import Server
from devops_automation.working_with_files.protocols.container import Container
from devops_automation.working_with_files.protocols.csv_file import (
    ServerCsvFileParser,
    ServerCsvFileReader,
    ServerCsvFileSerializer,
    ServerCsvFileWriter,
)
from devops_automation.working_with_files.protocols.data_pipeline import DataPipeline
from devops_automation.working_with_files.protocols.json_file import (
    JsonFileParser,
    JsonFileReader,
    JsonFileSerializer,
    JsonFileWriter,
)
from devops_automation.working_with_files.protocols.yaml_file import (
    YamlFileParser,
    YamlFileReader,
    YamlFileSerializer,
    YamlFileWriter,
)

DATA_DIRECTORY = Path(__file__).resolve().parent.parent
INPUT_PATH = DATA_DIRECTORY / "servers.csv"
OUTPUT_PATH = DATA_DIRECTORY / "servers_protocols.yaml"


def create_container() -> Container:
    """Register every available file-processing stage."""

    container: Container = Container()
    container.register("csv_reader", ServerCsvFileReader, singleton=True)
    container.register("csv_parser", ServerCsvFileParser, singleton=True)
    container.register("csv_serializer", ServerCsvFileSerializer, singleton=True)
    container.register("csv_writer", ServerCsvFileWriter, singleton=True)
    container.register("json_reader", JsonFileReader, singleton=True)
    container.register("json_parser", JsonFileParser, singleton=True)
    container.register("json_serializer", JsonFileSerializer, singleton=True)
    container.register("json_writer", JsonFileWriter, singleton=True)
    container.register("yaml_reader", YamlFileReader, singleton=True)
    container.register("yaml_parser", YamlFileParser, singleton=True)
    container.register("yaml_serializer", YamlFileSerializer, singleton=True)
    container.register("yaml_writer", YamlFileWriter, singleton=True)
    return container


def create_csv_to_yaml_pipeline(
    container: Container,
) -> DataPipeline[str, list[Server], str]:
    """Compose the registered CSV input and YAML output stages."""

    return DataPipeline(
        reader=container.resolve("csv_reader"),
        parser=container.resolve("csv_parser"),
        serializer=container.resolve("yaml_serializer"),
        writer=container.resolve("yaml_writer"),
    )


def main() -> None:
    """Run the registered CSV-to-YAML pipeline."""

    pipeline: DataPipeline[str, list[Server], str] = create_csv_to_yaml_pipeline(
        container=create_container(),
    )
    pipeline.run(input_path=INPUT_PATH, output_path=OUTPUT_PATH)


if __name__ == "__main__":
    main()
