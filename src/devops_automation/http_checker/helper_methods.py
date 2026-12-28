"""Helper methods for the HTTP checker."""

import http.client
import re
import socket
import ssl
from ipaddress import IPv4Address, IPv6Address, ip_address
from urllib.parse import parse_qsl, urlencode, urlparse

from devops_automation.exception_handling.exceptions import UnsafeUrlError
from devops_automation.http_checker.helper_classes import (
    LimitedHTTPResponse,
    PinningHTTPSConnection,
)
from devops_automation.http_checker.models import HttpResult

MAX_URL_LENGTH = 8192
MAX_RESPONSE_BODY_SIZE = 1024 * 1024
MIN_TIMEOUT = 1
MAX_TIMEOUT = 300


def create_tls_context() -> ssl.SSLContext:
    """Create an HTTPS context that rejects legacy TLS protocol versions."""

    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.maximum_version = ssl.TLSVersion.TLSv1_3
    context.check_hostname = True
    context.verify_mode = ssl.CERT_REQUIRED
    context.load_default_certs(purpose=ssl.Purpose.SERVER_AUTH)
    return context


def sanitize_terminal_output(value: str) -> str:
    """
    Remove ANSI escape sequences and terminal control characters
    to prevent terminal output manipulation (CWE-150).

    URLs and server-provided status text can contain untrusted terminal
    sequences.  Sanitizing it before Click prints output prevents terminal
    control injection even when the URL sanitizer or server response changes.

    This is defense against terminal escape injection: hidden ANSI sequences
    could otherwise alter displayed text, move the cursor, clear the terminal,
    or trigger terminal-specific behavior.
    Args:
        value: The string to sanitize for terminal output.

    Returns:
        A sanitized string with ANSI escape sequences and non-printable characters removed.


    Examples:
        1. ANSI color codes:
           Input:  "\\x1b[31mERROR\\x1b[0m"
           Output: "ERROR"

        2. Terminal formatting sequences:
           Input:  "\\x1b[1mImportant message\\x1b[0m"
           Output: "Important message"

        3. Cursor manipulation:
           Input:  "Hello\\x1b[2JWorld"
           Output: "HelloWorld"

        4. Newline and carriage return characters:
           Input:  "Hello\\r\\nWorld"
           Output: "HelloWorld"

        5. Null bytes and other non-printable characters:
           Input:  "Hello\\x00World"
           Output: "HelloWorld"

        6. Normal text remains unchanged:
           Input:  "https://example.com - OK"
           Output: "https://example.com - OK"
    """

    new_value: str = re.sub(
        pattern=r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])",
        repl="",
        string=value,
    )
    return "".join(char for char in new_value if char.isprintable())


