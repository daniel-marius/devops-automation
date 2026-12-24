import logging
from collections.abc import Iterable

import pytest

ManagedResource = dict[str, str]

logger = logging.getLogger(__name__)


@pytest.fixture
def managed_resource() -> Iterable[ManagedResource]:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    logger.info("  [SHARED FIXTURE]: acquiring resource lock")
    resource = {"status": "lock_acquired"}
    yield resource
    logger.info("  [SHARED FIXTURE]: releasing resource lock")
    resource["status"] = "lock_released"
