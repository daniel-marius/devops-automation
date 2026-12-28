"""JSON reader and writer for server models."""

import json
from collections.abc import Sequence

from devops_automation.working_with_files.abc.file_read_write import FileReadWrite
from devops_automation.working_with_files.models import FileExtensionEnum, Server


class ServerJsonFile(FileReadWrite[list[Server], Sequence[Server]]):
    """Read and write JSON arrays containing serialized ``Server`` models."""

    @property
    def file_extension(self) -> FileExtensionEnum:
        """Return the JSON suffix."""

        return FileExtensionEnum.JSON

    def parse(self, content: str) -> list[Server]:
        """Parse a JSON array and validate each item as a server."""

        records = json.loads(content)
        if not isinstance(records, list):
            raise TypeError("JSON root must be an array of servers")
        return [Server.model_validate(record) for record in records]

    def serialize(self, data: Sequence[Server]) -> str:
        """Serialize server models as a readable JSON array."""

        records = [server.model_dump(mode="json") for server in data]
        return json.dumps(records, indent=2)
