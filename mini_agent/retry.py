"""Elegant retry mechanism module

Provides decorators and utility functions to support retry logic for async functions.

Features:
- Supports exponential backoff strategy
- Configurable retry count and intervals
- Supports specifying retryable exception types
- Supports fine-grained should_retry predicate (e.g. retry only on 5xx / network timeout)
- Detailed logging
- Fully decoupled, non-invasive to business code
"""

import asyncio
import functools
import inspect
import logging
from typing import Any, AsyncGenerator, Callable, Type, TypeVar

logger = logging.getLogger(__name__)

T = TypeVar("T")


# --------------------------------------------------------------------------- #
# Default should_retry predicate
# --------------------------------------------------------------------------- #
def _extract_status_code(exc: Exception) -> int | None:
    """Best-effort extraction of HTTP status code from various exception shapes.

    Supports:
        - exc.status_code            (openai.APIStatusError, anthropic.APIStatusError)
        - exc.response.status_code   (httpx.HTTPStatusError)
        - exc.status                 (aiohttp.ClientResponseError)
        - exc.code                   (generic fallback, only if int)
    """
    status = getattr(exc, "status_code", None)
    if status is None:
        response = getattr(exc, "response", None)
        if response is not None:
            status = getattr(response, "status_code", None) or getattr(response, "status", None)
    if status is None:
        status = getattr(exc, "status", None)
    if status is None:
        code = getattr(exc, "code", None)
        if isinstance(code, int):
            status = code
    try:
        return int(status) if status is not None else None
    except (TypeError, ValueError):
        return None


def _is_network_or_timeout_error(exc: Exception) -> bool:
    """Check whether an exception is a network/timeout error worth retrying.

    Uses duck-typing + class-name matching to avoid hard dependencies on
    httpx / aiohttp / openai SDK.
    """
    # Stdlib
    if isinstance(exc, (asyncio.TimeoutError, ConnectionError, TimeoutError)):
        return True

    # Match by class name (fuzzy, cross-library)
    exc_type_names = {cls.__name__ for cls in type(exc).__mro__}
    network_markers = {
        "TimeoutException",       # httpx
        "ConnectTimeout",         # httpx / requests
        "ReadTimeout",            # httpx / requests
        "WriteTimeout",           # httpx
        "PoolTimeout",            # httpx
        "ConnectError",           # httpx
        "ReadError",              # httpx
        "RemoteProtocolError",    # httpx
        "NetworkError",           # httpx base
        "APIConnectionError",     # openai / anthropic
        "APITimeoutError",        # openai / anthropic
        "ClientConnectorError",   # aiohttp
        "ServerTimeoutError",     # aiohttp
    }
    return bool(exc_type_names & network_markers)


def default_should_retry(exc: Exception) -> bool:
    """Default retry predicate: retry 5xx / network / timeout errors; skip 4xx.

    Policy:
        - Network / timeout errors     -> retry
        - HTTP 5xx                     -> retry
        - HTTP 429 (rate limit)        -> retry (special case within 4xx)
        - Other HTTP 4xx               -> DO NOT retry (client-side error)
        - Unknown exceptions           -> retry (conservative, preserves legacy behavior)
    """
    # 1. Network / timeout family
    if _is_network_or_timeout_error(exc):
        return True

    # 2. HTTP status code based decision
    status = _extract_status_code(exc)
    if status is not None:
        if 400 <= status < 500:
            # Client-side error: don't retry, except 429 (rate limit)
            return status == 429
        if status >= 500:
            # Server-side error: retry
            return True
        # 1xx/2xx/3xx reaching here is unusual -> don't retry
        return False

    # 3. Unknown exception without status code: keep legacy behavior (retry)
    return True


# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #
class RetryConfig:
    """Retry configuration class"""

    def __init__(
        self,
        enabled: bool = True,
        max_retries: int = 3,
        initial_delay: float = 1.0,
        max_delay: float = 60.0,
        exponential_base: float = 2.0,
        retryable_exceptions: tuple[Type[Exception], ...] = (Exception,),
        should_retry: Callable[[Exception], bool] | None = None,
    ):
        """
        Args:
            enabled: Whether to enable retry mechanism
            max_retries: Maximum number of retries
            initial_delay: Initial delay time (seconds)
            max_delay: Maximum delay time (seconds)
            exponential_base: Exponential backoff base
            retryable_exceptions: Tuple of retryable exception types (coarse filter)
            should_retry: Fine-grained predicate. If provided, takes precedence
                          over `retryable_exceptions` for the retry/no-retry
                          decision. Defaults to `default_should_retry` which
                          retries only 5xx / network / timeout errors.
        """
        self.enabled = enabled
        self.max_retries = max_retries
        self.initial_delay = initial_delay
        self.max_delay = max_delay
        self.exponential_base = exponential_base
        self.retryable_exceptions = retryable_exceptions
        self.should_retry = should_retry or default_should_retry

    def calculate_delay(self, attempt: int) -> float:
        """Calculate delay time (exponential backoff)

        Args:
            attempt: Current attempt number (starting from 0)

        Returns:
            Delay time (seconds)
        """
        delay = self.initial_delay * (self.exponential_base**attempt)
        return min(delay, self.max_delay)

    def is_retryable(self, exc: Exception) -> bool:
        """Final decision: combine type filter + predicate.

        An exception is retryable iff:
            1. It matches `retryable_exceptions`  (coarse type gate), AND
            2. `should_retry(exc)` returns True   (fine-grained policy)
        """
        if not isinstance(exc, self.retryable_exceptions):
            return False
        try:
            return bool(self.should_retry(exc))
        except Exception as predicate_err:  # predicate must never crash retry loop
            logger.warning(
                f"should_retry predicate raised {type(predicate_err).__name__}: "
                f"{predicate_err}; falling back to retry=True"
            )
            return True


