class RateLimitExceededError(Exception):
    """Raised when a decorated function exceeds its configured call limit."""
