import logging
import time

import pytest

from devops_automation.decorators.python_decorators import (
    cache_function_with_expiration,
    cached_result_decorator,
    check_condition_positive,
    convert_to_data_type,
    enforce_type_checking,
    handle_exceptions_decorator,
    log_decorator,
    measure_execution_time,
    measure_memory_usage,
    my_decorator,
    rate_limiter,
    retry_on_failure,
)


def test_cached_result_decorator_returns_cached_value() -> None:
    call_count = 0

    @cached_result_decorator
    def multiply(left: int, right: int) -> int:
        nonlocal call_count
        call_count += 1
        return left * right

    assert multiply(3, 4) == 12
    assert multiply(3, 4) == 12
    assert call_count == 1
    assert multiply.__name__ == "multiply"


def test_cache_function_with_expiration_refreshes_expired_value(monkeypatch) -> None:
    call_count = 0
    now = 100.0

    def fake_time() -> float:
        return now

    monkeypatch.setattr(
        "devops_automation.decorators.python_decorators.time.time",
        fake_time,
    )

    @cache_function_with_expiration(expiration_time_seconds=10)
    def multiply(left: int, right: int) -> int:
        nonlocal call_count
        call_count += 1
        return left * right

    assert multiply(3, 4) == 12
    assert multiply(3, 4) == 12
    assert call_count == 1

    now = 110.0
    assert multiply(3, 4) == 12
    assert call_count == 2
    assert multiply.__name__ == "multiply"


def test_check_condition_positive_decorator_raises_value_error() -> None:
    @check_condition_positive(lambda x: x > 0)
    def square(x):
        return x * x

    assert square(5) == 25

    try:
        square(-3)
    except ValueError as e:
        assert (
            str(e)
            == "Condition failed for function square with args: (-3,), kwargs: {}"
        )
    else:
        assert False, "Expected ValueError was not raised"

    assert square.__name__ == "square"


def test_convert_to_data_type_decorator() -> None:
    @convert_to_data_type(int)
    def add_values(a, b):
        return a + b

    int_result = add_values(3.5, 2.5)
    assert isinstance(int_result, int)

    assert int_result == 6  # 3.5 + 2.5 = 6.0, converted to int is 6
    assert add_values.__name__ == "add_values"


def test_enforce_type_checking_decorator() -> None:
    @enforce_type_checking
    def concatenate_strings(a: str, b: str) -> str:
        return a + b

    assert concatenate_strings(a="Hello, ", b="World!") == "Hello, World!"

    with pytest.raises(TypeError):
        concatenate_strings(a="Hello, ", b=123)  # type: ignore[arg-type]

    assert concatenate_strings.__name__ == "concatenate_strings"


def test_handle_exceptions_decorator_returns_default_and_logs_error(caplog) -> None:
    @handle_exceptions_decorator("Operation failed")
    def divide(left: int, right: int) -> float:
        """Divide one number by another."""
        return left / right

    # caplog is pytest's fixture for capturing log records emitted during the test.
    with caplog.at_level(
        logging.ERROR,
        logger="devops_automation.decorators.python_decorators",
    ):
        result = divide(10, 0)

    assert result == "Operation failed"
    assert divide.__name__ == "divide"
    assert divide.__doc__ == "Divide one number by another."
    # caplog.messages contains the captured log text for assertions.
    assert any(
        "Exception occurred in divide with args: (10, 0), kwargs: {}" in message
        and "division by zero" in message
        for message in caplog.messages
    )


def test_log_decorator_logs_call_result_and_arguments(caplog) -> None:
    @log_decorator
    def multiply(left: int, right: int) -> int:
        return left * right

    # Capture INFO-level messages from this decorator's logger.
    with caplog.at_level(
        logging.INFO,
        logger="devops_automation.decorators.python_decorators",
    ):
        result = multiply(3, right=4)

    assert result == 12
    # Inspect the log messages captured by caplog.
    assert "Calling multiply with args: (3,), kwargs: {'right': 4}" in caplog.messages
    assert "multiply returned: 12" in caplog.messages
    assert multiply.__name__ == "multiply"


