"""DNS analyzer module for resolving domains and generating reports."""

import csv
import logging
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from devops_automation.dns_analyzer.models import DnsResolverResponse, Domain

DATA_DIRECTORY = Path(__file__).resolve().parent
HEADER = list(DnsResolverResponse.model_fields.keys())
MAX_WORKERS = 8

logger = logging.getLogger(__name__)


class DnsAnalyzer:
    """DNS analyzer class to resolve domains and generate reports."""

    def analyze_dns(
        self, resolver: Callable[..., DnsResolverResponse], domains: list[Domain]
    ) -> None:
        """Resolve all domains concurrently and write a timestamped CSV report."""
        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
            # map preserves domain order even though resolution runs concurrently.
            rows = list(pool.map(resolver, domains))
        file_name: str = datetime.now().strftime(
            f"{DATA_DIRECTORY / 'dns_report_%Y%m%d_%H%M%S.csv'}"
        )

        with open(file=file_name, mode="w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(HEADER)
            # Convert each Pydantic response into values in HEADER order.
            writer.writerows(
                [row.model_dump(include=set(HEADER)).values() for row in rows]
            )

        logger.info("Resolved %d domains: %s", len(rows), rows)
        logger.info("Report registered to: %s", file_name)
