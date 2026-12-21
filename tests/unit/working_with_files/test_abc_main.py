from ipaddress import IPv4Address
from pathlib import Path

import pytest

from devops_automation.working_with_files.abc import main as abc_main
from devops_automation.working_with_files.abc.yaml_file import ServerYamlFile
from devops_automation.working_with_files.models import Server, StatusEnum


def test_abc_main_converts_csv_to_yaml(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    input_path = tmp_path / "source.csv"
    output_path = tmp_path / "result.yaml"
    input_path.write_text(
        "hostname,ip_address,tags,role,status\n"
        'web-01,192.0.2.10,"web, test",frontend,active\n',
        encoding="utf-8",
    )
    monkeypatch.setattr(abc_main, "INPUT_PATH", input_path)
    monkeypatch.setattr(abc_main, "OUTPUT_PATH", output_path)

    abc_main.main()

    assert ServerYamlFile().read(output_path) == [
        Server(
            hostname="web-01",
            ip_address=IPv4Address("192.0.2.10"),
            tags={"Name": "web", "Environment": "test"},
            role="frontend",
            status=StatusEnum.ACTIVE,
        )
    ]
