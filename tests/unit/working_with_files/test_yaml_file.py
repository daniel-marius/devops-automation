from ipaddress import IPv4Address
from pathlib import Path

import pytest
import yaml

from devops_automation.working_with_files.abc.yaml_file import ServerYamlFile
from devops_automation.working_with_files.models import Server, StatusEnum


def make_server() -> Server:
    return Server(
        hostname="web-01",
        ip_address=IPv4Address("192.0.2.10"),
        tags={"Name": "web", "Environment": "test"},
        role="frontend",
        status=StatusEnum.ACTIVE,
    )


def test_server_yaml_file_parses_and_serializes_models() -> None:
    yaml_file = ServerYamlFile()
    server = make_server()

    serialized = yaml_file.serialize([server])

    assert yaml.safe_load(serialized) == [
        {
            "hostname": "web-01",
            "ip_address": "192.0.2.10",
            "tags": {"Name": "web", "Environment": "test"},
            "role": "frontend",
            "status": "active",
        }
    ]
    assert yaml_file.parse(serialized) == [server]


def test_server_yaml_file_reads_and_writes(tmp_path: Path) -> None:
    yaml_file = ServerYamlFile()
    path = tmp_path / "servers.yaml"

    yaml_file.write(path, [make_server()])

    assert yaml_file.read(path) == [make_server()]


@pytest.mark.parametrize("content", ["{}", ""])
def test_server_yaml_file_rejects_non_sequence_root(content: str) -> None:
    yaml_file = ServerYamlFile()

    with pytest.raises(TypeError, match="YAML root must be a sequence of servers"):
        yaml_file.parse(content)
