"""
utils/retry_helper.py
Decorator + context manager for retrying flaky operations.
"""
import time
import logging
import functools
from typing import Callable, TypeVar, Any, Optional, Type
from playwright.sync_api import TimeoutError as PWTimeoutError

logger = logging.getLogger(__name__)

T = TypeVar("T")

# Exceptions that are worth retrying
RETRYABLE = (PWTimeoutError, AssertionError, ConnectionError, TimeoutError)


def with_retry(
    max_attempts: int = 3,
    delay: float = 1.0,
    exceptions: tuple = RETRYABLE,
    on_retry: Optional[Callable] = None,
):
    """
    Decorator: retries a function up to `max_attempts` times on `exceptions`.

    Usage:
        @with_retry(max_attempts=3, delay=1.5)
        def flaky_click():
            page.locator(".btn").click()
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last_exc: Optional[Exception] = None
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as exc:
                    last_exc = exc
                    logger.warning(
                        f"[Retry {attempt}/{max_attempts}] {func.__name__} failed: {exc}"
                    )
                    if on_retry:
                        try:
                            on_retry()
                        except Exception:
                            pass
                    if attempt < max_attempts:
                        time.sleep(delay)
            raise last_exc  # type: ignore
        return wrapper
    return decorator


class RetryContext:
    """
    Context manager for retry logic — useful inline without decorators.

    Usage:
        with RetryContext(max_attempts=3, delay=1) as retry:
            while retry.should_attempt():
                try:
                    page.click(".btn")
                    retry.success()
                except Exception as e:
                    retry.fail(e)
    """

    def __init__(self, max_attempts: int = 3, delay: float = 1.0):
        self.max_attempts = max_attempts
        self.delay = delay
        self._attempt = 0
        self._succeeded = False
        self._last_exc: Optional[Exception] = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        return False

    def should_attempt(self) -> bool:
        if self._succeeded:
            return False
        if self._attempt >= self.max_attempts:
            if self._last_exc:
                raise self._last_exc
            return False
        self._attempt += 1
        return True

    def success(self):
        self._succeeded = True

    def fail(self, exc: Exception):
        self._last_exc = exc
        logger.warning(f"[RetryContext attempt {self._attempt}/{self.max_attempts}] {exc}")
        if self._attempt < self.max_attempts:
            time.sleep(self.delay)


def retry_assertion(
    assertion_fn: Callable,
    max_attempts: int = 5,
    delay: float = 0.5,
    message: str = ""
) -> Any:
    """
    Polls an assertion function until it passes or retries are exhausted.
    Ideal for eventually-consistent UI states.

    Example:
        retry_assertion(lambda: assert "$" in page.locator(".price").text_content())
    """
    last_exc = None
    for attempt in range(1, max_attempts + 1):
        try:
            result = assertion_fn()
            return result
        except (AssertionError, PWTimeoutError) as exc:
            last_exc = exc
            if attempt < max_attempts:
                logger.debug(f"Assertion retry {attempt}/{max_attempts}: {exc}")
                time.sleep(delay)
    raise AssertionError(
        f"Assertion failed after {max_attempts} attempts. {message}\nLast error: {last_exc}"
    )
