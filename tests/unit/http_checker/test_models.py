from typing import Any, cast

import pytest
from pydantic import ValidationError

from devops_automation.http_checker.models import HttpResult


def test_http_result_normalizes_values() -> None:
    result = HttpResult(status_code=200, reason="OK", headers={"X-Test": "value"})

    assert result.status_code == 200
    assert result.reason == "OK"
    assert result.headers == {"X-Test": "value"}


def test_http_result_is_frozen() -> None:
    result = HttpResult(status_code=200, reason="OK", headers={})
    mutable_result = cast(Any, result)

    with pytest.raises(ValidationError):
        mutable_result.status_code = 500


def test_http_result_rejects_missing_fields() -> None:
    with pytest.raises(ValidationError):
        HttpResult.model_validate({"status_code": 200})
