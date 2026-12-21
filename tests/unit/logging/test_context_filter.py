import logging

import pytest

from devops_automation.logging.context_filter import ContextFilter


@pytest.fixture
def context_filter() -> ContextFilter:
    return ContextFilter()


def test_filter_adds_ip_and_user_to_log_record(
    context_filter: ContextFilter,
) -> None:
    record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Test message",
        args=(),
        exc_info=None,
    )

    assert context_filter.filter(record) is True
    assert vars(record)["ip"] in ContextFilter.IP_ADDRESSES
    assert vars(record)["user"] in ContextFilter.USERS


def test_filter_replaces_existing_context(
    context_filter: ContextFilter,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "devops_automation.logging.context_filter.choice",
        lambda values: values[0],
    )
    record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Test message",
        args=(),
        exc_info=None,
    )
    record.ip = "existing-ip"
    record.user = "existing-user"

    assert context_filter.filter(record) is True
    assert vars(record)["ip"] == ContextFilter.IP_ADDRESSES[0]
    assert vars(record)["user"] == ContextFilter.USERS[0]