def sanitize_url(url: str) -> str:
    """
    Format a URL safely for logs and terminal output.

    Credentials and known sensitive query parameter names are removed or
    replaced because URLs are untrusted and may contain secret values.
    Keeping this separate from request validation ensures the network code
    always receives the original URL while human-facing output is redacted.

    Returns:
        str: The sanitized URL, or "[REDACTED URL]" if the URL is invalid.
    """

    try:
        parsed = urlparse(url=url)
        hostname = parsed.hostname

        if not parsed.scheme or not hostname:
            return "[REDACTED URL]"

        if ":" in hostname and not hostname.startswith("["):
            host = f"[{hostname}]"
        else:
            host = hostname

        if parsed.port is not None:
            host = f"{host}:{parsed.port}"

        sensitive_names: set[str] = {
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
        for name, value in parse_qsl(qs=parsed.query, keep_blank_values=True):
            normalized: str = name.lower().replace("-", "_")
            is_sensitive: bool = normalized in sensitive_names or any(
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

        sanitized: str = f"{parsed.scheme.lower()}://{host}{parsed.path or ''}"
        if sanitized_params:
            sanitized += f"?{urlencode(sanitized_params)}"

        return sanitized
    except ValueError:
        return "[REDACTED URL]"


def send_http_request(
    url: str,
    hostname: str,
    address: str,
    port: int,
    timeout: int,
) -> HttpResult:
    """
    Send one HTTP GET request using an already-validated address.

    The hostname is used for the HTTP ``Host`` header and for TLS certificate
    verification, while ``address`` is the socket destination.  Separating
    these values lets DNS resolution happen once as a security check and then
    pins the connection to the returned public IP.  Pydantic's ``HttpResult``
    normalizes status, reason, and headers for the orchestration function.

    Args:
        url: The URL to send the request to.
        hostname: The hostname to use in the Host header.
        address: The IP address of the server.
        port: The port to connect to.
        timeout: The timeout for the request in seconds.

    Returns:
        HttpResult: The result of the HTTP request.
    """

    timeout = validate_timeout(timeout=timeout)

    if not isinstance(url, str) or len(url) > MAX_URL_LENGTH:
        raise UnsafeUrlError("URL is too long")
    if any(ord(char) < 32 or ord(char) == 127 for char in url):
        raise UnsafeUrlError("URL contains invalid control characters")

    try:
        parsed = urlparse(url=url)
        parsed_port = parsed.port
    except ValueError as exc:
        raise UnsafeUrlError("Invalid URL") from exc

    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise UnsafeUrlError("Invalid HTTP URL")
    if parsed.username or parsed.password:
        raise UnsafeUrlError("URLs must not include embedded credentials")
    if parsed_port is not None and not 1 <= parsed_port <= 65535:
        raise UnsafeUrlError("Invalid URL port")
    if parsed_port is not None and port != parsed_port:
        raise UnsafeUrlError("URL and connection ports do not match")

    if (
        not isinstance(hostname, str)
        or not hostname
        or any(
            char.isspace() or ord(char) < 32 or ord(char) == 127 for char in hostname
        )
        or "/" in hostname
        or "\\" in hostname
        or "@" in hostname
    ):
        raise UnsafeUrlError("Invalid request hostname")

    try:
        connection_address = ip_address(address)
    except ValueError as exc:
        raise UnsafeUrlError("Invalid connection address") from exc
    if (
        not connection_address.is_global
        or connection_address.is_private
        or connection_address.is_loopback
        or connection_address.is_link_local
        or connection_address.is_multicast
        or connection_address.is_reserved
        or connection_address.is_unspecified
    ):
        raise UnsafeUrlError("Connection address must be publicly routable")

    if not 1 <= port <= 65535:
        raise UnsafeUrlError("Invalid URL port")

    target: str = parsed.path or "/"
    if parsed.query:
        target = f"{target}?{parsed.query}"

    if len(target) > MAX_URL_LENGTH or any(
        ord(char) < 32 or ord(char) == 127 for char in target
    ):
        raise UnsafeUrlError("Invalid request target")

    # Include a non-default port in the Host header while preserving virtual-host
    # routing for servers that serve many domains.
    host_header: str = hostname
    if (parsed.scheme == "http" and port != 80) or (
        parsed.scheme == "https" and port != 443
    ):
        host_header = f"{hostname}:{port}"

    if parsed.scheme == "https":
        context: ssl.SSLContext = create_tls_context()
        # This pinned connection prevents DNS resolution from changing between
        # validation and socket connection (DNS rebinding).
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

    # Standard HTTPResponse reads all headers before exposing them.  The custom
    # response type limits that untrusted input to bounded header memory.
    connection.response_class = LimitedHTTPResponse

    try:
        connection.request("GET", target, headers={"Host": host_header})
        response = connection.getresponse()
        # Read the response body up to the maximum allowed size to prevent
        # resource exhaustion from overly large responses.
        # CWE-400: Uncontrolled Resource Consumption (Resource Exhaustion)
        body: bytes = response.read(MAX_RESPONSE_BODY_SIZE + 1)
        if len(body) > MAX_RESPONSE_BODY_SIZE:
            raise http.client.HTTPException("HTTP response body too large")
        headers = {name.lower(): value for name, value in response.getheaders()}
        return HttpResult(
            status_code=response.status,
            reason=response.reason,
            headers=headers,
        )
    finally:
        connection.close()


def validate_timeout(timeout: object) -> int:
    """Validate and normalize a request timeout."""

    if isinstance(timeout, bool) or not isinstance(timeout, int):
        raise UnsafeUrlError("Timeout must be an integer")
    if not MIN_TIMEOUT <= timeout <= MAX_TIMEOUT:
        raise UnsafeUrlError(
            f"Timeout must be between {MIN_TIMEOUT} and {MAX_TIMEOUT} seconds"
        )
    return timeout


def validate_url(url: str) -> tuple[str, str, int]:
    """
    Validate URL syntax and resolve only publicly routable destinations.

    This method exists to prevent the checker from becoming an SSRF primitive:
    it rejects unsupported schemes, embedded credentials, invalid ports,
    IPv6 zone identifiers, resolution failures, and private/local IP ranges.
    It validates every resolved address and returns the first address for
    use by a pinned network connection.

    Security facts:
    - Blocking private, loopback, link-local, reserved, multicast, and
      unspecified addresses prevents access to internal services and link-local
      metadata endpoints.
    - Resolving every address and rejecting the result if any address is unsafe
      prevents a hostname from silently selecting an internal DNS answer.
    - Rejecting embedded credentials prevents URL credentials from being
      confused with URL routing and keeps credential-bearing input out of
      request construction and logs.
    - This is application-level protection; production deployments should still
      use network egress controls because DNS and routing behavior can change
      outside this process.

    Raises:
        UnsafeUrlError: If the URL is invalid or resolves to a non-public IP address.
    """

    if not isinstance(url, str):
        raise UnsafeUrlError("URL must be a string")
    if len(url) > MAX_URL_LENGTH:
        raise UnsafeUrlError("URL is too long")
    if any(ord(char) < 32 or ord(char) == 127 for char in url):
        raise UnsafeUrlError("URL contains invalid control characters")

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
        addresses: list[IPv4Address | IPv6Address] = [ip_address(hostname)]
    except ValueError:
        try:
            resolved = socket.getaddrinfo(hostname, port, type=socket.SOCK_STREAM)
        except socket.gaierror as exc:
            raise UnsafeUrlError("Hostname could not be resolved") from exc
        addresses: list[IPv4Address | IPv6Address] = [
            ip_address(str(address[4][0]).split("%", 1)[0]) for address in resolved
        ]

    # Reject empty DNS results.
    if not addresses:
        raise UnsafeUrlError("Hostname did not resolve to any IP addresses")

    # Validate every resolved IP address.
    for address in addresses:
        # Normalize IPv4-mapped IPv6 addresses.
        if isinstance(address, IPv6Address) and address.ipv4_mapped is not None:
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
