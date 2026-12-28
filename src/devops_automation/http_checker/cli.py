"""Command-line interface for the HTTP checker."""

import logging
from collections.abc import Collection

import click

from devops_automation.http_checker.checker import check_urls
from devops_automation.http_checker.helper_methods import (
    sanitize_terminal_output,
    sanitize_url,
)

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)-8s %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

logger = logging.getLogger(__name__)


@click.command()
@click.argument("urls", nargs=-1)
@click.option(
    "--timeout",
    default=5,
    type=click.IntRange(min=1, max=300),
    help="Timeout in seconds for each request.",
)
@click.option("--verbose", "-v", is_flag=True, help="Enable debug logging.")
def main(urls: Collection[str], timeout: int, verbose: bool) -> None:
    """
    Run the URL checker from the command line.

    Click collects the positional URLs into ``urls`` and converts command-line
    options such as ``--timeout`` to Python values before calling this function.
    The HTTP work itself is delegated to ``check_urls`` so the CLI and network
    logic can be tested independently.
    """
    if verbose:
        # Verbose mode changes the root logger so both this CLI and checker
        # modules emit DEBUG messages.
        logging.getLogger().setLevel(logging.DEBUG)
        logger.debug("Verbose logging enabled.")

    logger.debug(
        "Received urls: %s",
        [sanitize_terminal_output(value=sanitize_url(url=url)) for url in urls],
    )
    logger.debug("Received timeout: %s", timeout)
    logger.debug("Received verbose: %s", verbose)

    if not urls:
        logger.warning("No URLs provided to check.")
        click.echo("Usage: check-urls <URL1> <URL2> ...")
        return

    logger.info(f"Starting check for {len(urls)} URLs.")

    results = check_urls(urls, timeout)

    click.echo("\n--- Results ---")
    for url, status in results.items():
        safe_url: str = sanitize_terminal_output(value=sanitize_url(url=url))
        safe_status: str = sanitize_terminal_output(value=status)

        fg_color = "green" if "OK" in safe_status else "red"

        click.secho(
            f"{safe_url:<40} -> {safe_status}",
            fg=fg_color,
        )


if __name__ == "__main__":
    main()
