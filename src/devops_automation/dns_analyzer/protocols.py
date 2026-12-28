"""Protocols for DNS analyzer and resolver."""

from collections.abc import Callable
from typing import Protocol

from devops_automation.dns_analyzer.models import DnsResolverResponse, Domain


class DnsAnalyzerProtocol(Protocol):
    """Protocol for DNS analyzer classes."""

    def analyze_dns(
        self, resolver: Callable[..., DnsResolverResponse], domains: list[Domain]
    ) -> None: ...


class DnsResolverProtocol(Protocol):
    """Protocol for DNS resolver classes."""

    def resolve_dns(self, domain: Domain) -> DnsResolverResponse: ...
