import builtins
import logging

import pytest

from devops_automation.exception_handling.built_in_exceptions import (
    file_not_found_error,
    show_tree,
)
from devops_automation.exception_handling.exceptions import (
    APICallError,
    AutomationError,
    ConfigValueError,
    DeploymentError,
    FileProcessingError,
    InvalidEnvironmentError,
    PackageInstallationError,
    deploy_application,
    process_file,
    process_not_found,
)


def test_exception_hierarchy_and_custom_exception_messages() -> None:
    assert issubclass(APICallError, AutomationError)
    assert issubclass(FileProcessingError, AutomationError)
    assert issubclass(InvalidEnvironmentError, DeploymentError)
    assert issubclass(PackageInstallationError, DeploymentError)

    config_error = ConfigValueError("port", "invalid", "Config is invalid")
    assert config_error.key_name == "port"
    assert config_error.invalid_value == "invalid"
    assert str(config_error) == "Config is invalid for key 'port': received 'invalid'"

    invalid_environment = InvalidEnvironmentError(
        "development", ["staging", "production"]
    )
    assert invalid_environment.environment_name == "development"
    assert invalid_environment.allowed_environments == ["staging", "production"]
    assert str(invalid_environment) == (
        "Invalid environment specified: 'development'. "
        "Allowed environments are: ['staging', 'production']"
    )

    package_error = PackageInstallationError("critical-lib", "server-production")
    assert package_error.package_name == "critical-lib"
    assert package_error.host_name == "server-production"
    assert str(package_error) == (
        "Failed to install package 'critical-lib' on host 'server-production'"
    )


def test_file_not_found_error_logs_and_reraises(tmp_path, caplog) -> None:
    missing_file = tmp_path / "missing.txt"

    with (
        caplog.at_level(
            logging.ERROR,
            logger="devops_automation.exception_handling.built_in_exceptions",
        ),
        pytest.raises(FileNotFoundError),
    ):
        file_not_found_error(str(missing_file))

    assert f"File not found: {missing_file}" in caplog.messages


def test_file_not_found_error_handles_permission_error(monkeypatch, caplog) -> None:
    # Force the built-in open call to fail consistently across platforms.
    def raise_permission_error(_path: str, _mode: str) -> None:
        raise PermissionError

    monkeypatch.setattr(builtins, "open", raise_permission_error)

    with (
        caplog.at_level(
            logging.ERROR,
            logger="devops_automation.exception_handling.built_in_exceptions",
        ),
        pytest.raises(PermissionError),
    ):
        file_not_found_error("protected.txt")

    assert "Permission denied: protected.txt" in caplog.messages


def test_file_not_found_error_handles_other_os_error(monkeypatch, caplog) -> None:
    # Use a deterministic I/O failure instead of relying on a real device.
    def raise_os_error(_path: str, _mode: str) -> None:
        raise OSError("device unavailable")

    monkeypatch.setattr(builtins, "open", raise_os_error)

    with (
        caplog.at_level(
            logging.ERROR,
            logger="devops_automation.exception_handling.built_in_exceptions",
        ),
        pytest.raises(OSError, match="device unavailable"),
    ):
        file_not_found_error("device.txt")

    assert (
        "OS error occurred while accessing device.txt: device unavailable"
        in caplog.messages
    )


def test_show_tree_logs_builtin_exception_names(caplog) -> None:
    with caplog.at_level(
        logging.INFO,
        logger="devops_automation.exception_handling.built_in_exceptions",
    ):
        # A depth of zero lists direct subclasses of Exception.
        show_tree(Exception, max_depth=0)

    assert "ArithmeticError" in caplog.messages


def test_deploy_application_rejects_invalid_environment() -> None:
    with pytest.raises(
        InvalidEnvironmentError,
        match="Invalid environment specified",
    ):
        deploy_application("development", "sample-lib")


def test_deploy_application_rejects_critical_package_in_production() -> None:
    with pytest.raises(
        PackageInstallationError,
        match="Failed to install package 'critical-lib'",
    ) as exc_info:
        deploy_application("production", "critical-lib")

    assert exc_info.value.host_name == "server-production"


def test_deploy_application_successful_environment_logs(caplog) -> None:
    with caplog.at_level(
        logging.INFO,
        logger="devops_automation.exception_handling.exceptions",
    ):
        deploy_application("staging", "sample-lib")

    assert "Deployment to staging with package sample-lib succeeded." in caplog.messages
    assert any(
        "Deployment failed:" in message
        and "Failed to install package 'sample-lib'" in message
        for message in caplog.messages
    )


def test_process_file_raises_file_processing_error() -> None:
    with pytest.raises(
        FileProcessingError,
        match="Failed to process file at path nonexistent.csv:",
    ):
        process_file("nonexistent.csv")


def test_process_not_found_logs_file_error(caplog) -> None:
    with caplog.at_level(
        logging.ERROR,
        logger="devops_automation.exception_handling.exceptions",
    ):
        process_not_found()

    assert any(
        "File error" in message
        and "Failed to process file at path nonexistent.csv:" in message
        for message in caplog.messages
    )
