from ipaddress import IPv4Address
from pathlib import Path

from devops_automation.working_with_files.abc.csv_file import ServerCsvFile
from devops_automation.working_with_files.models import Server, StatusEnum


def test_server_csv_file_round_trip(tmp_path: Path) -> None:
    server_file = ServerCsvFile()
    server = Server(
        hostname="web-01",
        ip_address=IPv4Address("192.0.2.10"),
        tags={"Name": "web", "Environment": "test"},
        role="frontend",
        status=StatusEnum.ACTIVE,
    )
    csv_path = tmp_path / "servers.csv"

    server_file.write(csv_path, [server])

    assert server_file.read(csv_path) == [server]


def test_server_csv_file_parses_and_serializes_models() -> None:
    server_file = ServerCsvFile()
    content = (
        "hostname,ip_address,tags,role,status\r\n"
        "web-01,192.0.2.10,\"web, test\",frontend,active\r\n"
    )
    expected = Server(
        hostname="web-01",
        ip_address=IPv4Address("192.0.2.10"),
        tags={"Name": "web", "Environment": "test"},
        role="frontend",
        status=StatusEnum.ACTIVE,
    )

    parsed = server_file.parse(content)

    assert parsed == [expected]
    assert server_file.serialize(parsed) == content
