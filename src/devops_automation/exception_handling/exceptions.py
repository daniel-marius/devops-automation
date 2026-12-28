"""Custom exceptions and example functions for automation scripts."""

import logging
from typing import NoReturn

logger = logging.getLogger(__name__)


class AutomationError(Exception):
    """Base for all automation script errors."""


class APICallError(AutomationError):
    """Error during an external API call."""


class ConfigValueError(ValueError):
    """Raised when a config value is invalid."""

    def __init__(
        self,
        key_name,
        invalid_value,
        message="Invalid configuration value.",
    ) -> None:
        self.key_name = key_name
        self.invalid_value = invalid_value
        full_message = f"{message} for key '{key_name}': received '{invalid_value}'"
        super().__init__(full_message)


class DeploymentError(Exception):
    """Raised when a deployment fails."""


class FileProcessingError(AutomationError):
    """Error during file processing stage."""


class InvalidEnvironmentError(DeploymentError):
    """Raised when an invalid environment is specified for deployment."""

    def __init__(self, environment_name: str, allowed_environments: list[str]) -> None:
        self.environment_name = environment_name
        self.allowed_environments = allowed_environments
        full_message = f"Invalid environment specified: '{environment_name}'. Allowed environments are: {allowed_environments}"
        super().__init__(full_message)


class PackageInstallationError(DeploymentError):
    """Raised when a package installation fails."""

    def __init__(self, package_name: str, host_name: str) -> None:
        self.package_name = package_name
        self.host_name = host_name
        full_message = (
            f"Failed to install package '{package_name}' on host '{host_name}'"
        )
        super().__init__(full_message)


class RateLimitExceededError(Exception):
    """Raised when a decorated function exceeds its configured call limit."""


class UnsafeUrlError(ValueError):
    """Raised when a URL is malformed or targets a non-public destination."""


def deploy_application(environment: str, package_name: str) -> None:
    """Deploy an application to the specified environment with the given package."""

    allowed_environments: list[str] = ["staging", "production"]
    if environment not in allowed_environments:
        raise InvalidEnvironmentError(environment, allowed_environments)

    if environment == "production" and package_name == "critical-lib":
        raise PackageInstallationError(
            package_name=package_name,
            host_name=f"server-{environment}",
        )

    logger.info(f"Deployment to {environment} with package {package_name} succeeded.")

    # This section demonstrates handling a failure inside an example deployment.
    try:
        success = False
        if not success:
            raise PackageInstallationError(package_name, "host1.example.com")
    except PackageInstallationError as e:
        logger.error("Deployment failed: %s", e)


def process_file(filepath: str) -> NoReturn:
    """Process a file at the given filepath, raising an error if processing fails."""

    raise FileProcessingError(f"Failed to process file at path {filepath}:")


def config_value_error_example() -> None:
    """Example function demonstrating handling of a configuration value error."""

    try:
        config_value = "invalid_value"
        raise ConfigValueError("example_key", config_value)
    except ConfigValueError as e:
        logger.error("Caught a configuration error %s: %s", e.key_name, e.invalid_value)


def process_not_found() -> None:
    """Demonstrate handling of a file not found scenario."""

    try:
        process_file("nonexistent.csv")
    except FileProcessingError as e:
        logger.error("File error %s ", e)
    except AutomationError:
        logger.error("Other automation error occurred.")
