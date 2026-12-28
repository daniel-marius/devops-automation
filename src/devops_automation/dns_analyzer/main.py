from devops_automation.dns_analyzer.data_pipeline import DataPipeline
from devops_automation.dns_analyzer.dns_analyzer import DnsAnalyzer
from devops_automation.dns_analyzer.dns_resolver import DnsResolver
from devops_automation.dns_analyzer.models import Domain

DOMAINS = [
    Domain(name="example.com"),
    Domain(name="python.org"),
    Domain(name="openai.com"),
    Domain(name="github.com"),
]


def main() -> None:
    """Wire the resolver and analyzer together, then run the default domains."""

    dns_analyzer: DnsAnalyzer = DnsAnalyzer()
    dns_resolver: DnsResolver = DnsResolver()
    data_pipeline: DataPipeline = DataPipeline(
        dns_analyzer=dns_analyzer,
        dns_resolver=dns_resolver,
    )

    data_pipeline.run(domains=DOMAINS)


if __name__ == "__main__":
    main()
