"""Python decorators for DevOps automation."""

import inspect
import logging
import time
import tracemalloc
from collections.abc import Callable
from functools import wraps
from typing import Any

from devops_automation.exception_handling.exceptions import RateLimitExceededError

logger = logging.getLogger(__name__)

Decorator = Callable[[Callable[..., Any]], Callable[..., Any]]


def _callable_name(func: Callable[..., Any]) -> str:
    """Get the name of a callable, falling back to its type name if unavailable."""

    name = getattr(func, "__name__", None)
    return name if isinstance(name, str) else type(func).__name__


def cache_function_with_expiration(expiration_time_seconds: float) -> Decorator:
    """Cache function results until the configured expiration time."""

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        """Decorator to cache function results with expiration."""
        cache = {}

        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            """Wrapper function for caching with expiration."""
            current_time = time.time()
            cache_key = (*args, tuple(sorted(kwargs.items())))

            # Check if the result is cached and not expired
            if cache_key in cache:
                cached_value, cached_timestamp = cache[cache_key]
                if current_time - cached_timestamp < expiration_time_seconds:
                    logger.info(
                        "Returning cached result for %s with args: %s, kwargs: %s",
                        _callable_name(func),
                        args,
                        kwargs,
                    )
                    return cached_value

            # Call the original function and cache the result
            result = func(*args, **kwargs)
            cache[cache_key] = (result, current_time)
            return result

        return wrapper

    return decorator


def cached_result_decorator(func: Callable[..., Any]) -> Callable[..., Any]:
    """Decorator to cache function results without an expiration time."""
    cache = {}

    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        """Wrapper function for caching without expiration."""
        cache_key = (args, tuple(sorted(kwargs.items())))
        if cache_key in cache:
            logger.info(
                "Returning cached result for %s with args: %s, kwargs: %s",
                _callable_name(func),
                args,
                kwargs,
            )
            return cache[cache_key]
        result = func(*args, **kwargs)
        cache[cache_key] = result
        return result

    return wrapper


def check_condition_positive(value: Callable[..., bool]) -> Decorator:
    """Run a function only when the supplied condition is true."""

    def argument_validator_decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        """Decorator to validate function arguments based on a condition."""

        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            """Wrapper function to enforce the condition on function arguments."""
            if value(*args, **kwargs):
                return func(*args, **kwargs)
            else:
                raise ValueError(
                    f"Condition failed for function {_callable_name(func)} with args: {args}, kwargs: {kwargs}"
                )

        return wrapper

    return argument_validator_decorator


def convert_to_data_type(target_type: Callable[[Any], Any]) -> Decorator:
    """Convert a decorated function's return value to the target type."""

    def type_converter_decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        """Decorator to convert the return value of a function to the target type."""

        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            """Wrapper function to convert the return value to the target type."""
            result = func(*args, **kwargs)
            return target_type(result)

        return wrapper

    return type_converter_decorator


def enforce_type_checking(func: Callable[..., Any]) -> Callable[..., Any]:
    """Decorator to validate argument types against the function signature annotations."""

    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        """Wrapper function to enforce type checking on function arguments."""
        function_signature = inspect.signature(func)
        function_parameters = function_signature.parameters

        for i, arg_value in enumerate(args):
            param_name = list(function_parameters.keys())[i]
            param_type = function_parameters[param_name].annotation
            if (
                not isinstance(arg_value, param_type)
                and param_type is not inspect.Parameter.empty
            ):
                raise TypeError(
                    f"Argument '{param_name}' must be of type {param_type.__name__}, "
                    f"but got {type(arg_value).__name__}."
                )

        for param_name, arg_value in kwargs.items():
            param_type = function_parameters[param_name].annotation
            if (
                not isinstance(arg_value, param_type)
                and param_type is not inspect.Parameter.empty
            ):
                raise TypeError(
                    f"Argument '{param_name}' must be of type {param_type.__name__}, "
                    f"but got {type(arg_value).__name__}."
                )

        return func(*args, **kwargs)

    return wrapper


