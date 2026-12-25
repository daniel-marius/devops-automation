# syntax=docker/dockerfile:1

# Use a minimal Python 3.15 base image.
FROM python:3.15-slim

# Apply available Debian security updates.
RUN apt-get update \
    && apt-get upgrade -y \
    && rm -rf /var/lib/apt/lists/*

# Upgrade vulnerable packages included in the base Python installation.
RUN python -m pip install --no-cache-dir --upgrade \
    "msgpack>=1.2.3" \
    "setuptools>=78.1.1" \
    "urllib3>=2.8.0"

# Set the application working directory.
WORKDIR /app

# Prevent Python from writing .pyc files.
ENV PYTHONDONTWRITEBYTECODE=1
# Send Python output directly to the container logs.
ENV PYTHONUNBUFFERED=1
# Compile installed packages to bytecode during sync.
ENV UV_COMPILE_BYTECODE=1
# Copy packages instead of linking across filesystems.
ENV UV_LINK_MODE=copy

# Create a non-root application user.
RUN useradd --create-home appuser
# Allow the application user to create files in /app.
RUN chown appuser:appuser /app

# Copy project metadata required for package installation.
COPY --chown=appuser:appuser pyproject.toml uv.lock README.md ./
# Copy the application source code.
COPY --chown=appuser:appuser src ./src

# Run subsequent build steps and the application without root privileges.
USER appuser

# Install only locked production dependencies.
RUN --mount=from=ghcr.io/astral-sh/uv:0.14.0,source=/uv,target=/usr/local/bin/uv \
    uv sync --locked --no-dev \
    && uv cache clean

# Make the virtual environment's commands available.
ENV PATH="/app/.venv/bin:$PATH"

# Document the port used by the API.
EXPOSE 8000

# Start the API server on all interfaces.
CMD ["uvicorn", "devops_automation.api:app", "--host", "0.0.0.0", "--port", "8000"]