import logging
import tempfile
from collections.abc import Iterable
from pathlib import Path

import pytest

ManagedResource = dict[str, str]

ConfigDict = dict[str, int | str]

logger = logging.getLogger(__name__)


@pytest.fixture
def sample_config_dict() -> ConfigDict:
    return {
        "api_url": "https://test.api.example.com",
        "timeout": 30,
        "retries": 3,
    }


@pytest.fixture
def temp_config_file() -> Iterable[Path]:
    with tempfile.NamedTemporaryFile(
        mode="w+t",
        encoding="utf-8",
        suffix=".yaml",
        delete=False,
    ) as temp_file:
        temp_file_path = Path(temp_file.name)
        logger.info(
            f"\n   [FIXTURE SETUP]: temp_config_file created at {temp_file_path}"
        )
        temp_file.write("setting1: value1\nsetting2: value2\n")
    yield temp_file_path
    logger.info(f"\n   [FIXTURE TEARDOWN]: temp_config_file deleting {temp_file_path}")
    if temp_file_path.exists():
        temp_file_path.unlink()


@pytest.fixture(scope="session")
def expensive_resource() -> Iterable[ConfigDict]:
    logger.info("\n  [SESSION FIXTURE]: expensive_resource - creating...")
    yield {"id": "session_resource", "value": 123}
    logger.info("\n  [SESSION FIXTURE]: expensive_resource - deleting...")


@pytest.fixture(scope="session", autouse=True)
def global_setup() -> Iterable[None]:
    logger.info("\n  [SESSION FIXTURE]: global_setup - creating...")
    yield
    logger.info("\n  [SESSION FIXTURE]: global_setup - deleting...")


def test_api_url_is_present(sample_config_dict: ConfigDict) -> None:
    logger.info("  [TEST]: test_api_url_is_present running...")
    assert "api_url" in sample_config_dict
    assert sample_config_dict["api_url"] == "https://test.api.example.com"


def test_expensive_resource_id(expensive_resource: ConfigDict) -> None:
    logger.info("  [TEST] test_expensive_resource_id running...")
    assert expensive_resource["id"] == "session_resource"


def test_expensive_resource_value(expensive_resource: ConfigDict) -> None:
    logger.info("  [TEST] test_expensive_resource_value running...")
    assert expensive_resource["value"] == 123


def test_managed_resource_status(managed_resource: ManagedResource) -> None:
    assert managed_resource["status"] == "lock_acquired"


def test_read_from_temp_file(temp_config_file: Path) -> None:
    logger.info("  [TEST] test_read_from_temp_file running...")
    assert temp_config_file.exists()
    content = temp_config_file.read_text(encoding="utf-8")
    assert "setting1: value1" in content
