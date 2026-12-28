"""Helper classes for the HTTP checker."""

import http.client
import io
import socket
import ssl
from typing import cast


class PinningHTTPSConnection(http.client.HTTPSConnection):
    """
    Open TLS to a validated IP while verifying the original hostname.

    Normal HTTPSConnection stores a hostname and resolves it immediately before
    connecting.  This subclass receives an already-validated IP address and
    separately retains the original server hostname.  That split prevents DNS
    rebinding from changing the destination after ``validate_url`` and lets
    OpenSSL verify the certificate for the public domain name rather than the
    numeric address.

    Security facts:
    - Pinning reduces time-of-check/time-of-use DNS rebinding for HTTPS.
    - TLS certificate validation protects confidentiality and authenticity;
      it does not make an otherwise unsafe destination public or safe.
    - HTTP does not use this TLS connection, so production HTTP allowlisting
      must rely on URL validation, pinning, and network egress controls.
    """

    def __init__(
        self,
        address: str,
        port: int,
        timeout: int,
        context: ssl.SSLContext,
        server_hostname: str,
    ) -> None:
        """
        Initialize the pinned HTTPS connection.

        Args:
            address: The IP address of the server to connect to.
            port: The port to connect to.
            timeout: The connection timeout in seconds.
            context: The SSL context to use for the connection.
            server_hostname: The server hostname for SSL verification.
        """

        super().__init__(
            address,
            port=port,
            timeout=timeout,
            context=context,
        )
        self.server_hostname = server_hostname
        self.ssl_context = context

    def connect(self) -> None:
        """
        Establish the HTTPS connection to the pinned IP address.
        """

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
    """
    Wrap an HTTP response file object and bound untrusted header input.

    Server-supplied headers can contain enormous lines or many fields.  This
    reader enforces per-line, total-size, and field-count limits before
    http.client parses the response, preventing one bad server from using
    unbounded memory or CPU in the header parser.

    Security facts:
    - Bounding input is defense against memory exhaustion and parser-amplification
      denial-of-service responses.
    - It also limits data that could be reflected into redirects or terminal
      output, although normal output sanitization is still required.
    """

    def __init__(
        self,
        fp,
        *,
        max_line_size: int,
        max_total_size: int,
        max_header_count: int,
    ) -> None:
        """
        Initialize the limited header reader.

        Args:
            fp: The file-like object to read from.
            max_line_size: The maximum allowed size of a single header line.
            max_total_size: The maximum allowed total size of all headers.
            max_header_count: The maximum allowed number of headers.
        """

        self.fp = fp
        self.max_line_size = max_line_size
        self.max_total_size = max_total_size
        self.max_header_count = max_header_count
        self.total_size = 0
        self.header_count = 0

    def readline(self, size: int = -1) -> bytes:
        """
        Read a line from the HTTP response headers, enforcing size limits.

        Args:
            size: The maximum number of bytes to read. Defaults to -1 (no limit).

        Returns:
            bytes: The line read from the headers.

        Raises:
            http.client.HTTPException: If the line exceeds the maximum allowed size,
                                       the total headers exceed the maximum allowed size,
                                       or the number of headers exceeds the maximum allowed count.
        """

        read_size: int = self.max_line_size + 1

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
    """
    HTTPResponse variant that applies bounded header parsing.

    It temporarily installs ``LimitedHeaderReader`` around the socket stream
    during ``begin()``.  That hook runs before Python has converted server
    headers into the response object, while preserving the original stream for
    normal response-body behavior after parsing.
    """

    MAX_HEADER_COUNT = 50
    MAX_HEADER_LINE_SIZE = 8192
    MAX_TOTAL_HEADER_SIZE = 32768

    def begin(self) -> None:
        """
        Begin reading the HTTP response, using a limited header reader to enforce header limits.
        """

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
