from ipaddress import IPv4Address

from devops_automation.working_with_files.models import Server, StatusEnum


def test_model_package_exports_pydantic_models() -> None:
    server = Server.model_validate(
        {
            "hostname": "web-01",
            "ip_address": "192.168.1.10",
            "role": "web",
        }
    )

    assert server.ip_address == IPv4Address("192.168.1.10")
    assert server.status is StatusEnum.INACTIVE
    assert server.tags == {}


def test_server_model_validates_status_enum() -> None:
    server = Server.model_validate(
        {
            "hostname": "web-01",
            "ip_address": "192.168.1.10",
            "role": "web",
            "status": "active",
        }
    )

    assert server.status is StatusEnum.ACTIVE
