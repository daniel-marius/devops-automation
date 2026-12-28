"""DNS resolver module for resolving domains and generating DNS responses."""

import socket
import time

from devops_automation.dns_analyzer.models import DnsResolverResponse, Domain


class DnsResolver:
    """DNS resolver class to resolve domains and generate DNS responses."""

    def resolve_dns(self, domain: Domain) -> DnsResolverResponse:
        """Resolve *domain* and report unique addresses and elapsed time."""
        start: float = time.perf_counter()

        try:
            # Resolve candidates exposed for streaming sockets. The response model
            # stores IPv4 addresses only, so filter the getaddrinfo families below.
            address_info = socket.getaddrinfo(
                host=domain.name,
                port=None,
                type=socket.SOCK_STREAM,
            )

            # getaddrinfo can return duplicate addresses, so keep only AF_INET
            # entries, then deduplicate and sort them for stable CSV output.
            addresses: list[str] = sorted(
                {str(info[4][0]) for info in address_info if info[0] == socket.AF_INET}
            )
            ms: float = (time.perf_counter() - start) * 1000

            return DnsResolverResponse.model_validate(
                {
                    "domain_name": domain.name,
                    "status": "Success",
                    "time_ms": round(ms, 2),
                    "ipv4_addresses": ", ".join(addresses),
                }
            )
        except socket.gaierror as error:
            # A gaierror means DNS lookup failed or the name could not be
            # resolved. Return a typed failure result instead of raising.
            return DnsResolverResponse.model_validate(
                {
                    "domain_name": domain.name,
                    "status": f"Failure: {error}",
                    "time_ms": 0.0,
                    "ipv4_addresses": "",
                }
            )
