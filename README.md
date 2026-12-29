# DevOps Automation

Python project demonstrating a basic DevOps pipeline and a FastAPI
service. The pipeline composes server and Docker-manager steps; these example
methods currently log the actions they represent rather than connecting to
servers or managing real containers. The API provides a status message and a
health-check endpoint.

## Requirements

- Python 3.14 or newer
- [uv](https://docs.astral.sh/uv/)

## Setup

From the project root, install the project and its development dependencies:

```bash
uv sync --locked --all-groups
```

## Run the API

Start the development server from the project root:

```bash
uv run uvicorn devops_automation.api:app --reload
```

The service is available at [http://127.0.0.1:8000](http://127.0.0.1:8000). Useful endpoints:

- `GET /` — service message
- `GET /health` — health status
- `/docs` — interactive API documentation

Stop the server with `Ctrl+C`.

## Run with Docker

Build the image from the project root, then start the container:

```bash
docker build -t devops-automation:latest .
docker run --rm --name python-api -p 127.0.0.1:8000:8000 devops-automation:latest
```

The API is available only on the host loopback interface at
[http://127.0.0.1:8000](http://127.0.0.1:8000). The container uses
`uv.lock` with `uv sync --locked --no-dev` so its Python dependencies are
reproducible and match the lockfile.
Stop the container with `Ctrl+C`.

## Run with Docker Compose

From the project root, build and start the service defined in
`docker-compose.yml`:

```bash
docker compose up --build
```

The API is available at [http://127.0.0.1:8000](http://127.0.0.1:8000).
Stop the service with `Ctrl+C`, then remove the container with:

```bash
docker compose down
```

## HTTP URL checker

The HTTP URL checker accepts one or more URLs and reports the status of each
request. Use `--timeout` for the per-request timeout and `-v` for debug output:

```bash
uv run python -m devops_automation.http_checker.cli \
  https://www.google.com --timeout 10 -v
```

The CLI uses Click to collect positional URLs, validate `--timeout` as an
integer, and enable DEBUG logging with `-v`/`--verbose`. It delegates the
network requests to `check_urls()` and prints each URL's status as a result.
No URLs produces a usage hint and exits successfully.

The checker accepts only HTTP and HTTPS URLs and rejects credentials, private
or link-local addresses, and redirects to unsafe destinations. Redirects are
followed only after validating each subsequent destination. Log and terminal
output redacts URL credentials and common sensitive query parameters such as
`token`, `password`, and `api_key`.

### HTTP checker implementation

The checker is split into small units so security policy, network transport,
response parsing, and CLI presentation can be tested independently:

- `check_urls()` is the batch orchestrator. It validates each URL, follows at
  most five redirects, converts known network failures into stable status
  strings, and continues checking later URLs in the collection.
- `validate_url()` enforces the SSRF (server-side request forgery) policy.
  It allows only HTTP/HTTPS, rejects embedded credentials and invalid ports,
  resolves hostnames, rejects private/reserved/loopback/link-local/multicast
  addresses, and returns the hostname plus resolved address used for pinning.
- `send_http_request()` performs the actual GET request. It keeps the
  hostname separately from the resolved IP address so virtual-host routing,
  Host headers, and HTTPS certificate verification use the domain while the
  socket connects to the validated address.
- `PinningHTTPSConnection` and `LimitedHTTPResponse` provide transport
  protections. The HTTPS connection uses the pinned IP while verifying the
  original hostname, and the limited response reader caps header line size,
  total header size, and header count.
- `sanitize_url()` removes credentials and values from sensitive query
  parameters before URLs are written to logs or the terminal.
- `HttpResult` is a frozen Pydantic model that normalizes status code, reason,
  and headers for the rest of the checker.

Together these boundaries address multiple classes of risk:

- **SSRF:** Public-address validation and redirect revalidation prevent the
  checker from acting as a proxy to internal services or link-local metadata.
- **DNS rebinding:** HTTPS connections are pinned to the address selected after
  validation while TLS still verifies the original domain name.
- **TLS hardening:** HTTPS contexts require TLS 1.2 or TLS 1.3, certificate
  verification, and hostname verification.
- **Credential disclosure:** URL credentials and common sensitive query values
  are removed before logging or terminal display.
- **CWE-150 terminal escape injection:** ANSI and control characters are
  stripped before
  URL-derived values or server status text are printed.
- **CWE-400 denial of service:** Header line size, total size, header count,
  and response body size are capped. Response bodies are limited to 1 MiB,
  preventing oversized responses from consuming unbounded memory.
- **CWE-20 improper input validation:** URL length and control characters,
  hostname syntax, ports, resolved addresses, and timeout values are validated
  at the CLI and network boundaries. The timeout range is 1–300 seconds.
- **Redirect abuse:** Redirect chains are bounded and every destination is
  resolved and validated before the next request.

These checks are application-layer mitigations, not a complete network security
boundary. Production systems should also restrict outbound traffic with firewall
rules or proxies, isolate the checker process, and use authenticated monitoring
for allowed destinations.

The HTTP checker includes unit tests for the CLI, orchestration logic, URL and
timeout helpers, HTTP transport, bounded header parsing, pinned HTTPS connection,
and Pydantic result model:

```bash
uv run pytest -v tests/unit/http_checker
```

An example redirect flow is:

1. Validate the original URL and resolve its public IP addresses.
2. Connect to the first resolved address and send the request.
3. If the response is redirecting, validate the `Location` header and resolve
   the resulting absolute URL.
4. Repeat from validation until a non-redirect response or the redirect limit
   is reached.

Run only the HTTP checker tests with:

```bash
uv run pytest -v tests/unit/http_checker
```

The checker is also registered as a direct project command:

```bash
uv run check-urls https://www.google.com --timeout 10 -v
```

## DNS analyzer

The `devops_automation.dns_analyzer.models.Domain` Pydantic model validates and
normalizes a DNS domain name. It strips surrounding whitespace, lowercases the
name, removes a single trailing root dot for storage, and validates label syntax
and length. Invalid values raise Pydantic `ValidationError`.

`Domain` also exposes computed properties:

- `labels` — domain labels with the trailing dot removed
- `tld` — the final label
- `is_fqdn` — `True` when the name contains at least two labels

```python
from devops_automation.dns_analyzer.models import Domain

domain = Domain(name="  API.Example.COM.  ")

assert domain.name == "api.example.com"
assert domain.labels == ["api", "example", "com"]
assert domain.tld == "com"
assert domain.is_fqdn is True
```

The analyzer demonstrates concurrent DNS resolution and CSV reporting:

- `DnsResolver.resolve_dns()` calls `socket.getaddrinfo()`, deduplicates and
  sorts returned IPv4 addresses, measures elapsed milliseconds, and returns a
  `DnsResolverResponse`
- `DnsAnalyzer.analyze_dns()` uses a thread pool to resolve domains in parallel
  and writes a timestamped CSV report
- `DataPipeline` connects the analyzer and resolver through protocol interfaces

Run the default domain list from the project root:

```bash
uv run python -m devops_automation.dns_analyzer.main
```

The report is written in UTF-8 with a BOM and includes `domain_name`, `status`,
`time_ms`, and `ipv4_addresses` columns. Each report filename follows
`dns_report_YYYYMMDD_HHMMSS.csv`.

## Environment-variable examples

The `devops_automation.interaction_with_os.environment_vars` example reads
`MY_CUSTOM_VAR`, changes it for the current process, runs a child Python
process, and restores the original value.

The project includes a local `.env` template as the convention for this example:

```dotenv
MY_CUSTOM_VAR=python-devops-automation
```

Tell `uv` which environment file to use and run the script:

```bash
export UV_ENV_FILE=.env
uv run python -m devops_automation.interaction_with_os.environment_vars
```

`UV_ENV_FILE` is read by `uv`; it does not import variables into an existing
Python process. Using `uv run` applies `.env` to the command and child
processes. If the variable is already exported in your shell, `.env` can also
be loaded with `uv` without the export:

```bash
uv run --env-file .env python -m devops_automation.interaction_with_os.environment_vars
```

Both forms are demonstrations; keep real credentials outside version control.
Copy `.env.example` to `.env` and add local secrets only to `.env`.

## Interaction-with-OS security fixes

The filesystem and process examples include several application-level
protections for untrusted paths and process identifiers:

- **CWE-59 improper link resolution:** Directory traversal skips symbolic
  links. Cleanup and largest-file analysis reject or ignore links instead of
  following them outside an allowed root.
- **CWE-367 time-of-check/time-of-use races:** File removal, old-file cleanup,
  renaming, and secure file removal use `dir_fd`, `O_NOFOLLOW`, and inode checks
  where supported. This keeps checks and operations tied to opened directories
  and reduces symlink substitution races.
- **Allowed-root confinement:** Renaming and secure file removal validate that
  source and destination paths remain below an explicit allowed root.
- **Input validation:** TCP ports must be in the range 1–65535, process IDs
  must be positive, cleanup age must be a positive integer, copy destinations
  cannot be the allowed root.
- **Process safety:** The TCP-port helper runs `lsof` with fixed arguments,
  starts in simulation mode by default, waits for a bounded graceful timeout,
  and only escalates to `SIGKILL` when `--force` is explicitly selected.
- **Filesystem error bounds:** Missing roots, disappearing entries,
  inaccessible files, and unsupported file types are handled or skipped instead
  of allowing one bad entry to stop the remaining scan.

These controls reduce filesystem and process-management risks, but are not a
substitute for OS permissions, trusted service isolation, or network
egress restrictions. Run the interaction-with-OS unit tests with:

```bash
uv run pytest -v tests/unit/interaction_with_os
```

Old-file cleanup rejects `..` and symbolic links in every component of its
root path. Its directory descriptors reduce path-substitution races, but
untrusted users must not be able to move the root or scanned directories or
replace their entries during cleanup. In particular, a file can be replaced
between its final identity check and unlink.

### Secure directory operations

`SecureDirectories` manages files below an existing, trusted root on POSIX
systems. This example assumes `reports` does not exist and `old.txt` is an
existing regular file in the root. The context manager closes its descriptor:

```python
from pathlib import Path

from devops_automation.interaction_with_os.filesystem.os_directories import (
    SecureDirectories,
)

with SecureDirectories(Path("/srv/app-data")) as directories:
    directories.secure_mkdir("reports")
    directories.traverse("reports")
    directories.secure_remove("old.txt")
```

The root defaults to the current working directory. Paths may be relative to
the root or absolute paths inside it; parent (`..`) components are rejected.
Operations open directories relative to file descriptors without following
symbolic links. Traversal logs entries and skips symbolic links and special
files. New directories request mode `0o700`, subject to the process umask.

The root path is resolved when the manager is created, so its path and
ancestors must be trusted. Untrusted users must not be able to move the root
or its directories while operations run. File removal checks the entry type
before unlinking, but another process can replace the entry between those
steps. Removing a file unlinks it; it does not securely erase its contents.
Use filesystem permissions and isolation to enforce these requirements.

Run the focused tests with:

```bash
uv run pytest -v tests/unit/interaction_with_os/test_os_directories.py
```

## Find or free a TCP port

The `devops_automation.interaction_with_os.subprocesses` example uses `lsof` to
find processes listening on a TCP port. It requires `lsof` to be installed and
available on `PATH`.

Run it from the project root with a port number. By default, it only reports
the listener processes and does not send signals:

```bash
uv run python -m devops_automation.interaction_with_os.subprocesses 8000
```

To request graceful termination, pass `--yes`. Add `--force` to escalate to
`SIGKILL` for processes that remain after the five-second graceful shutdown
timeout:

```bash
uv run python -m devops_automation.interaction_with_os.subprocesses 8000 --yes
uv run python -m devops_automation.interaction_with_os.subprocesses 8000 --yes --force
```

Terminating a listener can interrupt a running service. Review the reported
processes and ensure you are authorized to stop them before using `--yes`.
The subprocess behavior is covered by unit tests:

```bash
uv run pytest -v tests/unit/interaction_with_os/test_subprocesses.py
```

## Exception-handling examples

The `src/devops_automation/exception_handling/` package contains examples for:

- raising and handling custom automation exceptions
- formatting configuration and deployment errors
- temporarily changing the working directory
- logging built-in exceptions and their class hierarchy
- preserving filesystem exceptions after logging them

These modules demonstrate exception-handling patterns and intentionally use
simulated deployment behavior; they do not perform real deployments.

## Working with CSV, JSON, and YAML files

The `devops_automation.working_with_files` package demonstrates two approaches
for reading and writing files containing Pydantic `Server` models. Both
approaches validate file extensions and use the same model for parsed records.

### ABC-based file classes

The classes in `working_with_files/abc/` extend
`FileReadWrite[ParsedT, WritableT]`. A format-specific subclass implements
`file_extension`, `parse()`, and `serialize()`. The abstract base provides
shared UTF-8 `read()` and `write()` methods, including extension validation.
For example, `ServerCsvFile`, `ServerJsonFile`, and `ServerYamlFile` can read
validated `Server` records and write them back in their respective formats.

This approach is useful when implementations share behavior and should be
required to provide a common set of methods. The trade-off is inheritance:
subclasses are coupled to the base class and its shared I/O behavior.

Run the ABC-based CSV-to-YAML example from the project root:

```bash
uv run python -m devops_automation.working_with_files.abc.main
```

It reads the packaged `servers.csv` sample and writes `servers_abc.yaml`
alongside it.

### Protocol-based data pipeline

The classes in `working_with_files/protocols/` split processing into four
stages: a reader loads raw text, a parser validates it into `Server` models, a
serializer converts those models to an output format, and a writer saves the
result. `DataPipeline` coordinates these stages, and `Container` registers and
resolves their providers.

The example converts the packaged CSV sample to YAML. Run it from the project
root:

```bash
uv run python -m devops_automation.working_with_files.protocols.main
```

The output is written to `servers.yaml` in the same directory.

Protocols allow implementations to satisfy an interface without inheriting
from a shared base. This makes stages easier to replace, compose, and fake in
tests, and supports conversions between formats. The trade-offs are that
protocols do not provide shared implementation or enforce conformance at
runtime; the pipeline also requires more stage classes and container wiring.
Use the ABC approach when shared file behavior and runtime abstract-class
enforcement are the priority. Use protocols when independent, interchangeable
pipeline stages are more important.

## RFC 5424 syslog logging

The `devops_automation.logging.syslog_rfc.SysLogHandler5424` handler formats
records as RFC 5424 syslog messages, including optional application name,
message ID, and structured data. It uses Python's standard syslog transport
(UDP by default) and defaults to `localhost:514`; configure the destination to
match your syslog service:

```python
import logging

from devops_automation.logging.syslog_rfc import SysLogHandler5424

logger = logging.getLogger("my-service")
logger.setLevel(logging.INFO)
handler = SysLogHandler5424(
    address=("localhost", 514),
    appname="my-service",
    msgid="startup",
)
logger.addHandler(handler)

logger.info(
    "Service started",
    extra={"structured_data": {"example@32473": {"version": "1.0"}}},
)

logger.removeHandler(handler)
handler.close()
```

The handler adds the syslog priority and RFC 5424 header, escapes reserved
characters in structured-data parameter values, and omits the legacy NUL
terminator.

## Function testing and mocking examples

The `devops_automation.functions.functions` module contains small, isolated
examples for text processing, URL status lookup, filesystem checks, subprocess
execution, and HTTP requests. The unit tests demonstrate pytest assertions,
fixtures, parametrization, markers, and several mocking approaches.

The `pytest-mock` plugin provides `MockerFixture`, which creates mocks and
cleans up their patches after each test. Advanced examples use:

- ordered `side_effect` values for successive calls
- URL-keyed fake responses for multi-request functions
- `CalledProcessError` and `RequestException` error simulation
- `MagicMock` for context-manager protocols such as `open()`
- call counts and `call_args_list` for verifying invocation order

For example, a mocked HTTP lookup can provide one response for each URL:

```python
def fake_get(url: str) -> MagicMock:
    return fake_responses[url]


mocker.patch(
    "devops_automation.functions.functions.requests.get",
    side_effect=fake_get,
)
```

Use `MagicMock` rather than `Mock` when code relies on context-manager methods
such as `__enter__` and `__exit__`; a basic `Mock` does not provide those
special methods.

Run the function testing examples:

```bash
uv run pytest -v tests/unit/functions
```

Run a focused mocking subset:

```bash
uv run pytest -v tests/unit/functions/test_mocking_fundamentals.py
uv run pytest -v tests/unit/functions/test_mocking_advanced.py
```

## Regular-expression examples

The `devops_automation.regex.regex` module demonstrates common Python
`re` operations, including:

- search and match behavior
- metacharacters, character classes, anchors, and quantifiers
- greedy and non-greedy matching
- numbered and named capturing groups
- non-capturing groups and back-references
- `findall()`, `finditer()`, `split()`, and `sub()`

The examples use the standard logging module instead of writing directly to
standard output. Configure logging before calling a demonstration function:

```python
import logging

from devops_automation.regex.regex import capturing_groups

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
capturing_groups()
```

The module's example functions are educational and do not perform file or
network I/O. Unit tests verify representative logged results in
`tests/unit/regex/test_regex.py`:

```bash
uv run pytest -v tests/unit/regex/test_regex.py
```

## Quality checks

The GitHub Actions workflow runs CodeQL first, followed by a Trivy scan of
`uv.lock` (including development dependencies), lint, formatting, and type
checks, then the test suite. On pushes to `main`, it builds and scans the
Docker image before pushing it. It also runs on pushes to other branches,
pull requests targeting `main`, and manual dispatches.

Python setup and dependency installation are shared by a reusable workflow in
`.github/workflows/python-check.yml`. The main
`.github/workflows/workflow-ci.yml` calls this workflow for lint, formatting,
type checking, and tests. Each check receives its command and optional Python
version from the caller, keeping the jobs consistent while allowing them to
remain separate CI steps.

Run the local quality checks with Make:

```bash
make quality
```

Run individual checks with `make lint`, `make format-check`, `make type`, or
`make test`. Use `make fix` to apply lint and formatting fixes.
