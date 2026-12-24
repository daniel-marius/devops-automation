from devops_automation.dns_analyzer.models import Domain
from devops_automation.dns_analyzer.protocols import (
    DnsAnalyzerProtocol,
    DnsResolverProtocol,
)


class DataPipeline:
    def __init__(
        self,
        dns_analyzer: DnsAnalyzerProtocol,
        dns_resolver: DnsResolverProtocol,
    ) -> None:
        self.dns_analyzer = dns_analyzer
        self.dns_resolver = dns_resolver

    def run(self, domains: list[Domain]) -> None:
        # Pass the bound resolver method so the analyzer can execute it across
        # domains without depending on a concrete resolver implementation.
        self.dns_analyzer.analyze_dns(
            resolver=self.dns_resolver.resolve_dns,
            domains=domains,
        )
