import http.client
import ipaddress
import logging
import socket
import ssl
from collections.abc import Collection
from urllib.parse import parse_qsl, urlencode, urljoin, urlparse

from devops_automation.exception_handling.exceptions import UnsafeUrlError
from devops_automation.http_checker.models import HttpResult

logger = logging.getLogger(__name__)


class PinningHTTPSConnection(http.client.HTTPSConnection):
    def __init__(
        self,
        address: str,
        port: int,
        timeout: int,
        context: ssl.SSLContext,
        server_hostname: str,
    ) -> None:
        super().__init__(
            address,
            port=port,
            timeout=timeout,
            context=context,
        )
        self.server_hostname = server_hostname
        self.ssl_context = context

    def connect(self) -> None:
        sock = socket.create_connection(
            (self.host, self.port),
            timeout=self.timeout,
        )
        self.sock = self.ssl_context.wrap_socket(
            sock,
            server_hostname=self.server_hostname,
        )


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


def _send_http_request(
    url: str,
    hostname: str,
    address: str,
    port: int,
    timeout: int,
) -> HttpResult:
    parsed = urlparse(url)
    target = parsed.path or "/"
    if parsed.query:
        target = f"{target}?{parsed.query}"

    host_header = hostname
    if (parsed.scheme == "http" and port != 80) or (
        parsed.scheme == "https" and port != 443
    ):
        host_header = f"{hostname}:{port}"

    if parsed.scheme == "https":
        context = ssl.create_default_context()
        connection = PinningHTTPSConnection(
            address,
            port=port,
            timeout=timeout,
            context=context,
            server_hostname=hostname,
        )
    else:
        connection = http.client.HTTPConnection(
            address,
            port=port,
            timeout=timeout,
        )

    try:
        connection.request("GET", target, headers={"Host": host_header})
        response = connection.getresponse()
        headers = {name.lower(): value for name, value in response.getheaders()}
        return HttpResult(
            status_code=response.status,
            reason=response.reason,
            headers=headers,
        )
    finally:
        connection.close()


def _validate_url(url: str) -> tuple[str, str, int]:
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

    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    try:
        addresses = [ipaddress.ip_address(hostname)]
    except ValueError:
        try:
            resolved = socket.getaddrinfo(hostname, port, type=socket.SOCK_STREAM)
        except socket.gaierror as exc:
            raise UnsafeUrlError("Hostname could not be resolved") from exc
        addresses = [
            ipaddress.ip_address(str(address[4][0]).split("%", 1)[0])
            for address in resolved
        ]

    if not addresses or any(not address.is_global for address in addresses):
        raise UnsafeUrlError("URL resolves to a non-public network address")
    return hostname, str(addresses[0]), port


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
            current_url = url

            for _ in range(5):
                hostname, address, port = _validate_url(current_url)
                response = _send_http_request(
                    url=current_url,
                    hostname=hostname,
                    address=address,
                    port=port,
                    timeout=timeout,
                )
                if response.status_code not in {301, 302, 303, 307, 308}:
                    break

                location = response.headers.get("location")
                if not location:
                    break
                current_url = urljoin(current_url, location)
            else:
                status = "TOO_MANY_REDIRECTS"
                results[url] = status
                continue

            status = (
                f"{response.status_code} OK"
                if 200 <= response.status_code < 400
                else f"{response.status_code} {response.reason}"
            )
        except UnsafeUrlError as err:
            status = f"BLOCKED: {err}"
            logger.warning("Blocked unsafe URL %s", _sanitize_url(url))
        except TimeoutError:
            status = "TIMEOUT"
            logger.warning("Request to %s timed out.", _sanitize_url(url))
        except socket.gaierror, ConnectionError, http.client.HTTPException, OSError:
            status = "CONNECTION_ERROR"
            logger.warning("Connection error for %s.", _sanitize_url(url))

        results[url] = status
        logger.debug("Checked: %-40s -> %s", _sanitize_url(url), status)

    logger.info("URL check finished.")
    return results
