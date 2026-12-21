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

## Run the pipeline example

Run the configured project command:

```bash
uv run devops-automation
```

The entry point configures `INFO`-level logging, so the pipeline messages appear
in the terminal.

## Run the API

Start the development server from the project root:

```bash
uv run uvicorn devops_automation.api:app --reload
```

The service is available at <http://127.0.0.1:8000>. Useful endpoints:

- `GET /` — service message
- `GET /health` — health status
- `/docs` — interactive API documentation

Stop the server with `Ctrl+C`.

## Exception-handling examples

The `src/devops_automation/exception_handling/` package contains examples for:

- raising and handling custom automation exceptions
- formatting configuration and deployment errors
- temporarily changing the working directory
- logging built-in exceptions and their class hierarchy
- preserving filesystem exceptions after logging them

These modules demonstrate exception-handling patterns and intentionally use
simulated deployment behavior; they do not perform real deployments.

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

## Quality checks

```bash
uv run ruff check .
uv run ty check .
uv run pytest -v
```