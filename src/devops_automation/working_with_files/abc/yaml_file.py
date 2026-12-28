"""YAML reader and writer for server models."""

from collections.abc import Sequence

import yaml

from devops_automation.working_with_files.abc.file_read_write import FileReadWrite
from devops_automation.working_with_files.models import FileExtensionEnum, Server


class ServerYamlFile(FileReadWrite[list[Server], Sequence[Server]]):
    """Read and write YAML sequences containing ``Server`` models."""

    @property
    def file_extension(self) -> FileExtensionEnum:
        """Return the YAML suffix."""

        return FileExtensionEnum.YAML

    def parse(self, content: str) -> list[Server]:
        """Parse a YAML sequence and validate each item as a server."""

        records = yaml.safe_load(content)
        if not isinstance(records, list):
            raise TypeError("YAML root must be a sequence of servers")
        return [Server.model_validate(record) for record in records]

    def serialize(self, data: Sequence[Server]) -> str:
        """Serialize server models as a readable YAML sequence."""

        records = [server.model_dump(mode="json") for server in data]
        return yaml.safe_dump(records, sort_keys=False)
