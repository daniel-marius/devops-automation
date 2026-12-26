import http.client
import io
import ipaddress
import logging
import socket
import ssl
from collections.abc import Collection
from typing import cast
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
        self.sock.settimeout(self.timeout)


class LimitedHeaderReader:
    def __init__(
        self,
        fp,
        *,
        max_line_size: int,
        max_total_size: int,
        max_header_count: int,
    ) -> None:
        self.fp = fp
        self.max_line_size = max_line_size
        self.max_total_size = max_total_size
        self.max_header_count = max_header_count
        self.total_size = 0
        self.header_count = 0

    def readline(self, size: int = -1) -> bytes:
        read_size = self.max_line_size + 1

        if size >= 0:
            read_size = min(size, read_size)

        line = self.fp.readline(read_size)

        if len(line) > self.max_line_size:
            raise http.client.HTTPException("HTTP response header line too large")

        self.total_size += len(line)

        if self.total_size > self.max_total_size:
            raise http.client.HTTPException("HTTP response headers too large")

        # Count header lines, excluding the status line and
        # the terminating empty line.
        if line not in (b"\r\n", b"\n", b""):
            self.header_count += 1

            if self.header_count > self.max_header_count + 1:
                raise http.client.HTTPException("Too many HTTP response headers")

        return line

    def __getattr__(self, name):
        return getattr(self.fp, name)


class LimitedHTTPResponse(http.client.HTTPResponse):
    MAX_HEADER_COUNT = 50
    MAX_HEADER_LINE_SIZE = 8192
    MAX_TOTAL_HEADER_SIZE = 32768

    def begin(self) -> None:
        original_fp = self.fp

        self.fp = cast(
            io.BufferedReader,
            LimitedHeaderReader(
                original_fp,
                max_line_size=self.MAX_HEADER_LINE_SIZE,
                max_total_size=self.MAX_TOTAL_HEADER_SIZE,
                max_header_count=self.MAX_HEADER_COUNT,
            ),
        )

        try:
            super().begin()
        finally:
            self.fp = original_fp


def _sanitize_url(url: str) -> str:
    try:
        parsed = urlparse(url)
        hostname = parsed.hostname

        if not parsed.scheme or not hostname:
            return "[REDACTED URL]"

        if ":" in hostname and not hostname.startswith("["):
            host = f"[{hostname}]"
        else:
            host = hostname

        if parsed.port is not None:
            host = f"{host}:{parsed.port}"

        sensitive_names = {
            "authorization",
            "credential",
            "passwd",
            "password",
            "secret",
            "signature",
            "token",
            "api_key",
            "apikey",
            "access_token",
            "refresh_token",
            "client_secret",
            "session_id",
        }

        sanitized_params = []
        for name, value in parse_qsl(parsed.query, keep_blank_values=True):
            normalized = name.lower().replace("-", "_")
            is_sensitive = normalized in sensitive_names or any(
                marker in normalized
                for marker in (
                    "auth",
                    "key",
                    "secret",
                    "token",
                    "password",
                    "credential",
                    "signature",
                )
            )
            sanitized_params.append((name, "REDACTED" if is_sensitive else value))

        sanitized = f"{parsed.scheme.lower()}://{host}{parsed.path or ''}"
        if sanitized_params:
            sanitized += f"?{urlencode(sanitized_params)}"

        return sanitized
    except ValueError:
        return "[REDACTED URL]"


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
        context: ssl.SSLContext = ssl.create_default_context()
        connection = PinningHTTPSConnection(
            address=address,
            port=port,
            timeout=timeout,
            context=context,
            server_hostname=hostname,
        )
    else:
        connection = http.client.HTTPConnection(
            host=address,
            port=port,
            timeout=timeout,
        )

    connection.response_class = LimitedHTTPResponse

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
        addresses: list[ipaddress.IPv4Address | ipaddress.IPv6Address] = [
            ipaddress.ip_address(hostname)
        ]
    except ValueError:
        try:
            resolved = socket.getaddrinfo(hostname, port, type=socket.SOCK_STREAM)
        except socket.gaierror as exc:
            raise UnsafeUrlError("Hostname could not be resolved") from exc
        addresses: list[ipaddress.IPv4Address | ipaddress.IPv6Address] = [
            ipaddress.ip_address(str(address[4][0]).split("%", 1)[0])
            for address in resolved
        ]

    # Reject empty DNS results.
    if not addresses:
        raise UnsafeUrlError("Hostname did not resolve to any IP addresses")

    # Validate every resolved IP address.
    for address in addresses:
        # Normalize IPv4-mapped IPv6 addresses.
        if (
            isinstance(address, ipaddress.IPv6Address)
            and address.ipv4_mapped is not None
        ):
            address = address.ipv4_mapped

        if (
            not address.is_global
            or address.is_private
            or address.is_loopback
            or address.is_link_local
            or address.is_multicast
            or address.is_reserved
            or address.is_unspecified
        ):
            raise UnsafeUrlError("URL resolves to a non-public network address")

    # Pin the connection to the validated IP address.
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
            safe_url: str = _sanitize_url(url=url)
            logger.debug("Checking URL: %s", safe_url)
            current_url = url

            for _ in range(5):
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
                if not location:
                    break
                # Reject excessively long redirect URLs.
                if len(location) > 8192:
                    raise UnsafeUrlError("Redirect URL is too long")

                # Reject control characters.
                if any(ord(char) < 32 or ord(char) == 127 for char in location):
                    raise UnsafeUrlError("Invalid redirect URL")

                # Resolve relative redirects against the current URL.
                redirect_url = urljoin(current_url, location)

                # Validate the resulting URL before following the redirect.
                _validate_url(url=redirect_url)

                current_url: str = redirect_url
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
            logger.warning("Blocked unsafe URL %s", _sanitize_url(url=url))

        except TimeoutError:
            status = "TIMEOUT"
            logger.warning("Request to %s timed out.", _sanitize_url(url=url))

        except (
            socket.gaierror,
            ConnectionError,
            http.client.HTTPException,
            OSError,
        ):
            status = "CONNECTION_ERROR"
            logger.warning(
                "Connection error for %s.",
                _sanitize_url(url=url),
            )

        results[url] = status
        logger.debug("Checked: %-40s -> %s", _sanitize_url(url=url), status)

    logger.info("URL check finished.")
    return results
