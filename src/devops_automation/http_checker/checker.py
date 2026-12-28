import http.client
import logging
import socket
from collections.abc import Collection
from urllib.parse import urljoin

from devops_automation.exception_handling.exceptions import UnsafeUrlError
from devops_automation.http_checker.helper_methods import (
    sanitize_terminal_output,
    sanitize_url,
    send_http_request,
    validate_timeout,
    validate_url,
)
from devops_automation.http_checker.models import HttpResult

logger = logging.getLogger(__name__)

# Backward-compatible private names used by existing callers and tests.
# Keeping these aliases in the checker module avoids breaking imports while
# the implementation remains separated into helper methods.
_sanitize_url = sanitize_url
_validate_url = validate_url
_send_http_request = send_http_request


def check_urls(
    urls: Collection[str],
    timeout: int = 5,
) -> dict[str, str]:
    """
    Check URLs and return one status string for each original input URL.

    This function is the orchestration boundary for the HTTP checker.  For
    each URL it validates the destination, sends the request, handles common
    network failures, and follows safe redirects.  It deliberately keeps
    URL/security policy in helper functions so callers do not need to know
    about DNS resolution or pinned connections.

    Args:
        urls: URL strings to check.  The collection is also used as the output
            key order and may contain duplicate-free or repeated values.
        timeout: Maximum time in seconds for each individual request.

    Returns:
        A dictionary mapping each original URL to a status such as
        ``"200 OK"``, ``"TIMEOUT"``, ``"CONNECTION_ERROR"``, or
        ``"BLOCKED: ..."``.

    Security facts:
    - Every original URL and redirect destination is validated, preventing an
      allowed public URL from redirecting the process to internal services.
    - The redirect limit prevents redirect cycles and resource exhaustion.
    - Sanitized URLs are used for logs, while the original URL is still used
      for the request only after validation.
    - These controls mitigate application-level SSRF and secret disclosure,
      but they should be combined with network-level egress restrictions.

    Raises:
        None: Expected validation and network exceptions are converted into
            result status strings so one bad URL does not stop the batch.
    """

    try:
        timeout = validate_timeout(timeout=timeout)
    except UnsafeUrlError as err:
        logger.warning("Invalid timeout: %s", err)
        return {url: f"BLOCKED: {err}" for url in urls}

    logger.info(f"Starting check for {len(urls)} URLs with a timeout of {timeout}")
    results: dict[str, str] = {}

    for url in urls:
        status: str = "UNKNOWN"

        try:
            # Never put credentials or sensitive query values in log messages.
            safe_url: str = sanitize_terminal_output(value=sanitize_url(url=url))
            logger.debug("Checking URL: %s", safe_url)
            current_url = url

            # A fixed redirect limit prevents redirect cycles and resource
            # exhaustion from causing an effectively unbounded check.
            for _ in range(5):
                # Resolve and validate again for every hop.  This is necessary
                # because redirects can change both the hostname and its IP
                # addresses, including from public to private networks.
                hostname, address, port = _validate_url(url=current_url)
                response: HttpResult = _send_http_request(
                    url=current_url,
                    hostname=hostname,
                    address=address,
                    port=port,
                    timeout=timeout,
                )
                if response.status_code not in {301, 302, 303, 307, 308}:
                    break

                location: str | None = response.headers.get("location")

                # A redirect response without a Location header has no safe
                # destination to follow, so report its HTTP status normally.
                if not location:
                    break

                try:
                    # Bound untrusted server input before parsing or logging it.
                    if len(location) > 8192:
                        raise UnsafeUrlError("Redirect URL is too long")

                    # Control characters can alter terminal/log output or create
                    # ambiguous URL parsing behavior, so reject them here.
                    if any(ord(char) < 32 or ord(char) == 127 for char in location):
                        raise UnsafeUrlError("Invalid redirect URL")

                    # Relative redirects such as "/login" are valid and must be
                    # resolved against the URL that produced the response.
                    redirect_url: str = urljoin(base=current_url, url=location)

                    # Re-run validation before the next connection attempt.
                    _validate_url(url=redirect_url)

                except (ValueError, UnsafeUrlError) as err:
                    raise UnsafeUrlError("Invalid redirect URL") from err

                current_url: str = redirect_url
            else:
                status = "TOO_MANY_REDIRECTS"
                results[url] = status
                continue

            safe_reason: str = sanitize_terminal_output(value=response.reason)
            status = (
                f"{response.status_code} OK"
                if 200 <= response.status_code < 400
                else f"{response.status_code} {safe_reason}"
            )
        except UnsafeUrlError as err:
            status = f"BLOCKED: {err}"
            logger.warning(
                "Blocked unsafe URL %s",
                sanitize_terminal_output(value=sanitize_url(url=url)),
            )

        except TimeoutError:
            status = "TIMEOUT"
            logger.warning(
                "Request to %s timed out.",
                sanitize_terminal_output(value=sanitize_url(url=url)),
            )

        except (
            socket.gaierror,
            ConnectionError,
            http.client.HTTPException,
            OSError,
        ):
            status = "CONNECTION_ERROR"
            logger.warning(
                "Connection error for %s.",
                sanitize_terminal_output(value=sanitize_url(url=url)),
            )

        results[url] = status
        logger.debug(
            "Checked: %-40s -> %s",
            sanitize_terminal_output(value=sanitize_url(url=url)),
            sanitize_terminal_output(value=status),
        )

    logger.info("URL check finished.")
    return results