def handle_exceptions_decorator(default_response_msg: str) -> Decorator:
    """Decorator to return a fallback message when the decorated function raises."""

    def exception_handler(func: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            """Wrapper function to handle exceptions and return a fallback message."""
            try:
                return func(*args, **kwargs)
            except Exception as err:  # noqa: BLE001
                logger.error(
                    "Exception occurred in %s with args: %s, kwargs: %s. Error: %s",
                    _callable_name(func),
                    args,
                    kwargs,
                    err,
                )
                return default_response_msg

        return wrapper

    return exception_handler


def log_decorator(original_function: Callable[..., Any]) -> Callable[..., Any]:
    """Decorator to log function arguments and the returned value."""

    @wraps(original_function)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        """Wrapper function to log function arguments and the returned value."""
        logger.info(
            "Calling %s with args: %s, kwargs: %s",
            _callable_name(original_function),
            args,
            kwargs,
        )
        result = original_function(*args, **kwargs)
        logger.info("%s returned: %s", _callable_name(original_function), result)
        return result

    return wrapper


def measure_execution_time(func: Callable[..., Any]) -> Callable[..., Any]:
    """Decorator to log the wall-clock execution time of the decorated function."""

    @wraps(func)
    def timed_execution(*args: Any, **kwargs: Any) -> Any:
        """Wrapper function to measure and log execution time."""
        start_time = time.time()
        result = func(*args, **kwargs)
        end_time = time.time()
        execution_time = end_time - start_time
        logger.info(
            "Execution time of %s: %.6f seconds",
            _callable_name(func),
            execution_time,
        )
        return result

    return timed_execution


def measure_memory_usage(func: Callable[..., Any]) -> Callable[..., Any]:
    """Decorator to log the top memory allocations produced by the decorated function."""

    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        """Wrapper function to log the top memory allocations produced by the decorated function."""
        tracemalloc.start()

        result = func(*args, **kwargs)

        snapshot = tracemalloc.take_snapshot()
        top_stats = snapshot.statistics("lineno")

        logger.info("Memory usage of %s:", _callable_name(func))
        for stat in top_stats[:10]:  # Log top 10 memory usage statistics
            logger.info(stat)

        tracemalloc.stop()
        return result

    return wrapper


def my_decorator(func: Callable[..., Any]) -> Callable[..., Any]:
    """Decorator to provide a metadata-preserving pass-through."""

    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        """Wrapper function to provide a metadata-preserving pass-through."""
        return func(*args, **kwargs)

    return wrapper


def rate_limiter(
    max_allowed_called: int,
    reset_period_seconds: float,
) -> Decorator:
    """Decorator to limit calls within a rolling reset period."""

    def decorate_rate_limited_function(
        initial_function: Callable[..., Any],
    ) -> Callable[..., Any]:
        calls_count: int = 0
        last_reset_time: float = time.time()

        @wraps(initial_function)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            """Wrapper function to enforce rate limiting on the decorated function."""
            nonlocal calls_count, last_reset_time
            current_time = time.time()

            # If the elapsed time is greater than the reset period, reset the call count
            if current_time - last_reset_time > reset_period_seconds:
                calls_count = 0
                last_reset_time = current_time

            # Check if the call count has reached the maximum allowed limit
            if calls_count >= max_allowed_called:
                raise RateLimitExceededError(
                    f"Rate limit exceeded for function {_callable_name(initial_function)}. "
                    f"Max allowed calls: {max_allowed_called} in {reset_period_seconds} seconds."
                )

            calls_count += 1

            # Call the original function
            return initial_function(*args, **kwargs)

        return wrapper

    return decorate_rate_limited_function


def retry_on_failure(
    max_attempts: int = 3,
    delay: float = 1.0,
) -> Decorator:
    """Decorator to retry a function until it succeeds or the attempt limit is reached."""

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            """Wrapper function to retry the decorated function on failure."""
            attempts: int = 0
            while attempts < max_attempts:
                try:
                    return func(*args, **kwargs)
                except Exception as err:
                    attempts += 1
                    logger.warning(
                        "Attempt %d/%d failed for %s with args: %s, kwargs: %s. Error: %s",
                        attempts,
                        max_attempts,
                        _callable_name(func),
                        args,
                        kwargs,
                        err,
                    )
                    if attempts < max_attempts:
                        time.sleep(delay)
                    else:
                        logger.error(
                            "All %d attempts failed for %s with args: %s, kwargs: %s. Raising exception.",
                            max_attempts,
                            _callable_name(func),
                            args,
                            kwargs,
                        )
                        raise

        return wrapper

    return decorator
