import logging
from collections.abc import Collection

import requests

logger = logging.getLogger(__name__)


def check_urls(
    urls: Collection[str],
    timeout: int = 5,
) -> dict[str, str]:
    """
    Checks a list of URLs and returns their status.

    Args:
        urls: A list of URL strings to check.
        timeout: Maximum time in seconds to wait for each request. Defaults to 5.

    Returns:
        A dictionary mapping each URL to its status string.
    """

    logger.info(f"Starting check for {len(urls)} URLs with a timeout of {timeout}")
    results: dict[str, str] = {}

    for url in urls:
        status: str = "UNKNOWN"

        try:
            logger.debug(f"Checking URL: {url}")
            response = requests.get(url=url, timeout=timeout)

            status = (
                f"{response.status_code} OK"
                if response.ok
                else f"{response.status_code} {response.reason}"
            )
        except requests.exceptions.Timeout:
            status = "TIMEOUT"
            logger.warning(f"Request to {url} timed out.")
        except requests.exceptions.ConnectionError:
            status = "CONNECTION_ERROR"
            logger.warning(f"Connection error for {url}.")
        except requests.exceptions.RequestException as err:
            status = f"REQUEST_ERROR: {type(err).__name__}"
            logger.exception(
                f"An unexpected request error occurred for {url}",
            )

        results[url] = status
        logger.debug(f"Checked: {url:<40} -> {status}")

    logger.info("URL check finished.")
    return results
