"""Run the ABC-based CSV-to-YAML conversion example."""

from pathlib import Path

from devops_automation.working_with_files.abc.csv_file import ServerCsvFile
from devops_automation.working_with_files.abc.yaml_file import ServerYamlFile
from devops_automation.working_with_files.models.pydantic_models import Server

DATA_DIRECTORY = Path(__file__).resolve().parent.parent
INPUT_PATH = DATA_DIRECTORY / "servers.csv"
OUTPUT_PATH = DATA_DIRECTORY / "servers_abc.yaml"


def main() -> None:
    """Run the ABC-based CSV-to-YAML conversion example."""

    servers: list[Server] = ServerCsvFile().read(INPUT_PATH)
    ServerYamlFile().write(OUTPUT_PATH, servers)


if __name__ == "__main__":
    main()
