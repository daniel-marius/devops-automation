"""CSV reader and writer for server models."""

import csv
import io
from collections.abc import Mapping, Sequence

from devops_automation.working_with_files.abc.file_read_write import FileReadWrite
from devops_automation.working_with_files.models import FileExtensionEnum, Server


class ServerCsvFile(FileReadWrite[list[Server], Sequence[Server]]):
    """Read and write CSV files containing serialized ``Server`` models."""

    _tag_headers = ("Name", "Environment")

    @property
    def file_extension(self) -> FileExtensionEnum:
        """Return the CSV suffix."""

        return FileExtensionEnum.CSV

    def parse(self, content: str) -> list[Server]:
        """Parse CSV text into validated server models."""

        reader = csv.DictReader(io.StringIO(initial_value=content, newline=""))
        return [self._server_from_raw(raw=row) for row in reader]

    def serialize(self, data: Sequence[Server]) -> str:
        """Serialize server models into CSV text."""

        rows: list[dict[str, str]] = [
            self._server_to_raw(server=server) for server in data
        ]
        # Preserve the first-seen column order while removing duplicate names.
        fieldnames: list[str] = list(dict.fromkeys(key for row in rows for key in row))

        output = io.StringIO(newline="")
        writer = csv.DictWriter(f=output, fieldnames=fieldnames)
        if fieldnames:
            writer.writeheader()
            writer.writerows(rowdicts=rows)
        return output.getvalue()

    @classmethod
    def _server_from_raw(cls, raw: Mapping[str, str]) -> Server:
        """Validate one CSV row and map its comma-separated tags."""

        tag_values = [value.strip() for value in raw["tags"].split(",")]
        tags = dict(zip(cls._tag_headers, tag_values, strict=False))
        return Server.model_validate(
            {
                "hostname": raw["hostname"],
                "ip_address": raw["ip_address"],
                "tags": tags,
                "role": raw["role"],
                "status": raw["status"],
            }
        )

    @staticmethod
    def _server_to_raw(server: Server) -> dict[str, str]:
        """Convert a server model to CSV-compatible string values."""

        return {
            "hostname": server.hostname,
            "ip_address": str(server.ip_address),
            "tags": ", ".join(server.tags.values()),
            "role": server.role,
            "status": server.status.value,
        }
