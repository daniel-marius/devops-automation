import inspect
import logging
import time
import tracemalloc
from functools import wraps

from devops_automation.exception_handling.exceptions import RateLimitExceededError

logger = logging.getLogger(__name__)


def cache_function_with_expiration(expiration_time_seconds):
    def decorator(func):
        cache = {}

        @wraps(func)
        def wrapper(*args, **kwargs):
            current_time = time.time()
            cache_key = (*args, tuple(sorted(kwargs.items())))

            # Check if the result is cached and not expired
            if cache_key in cache:
                cached_value, cached_timestamp = cache[cache_key]
                if current_time - cached_timestamp < expiration_time_seconds:
                    logger.info(
                        "Returning cached result for %s with args: %s, kwargs: %s",
                        func.__name__,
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


def cached_result_decorator(func):
    cache = {}

    @wraps(func)
    def wrapper(*args, **kwargs):
        cache_key = (args, tuple(sorted(kwargs.items())))
        if cache_key in cache:
            logger.info(
                "Returning cached result for %s with args: %s, kwargs: %s",
                func.__name__,
                args,
                kwargs,
            )
            return cache[cache_key]
        result = func(*args, **kwargs)
        cache[cache_key] = result
        return result

    return wrapper


def check_condition_positive(value):
    def argument_validator_decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if value(*args, **kwargs):
                return func(*args, **kwargs)
            else:
                raise ValueError(
                    f"Condition failed for function {func.__name__} with args: {args}, kwargs: {kwargs}"
                )
        return wrapper
    return argument_validator_decorator 


def convert_to_data_type(target_type):
    def type_converter_decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            result = func(*args, **kwargs)
            return target_type(result)
        return wrapper
    return type_converter_decorator


def enforce_type_checking(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        function_signature = inspect.signature(func)
        function_parameters = function_signature.parameters

        for i, arg_value in enumerate(args):
            param_name = list(function_parameters.keys())[i]
            param_type = function_parameters[param_name].annotation
            if not isinstance(arg_value, param_type) and param_type is not inspect.Parameter.empty:
                raise TypeError(
                    f"Argument '{param_name}' must be of type {param_type.__name__}, "
                    f"but got {type(arg_value).__name__}."
                )

        for param_name, arg_value in kwargs.items():
            param_type = function_parameters[param_name].annotation
            if not isinstance(arg_value, param_type) and param_type is not inspect.Parameter.empty:
                raise TypeError(
                    f"Argument '{param_name}' must be of type {param_type.__name__}, "
                    f"but got {type(arg_value).__name__}."
                )

        return func(*args, **kwargs)

    return wrapper


def handle_exceptions_decorator(default_response_msg):
    def exception_handler(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as err:  # noqa: BLE001

                logger.error(
                    "Exception occurred in %s with args: %s, kwargs: %s. Error: %s",
                    func.__name__,
                    args,
                    kwargs,
                    err,
                )
                return default_response_msg
        return wrapper
    return exception_handler


def log_decorator(original_function):
    @wraps(original_function)
    def wrapper(*args, **kwargs):
        logger.info(
            "Calling %s with args: %s, kwargs: %s",
            original_function.__name__,
            args,
            kwargs,
        )
        result = original_function(*args, **kwargs)
        logger.info("%s returned: %s", original_function.__name__, result)
        return result

    return wrapper


def measure_execution_time(func):
    @wraps(func)
    def timed_execution(*args, **kwargs):
        start_time = time.time()
        result = func(*args, **kwargs)
        end_time = time.time()
        execution_time = end_time - start_time
        logger.info(
            "Execution time of %s: %.6f seconds", func.__name__, execution_time
        )
        return result

    return timed_execution


def measure_memory_usage(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        tracemalloc.start()

        result = func(*args, **kwargs)

        snapshot = tracemalloc.take_snapshot()
        top_stats = snapshot.statistics("lineno")

        logger.info("Memory usage of %s:", func.__name__)
        for stat in top_stats[:10]:  # Log top 10 memory usage statistics
            logger.info(stat)

        tracemalloc.stop()
        return result

    return wrapper


def my_decorator(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)

    return wrapper


def rate_limiter(max_allowed_called, reset_period_seconds):
    def decorate_rate_limited_function(initial_function):
        calls_count: int = 0
        last_reset_time: float = time.time()

        @wraps(initial_function)
        def wrapper(*args, **kwargs):
            nonlocal calls_count, last_reset_time
            current_time = time.time()

            # If the elapsed time is greater than the reset period, reset the call count
            if current_time - last_reset_time > reset_period_seconds:
                calls_count = 0
                last_reset_time = current_time

            # Check if the call count has reached the maximum allowed limit
            if calls_count >= max_allowed_called:
                raise RateLimitExceededError(
                    f"Rate limit exceeded for function {initial_function.__name__}. "
                    f"Max allowed calls: {max_allowed_called} in {reset_period_seconds} seconds."
                )

            calls_count += 1

            # Call the original function
            return initial_function(*args, **kwargs)
        
        return wrapper

    return decorate_rate_limited_function


def retry_on_failure(max_attempts=3, delay=1.0):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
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
                        func.__name__,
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
                            func.__name__,
                            args,
                            kwargs,
                        )
                        raise
        return wrapper
    return decorator
