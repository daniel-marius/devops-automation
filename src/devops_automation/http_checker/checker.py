import ipaddress
import logging
import socket
from collections.abc import Collection
from urllib.parse import parse_qsl, urlencode, urljoin, urlparse

import requests

logger = logging.getLogger(__name__)


class UnsafeUrlError(ValueError):
    pass


def _sanitize_url(url: str) -> str:
    try:
        parsed = urlparse(url)
        hostname = parsed.hostname
    except ValueError:
        return "[REDACTED URL]"

    if not parsed.scheme or not hostname:
        return "[REDACTED URL]"

    if ":" in hostname and not hostname.startswith("["):
        host = f"[{hostname}]"
    else:
        host = hostname

    try:
        if parsed.port is not None:
            host = f"{host}:{parsed.port}"
    except ValueError:
        return "[REDACTED URL]"

    query_params = parse_qsl(parsed.query, keep_blank_values=True)
    sensitive_names = {
        "authorization",
        "credential",
        "passwd",
        "password",
        "secret",
        "signature",
        "token",
    }
    sanitized_params = []
    for name, value in query_params:
        normalized = name.lower()
        is_sensitive = normalized in sensitive_names or any(
            marker in normalized for marker in ("auth", "key", "secret", "token")
        )
        sanitized_params.append((name, "REDACTED" if is_sensitive else value))

    sanitized = f"{parsed.scheme.lower()}://{host}{parsed.path}"
    if sanitized_params:
        sanitized = f"{sanitized}?{urlencode(sanitized_params)}"
    return sanitized


def _validate_url(url: str) -> None:
    try:
        parsed = urlparse(url)
        port = parsed.port
    except ValueError as exc:
        raise UnsafeUrlError("Invalid URL") from exc

    if parsed.scheme not in {"http", "https"}:
        raise UnsafeUrlError("Only HTTP and HTTPS URLs are allowed")
    if not parsed.hostname:
        raise UnsafeUrlError("URL must include a hostname")
    if parsed.username or parsed.password:
        raise UnsafeUrlError("URLs must not include embedded credentials")
    if port is not None and not 1 <= port <= 65535:
        raise UnsafeUrlError("Invalid URL port")

    hostname = parsed.hostname.rstrip(".")
    if "%" in hostname:
        raise UnsafeUrlError("Zone identifiers are not allowed")

    try:
        addresses = [ipaddress.ip_address(hostname)]
    except ValueError:
        try:
            resolved = socket.getaddrinfo(
                hostname, port or 443, type=socket.SOCK_STREAM
            )
        except socket.gaierror as exc:
            raise UnsafeUrlError("Hostname could not be resolved") from exc
        addresses = [
            ipaddress.ip_address(str(address[4][0]).split("%", 1)[0])
            for address in resolved
        ]

    if not addresses or any(not address.is_global for address in addresses):
        raise UnsafeUrlError("URL resolves to a non-public network address")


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
            safe_url = _sanitize_url(url)
            logger.debug("Checking URL: %s", safe_url)
            _validate_url(url)
            current_url = url

            for _ in range(5):
                response = requests.get(
                    url=current_url,
                    timeout=timeout,
                    allow_redirects=False,
                )
                if response.status_code not in {301, 302, 303, 307, 308}:
                    break

                location = response.headers.get("Location")
                if not location:
                    break
                current_url = urljoin(current_url, location)
                _validate_url(current_url)
            else:
                status = "TOO_MANY_REDIRECTS"
                results[url] = status
                continue

            status = (
                f"{response.status_code} OK"
                if response.ok
                else f"{response.status_code} {response.reason}"
            )
        except UnsafeUrlError as err:
            status = f"BLOCKED: {err}"
            logger.warning("Blocked unsafe URL %s", _sanitize_url(url))
        except requests.exceptions.Timeout:
            status = "TIMEOUT"
            logger.warning("Request to %s timed out.", _sanitize_url(url))
        except requests.exceptions.ConnectionError:
            status = "CONNECTION_ERROR"
            logger.warning("Connection error for %s.", _sanitize_url(url))
        except requests.exceptions.RequestException as err:
            status = f"REQUEST_ERROR: {type(err).__name__}"
            logger.warning(
                "Unexpected request error for %s: %s",
                _sanitize_url(url),
                type(err).__name__,
            )

        results[url] = status
        logger.debug("Checked: %-40s -> %s", _sanitize_url(url), status)

    logger.info("URL check finished.")
    return results
