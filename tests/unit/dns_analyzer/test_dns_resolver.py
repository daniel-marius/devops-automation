import socket

from pytest_mock import MockerFixture

from devops_automation.dns_analyzer.dns_resolver import DnsResolver
from devops_automation.dns_analyzer.models import Domain


def test_resolve_dns_success_deduplicates_and_sorts_ipv4(
    mocker: MockerFixture,
) -> None:
    domain = Domain(name="example.com")
    address_info = [
        (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("192.0.2.20", 0)),
        (socket.AF_INET6, socket.SOCK_STREAM, 6, "", ("2001:db8::20", 0, 0, 0)),
        (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("192.0.2.10", 0)),
        (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("192.0.2.20", 0)),
    ]
    mocker.patch(
        "devops_automation.dns_analyzer.dns_resolver.socket.getaddrinfo",
        return_value=address_info,
    )
    mocker.patch(
        "devops_automation.dns_analyzer.dns_resolver.time.perf_counter",
        side_effect=[10.0, 10.0123],
    )

    result = DnsResolver().resolve_dns(domain)

    assert result.domain_name == "example.com"
    assert result.status == "Success"
    assert result.time_ms == 12.3
    assert result.ipv4_addresses == "192.0.2.10, 192.0.2.20"


def test_resolve_dns_empty_ipv4_list(mocker: MockerFixture) -> None:
    domain = Domain(name="ipv6-only.example")
    address_info = [
        (socket.AF_INET6, socket.SOCK_STREAM, 6, "", ("2001:db8::10", 0, 0, 0)),
    ]
    mocker.patch(
        "devops_automation.dns_analyzer.dns_resolver.socket.getaddrinfo",
        return_value=address_info,
    )

    result = DnsResolver().resolve_dns(domain)

    assert result.status == "Success"
    assert result.ipv4_addresses == ""


def test_resolve_dns_gaierror(mocker: MockerFixture) -> None:
    domain = Domain(name="missing.example")
    mocker.patch(
        "devops_automation.dns_analyzer.dns_resolver.socket.getaddrinfo",
        side_effect=socket.gaierror(socket.EAI_NONAME, "Name or service not known"),
    )

    result = DnsResolver().resolve_dns(domain)

    assert result.domain_name == "missing.example"
    assert result.status.startswith("Failure:")
    assert "Name or service not known" in result.status
    assert result.time_ms == 0.0
    assert result.ipv4_addresses == ""
