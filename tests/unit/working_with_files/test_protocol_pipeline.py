from ipaddress import IPv4Address
from pathlib import Path

import pytest

from devops_automation.working_with_files.models import Server, StatusEnum
from devops_automation.working_with_files.protocols import main as protocol_main
from devops_automation.working_with_files.protocols.container import Container
from devops_automation.working_with_files.protocols.main import (
    create_container,
    create_csv_to_yaml_pipeline,
)
from devops_automation.working_with_files.protocols.yaml_file import (
    YamlFileParser,
    YamlFileReader,
)


def test_container_resolves_registered_singleton() -> None:
    container = Container()
    container.register("list", list, singleton=True)

    assert container.resolve("list") is container.resolve("list")


def test_container_raises_for_missing_provider() -> None:
    with pytest.raises(ValueError, match="No provider registered for 'missing'"):
        Container().resolve("missing")


def test_registered_pipeline_converts_csv_servers_to_yaml(
    tmp_path: Path,
) -> None:
    input_path = tmp_path / "source.csv"
    output_path = tmp_path / "destination.yaml"
    input_path.write_text(
        "hostname,ip_address,tags,role,status\n"
        'web-01,192.0.2.10,"web, test",frontend,active\n',
        encoding="utf-8",
    )
    expected_server = Server(
        hostname="web-01",
        ip_address=IPv4Address("192.0.2.10"),
        tags={"Name": "web", "Environment": "test"},
        role="frontend",
        status=StatusEnum.ACTIVE,
    )

    container = create_container()
    pipeline = create_csv_to_yaml_pipeline(container)
    parsed_servers = pipeline.run(input_path, output_path)

    assert parsed_servers == [expected_server]
    assert YamlFileParser().parse(YamlFileReader().read(output_path)) == [
        expected_server
    ]


def test_module_main_reads_packaged_input_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    output_path = tmp_path / "servers.yaml"
    monkeypatch.setattr(protocol_main, "OUTPUT_PATH", output_path)

    protocol_main.main()

    assert output_path.is_file()
    assert YamlFileParser().parse(YamlFileReader().read(output_path))
