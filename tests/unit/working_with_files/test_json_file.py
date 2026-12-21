import json
from ipaddress import IPv4Address
from pathlib import Path

import pytest

from devops_automation.working_with_files.abc.json_file import ServerJsonFile
from devops_automation.working_with_files.models import Server, StatusEnum


def make_server() -> Server:
    return Server(
        hostname="web-01",
        ip_address=IPv4Address("192.0.2.10"),
        tags={"Name": "web", "Environment": "test"},
        role="frontend",
        status=StatusEnum.ACTIVE,
    )


def test_server_json_file_parses_and_serializes_models() -> None:
    json_file = ServerJsonFile()
    server = make_server()

    serialized = json_file.serialize([server])

    assert json.loads(serialized) == [
        {
            "hostname": "web-01",
            "ip_address": "192.0.2.10",
            "tags": {"Name": "web", "Environment": "test"},
            "role": "frontend",
            "status": "active",
        }
    ]
    assert json_file.parse(serialized) == [server]


def test_server_json_file_reads_and_writes(tmp_path: Path) -> None:
    json_file = ServerJsonFile()
    path = tmp_path / "servers.json"

    json_file.write(path, [make_server()])

    assert json_file.read(path) == [make_server()]


def test_server_json_file_rejects_non_array_root() -> None:
    json_file = ServerJsonFile()

    with pytest.raises(TypeError, match="JSON root must be an array of servers"):
        json_file.parse('{"hostname": "web-01"}')