class RetryExhaustedError(Exception):
    """Retry exhausted exception"""

    def __init__(self, last_exception: Exception, attempts: int):
        self.last_exception = last_exception
        self.attempts = attempts
        super().__init__(f"Retry failed after {attempts} attempts. Last error: {str(last_exception)}")


# --------------------------------------------------------------------------- #
# Decorator
# --------------------------------------------------------------------------- #
def async_retry(
    config: RetryConfig | None = None,
    on_retry: Callable[[Exception, int], None] | None = None,
) -> Callable:
    """Async function retry decorator

    Args:
        config: Retry configuration object, uses default config if None
        on_retry: Callback function on retry, receives exception and current attempt number

    Returns:
        Decorator function

    Example:
        ```python
        @async_retry(RetryConfig(max_retries=3, initial_delay=1.0))
        async def call_api():
            # API call code
            pass
        ```
    """
    if config is None:
        config = RetryConfig()

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        # Check if the function is an async generator at decoration time
        # Note: async generators are NOT coroutine functions, they are async generator functions
        is_async_gen = inspect.isasyncgenfunction(func)

        if is_async_gen:
            # For async generators, the wrapper must be an async generator function
            # that yields from async_retry_generator
            @functools.wraps(func)
            async def wrapper(*args: Any, **kwargs: Any) -> AsyncGenerator:
                async for item in async_retry_generator(func, config, on_retry, args, kwargs):
                    yield item
        else:
            # For regular async functions
            @functools.wraps(func)
            async def wrapper(*args: Any, **kwargs: Any) -> Any:
                last_exception: Exception | None = None

                for attempt in range(config.max_retries + 1):
                    try:
                        # Try to execute function
                        return await func(*args, **kwargs)

                    except Exception as e:
                        # Fine-grained decision: skip retry for non-retryable
                        # errors (e.g. HTTP 4xx) and propagate immediately.
                        if not config.is_retryable(e):
                            logger.info(
                                f"Function {func.__name__} raised non-retryable "
                                f"{type(e).__name__}: {e}; propagating without retry"
                            )
                            raise

                        last_exception = e

                        # If this is the last attempt, don't retry
                        if attempt >= config.max_retries:
                            logger.error(
                                f"Function {func.__name__} retry failed, "
                                f"reached maximum retry count {config.max_retries}"
                            )
                            raise RetryExhaustedError(e, attempt + 1)

                        # Calculate delay time
                        delay = config.calculate_delay(attempt)

                        # Log
                        logger.warning(
                            f"Function {func.__name__} call {attempt + 1} failed: {str(e)}, "
                            f"retrying attempt {attempt + 2} after {delay:.2f} seconds"
                        )

                        # Call callback function
                        if on_retry:
                            on_retry(e, attempt + 1)

                        # Wait before retry
                        await asyncio.sleep(delay)

                # Should not reach here in theory
                if last_exception:
                    raise last_exception
                raise Exception("Unknown error")

        return wrapper

    return decorator


async def async_retry_generator(
    func: Callable,
    config: RetryConfig,
    on_retry: Callable[[Exception, int], None] | None,
    args: tuple,
    kwargs: dict,
) -> AsyncGenerator:
    """Helper function to retry async generators

    For each attempt, creates a new generator. If an exception occurs during iteration,
    retries the entire generator.

    Yields:
        Values from the function
    """
    last_exception: Exception | None = None

    for attempt in range(config.max_retries + 1):
        try:
            # Create the generator (don't await yet)
            gen = func(*args, **kwargs)

            # Iterate through the generator
            async for item in gen:
                yield item

            # Success - break out of retry loop
            return

        except Exception as e:
            # Fine-grained decision: skip retry for non-retryable errors
            if not config.is_retryable(e):
                logger.info(
                    f"Generator {func.__name__} raised non-retryable "
                    f"{type(e).__name__}: {e}; propagating without retry"
                )
                raise

            last_exception = e

            # If this is the last attempt, re-raise the exception
            if attempt >= config.max_retries:
                logger.error(
                    f"Generator {func.__name__} retry failed, "
                    f"reached maximum retry count {config.max_retries}"
                )
                raise RetryExhaustedError(e, attempt + 1)

            # Calculate delay time
            delay = config.calculate_delay(attempt)

            # Log
            logger.warning(
                f"Generator {func.__name__} call {attempt + 1} failed: {str(e)}, "
                f"retrying attempt {attempt + 2} after {delay:.2f} seconds"
            )

            # Call callback function
            if on_retry:
                on_retry(e, attempt + 1)

            # Wait before retry
            await asyncio.sleep(delay)

    # Should not reach here in theory
    if last_exception:
        raise last_exception
    raise Exception("Unknown error")