def test_measure_execution_time(caplog) -> None:
    @measure_execution_time
    def slow_function() -> str:
        time.sleep(0.1)
        return "done"

    # Capture INFO-level execution-time logging for this test.
    with caplog.at_level(
        logging.INFO,
        logger="devops_automation.decorators.python_decorators",
    ):
        result = slow_function()

    assert result == "done"
    assert any(
        "Execution time of slow_function:" in message for message in caplog.messages
    )
    assert slow_function.__name__ == "slow_function"


def test_measure_memory_usage(caplog) -> None:
    @measure_memory_usage
    def allocate_memory() -> list:
        return [0] * 100000

    # Capture INFO-level memory-usage logging for this test.
    with caplog.at_level(
        logging.INFO,
        logger="devops_automation.decorators.python_decorators",
    ):
        result = allocate_memory()

    assert isinstance(result, list)
    assert any(
        "Memory usage of allocate_memory:" in message for message in caplog.messages
    )
    assert allocate_memory.__name__ == "allocate_memory"


def test_my_decorator_preserves_arguments_return_value_and_metadata() -> None:
    @my_decorator
    def add(left: int, right: int = 0) -> int:
        """Add two numbers."""
        return left + right

    assert add(2, right=3) == 5
    assert add.__name__ == "add"
    assert add.__doc__ == "Add two numbers."


def test_rate_limiter_allows_calls_within_limit() -> None:
    call_count = 0

    @rate_limiter(max_allowed_called=3, reset_period_seconds=10)
    def make_api_call() -> str:
        nonlocal call_count
        call_count += 1
        return "API response"

    assert make_api_call() == "API response"
    assert make_api_call() == "API response"
    assert make_api_call() == "API response"
    assert call_count == 3
    assert make_api_call.__name__ == "make_api_call"


def test_retry_on_failure_retries_then_succeeds(monkeypatch) -> None:
    call_count = 0
    delays = []

    def fake_sleep(delay: float) -> None:
        delays.append(delay)

    # Replace the real sleep call so retries stay fast and the delay is recorded.
    monkeypatch.setattr(
        "devops_automation.decorators.python_decorators.time.sleep",
        fake_sleep,
    )

    @retry_on_failure(max_attempts=3, delay=0.25)
    def sometimes_fails() -> str:
        """Return successfully after two attempts."""
        nonlocal call_count
        call_count += 1
        if call_count < 3:
            raise RuntimeError("temporary failure")
        return "success"

    assert sometimes_fails() == "success"
    assert call_count == 3
    assert delays == [0.25, 0.25]
    assert sometimes_fails.__name__ == "sometimes_fails"
    assert sometimes_fails.__doc__ == "Return successfully after two attempts."


def test_retry_on_failure_raises_after_max_attempts(monkeypatch, caplog) -> None:
    call_count = 0
    delays = []

    def fake_sleep(delay: float) -> None:
        delays.append(delay)

    # Replace the real sleep call so the retry behavior is fast and measurable.
    monkeypatch.setattr(
        "devops_automation.decorators.python_decorators.time.sleep",
        fake_sleep,
    )

    @retry_on_failure(max_attempts=3, delay=0.5)
    def always_fails() -> None:
        nonlocal call_count
        call_count += 1
        raise RuntimeError("permanent failure")

    # Capture WARNING-level retry messages and verify the final logged failure.
    with (
        caplog.at_level(
            logging.WARNING,
            logger="devops_automation.decorators.python_decorators",
        ),
        pytest.raises(RuntimeError, match="permanent failure"),
    ):
        always_fails()

    assert call_count == 3
    assert delays == [0.5, 0.5]
    assert any("Attempt 3/3 failed" in message for message in caplog.messages)
    assert any(
        "All 3 attempts failed for always_fails" in message
        for message in caplog.messages
    )
