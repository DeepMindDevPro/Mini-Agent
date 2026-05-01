"""Unit tests for the upgraded retry policy (4xx no-retry, 5xx/timeout retry)."""

import asyncio

import pytest

from mini_agent.retry import (
    RetryConfig,
    RetryExhaustedError,
    async_retry,
    default_should_retry,
)


# --------------------------------------------------------------------------- #
# Fake HTTP-style exceptions
# --------------------------------------------------------------------------- #
class FakeHTTPError(Exception):
    def __init__(self, status_code: int, msg: str = ""):
        super().__init__(msg or f"HTTP {status_code}")
        self.status_code = status_code


class FakeResponseError(Exception):
    """Exception whose status code lives on .response.status_code (httpx-like)."""
    def __init__(self, status_code: int):
        super().__init__(f"response status {status_code}")

        class _Resp:
            pass

        resp = _Resp()
        resp.status_code = status_code
        self.response = resp


class FakeConnectTimeout(Exception):
    """Fuzzy class-name match: treated as network/timeout by default_should_retry."""
    pass


# --------------------------------------------------------------------------- #
# default_should_retry policy
# --------------------------------------------------------------------------- #
def test_default_should_retry_policy():
    # 4xx -> no retry
    assert default_should_retry(FakeHTTPError(400)) is False
    assert default_should_retry(FakeHTTPError(401)) is False
    assert default_should_retry(FakeHTTPError(404)) is False
    # 429 -> retry (special case)
    assert default_should_retry(FakeHTTPError(429)) is True
    # 5xx -> retry
    assert default_should_retry(FakeHTTPError(500)) is True
    assert default_should_retry(FakeHTTPError(503)) is True
    # response.status_code
    assert default_should_retry(FakeResponseError(502)) is True
    assert default_should_retry(FakeResponseError(403)) is False
    # network/timeout
    assert default_should_retry(asyncio.TimeoutError()) is True
    assert default_should_retry(ConnectionError("boom")) is True
    assert default_should_retry(FakeConnectTimeout()) is True
    # unknown exception -> conservative retry
    assert default_should_retry(ValueError("oops")) is True


# --------------------------------------------------------------------------- #
# async_retry decorator behavior
# --------------------------------------------------------------------------- #
@pytest.mark.asyncio
async def test_4xx_not_retried():
    calls = {"n": 0}

    @async_retry(RetryConfig(max_retries=3, initial_delay=0.0, max_delay=0.0))
    async def fn():
        calls["n"] += 1
        raise FakeHTTPError(400)

    with pytest.raises(FakeHTTPError) as exc_info:
        await fn()
    assert exc_info.value.status_code == 400
    assert calls["n"] == 1, "4xx must not be retried"


@pytest.mark.asyncio
async def test_5xx_retried_then_exhausted():
    calls = {"n": 0}

    @async_retry(RetryConfig(max_retries=2, initial_delay=0.0, max_delay=0.0))
    async def fn():
        calls["n"] += 1
        raise FakeHTTPError(500)

    with pytest.raises(RetryExhaustedError):
        await fn()
    # 1 initial + 2 retries = 3 attempts
    assert calls["n"] == 3


@pytest.mark.asyncio
async def test_429_retried():
    calls = {"n": 0}

    @async_retry(RetryConfig(max_retries=2, initial_delay=0.0, max_delay=0.0))
    async def fn():
        calls["n"] += 1
        raise FakeHTTPError(429)

    with pytest.raises(RetryExhaustedError):
        await fn()
    assert calls["n"] == 3


@pytest.mark.asyncio
async def test_timeout_retried_and_succeeds():
    calls = {"n": 0}

    @async_retry(RetryConfig(max_retries=3, initial_delay=0.0, max_delay=0.0))
    async def fn():
        calls["n"] += 1
        if calls["n"] < 3:
            raise asyncio.TimeoutError()
        return "ok"

    assert await fn() == "ok"
    assert calls["n"] == 3


@pytest.mark.asyncio
async def test_custom_should_retry_overrides_default():
    calls = {"n": 0}

    # Custom predicate: retry ValueError only
    def only_value_error(exc: Exception) -> bool:
        return isinstance(exc, ValueError)

    cfg = RetryConfig(
        max_retries=2, initial_delay=0.0, max_delay=0.0,
        should_retry=only_value_error,
    )

    @async_retry(cfg)
    async def fn():
        calls["n"] += 1
        raise FakeHTTPError(500)  # should NOT retry under custom predicate

    with pytest.raises(FakeHTTPError):
        await fn()
    assert calls["n"] == 1


# --------------------------------------------------------------------------- #
# async generator path
# --------------------------------------------------------------------------- #
@pytest.mark.asyncio
async def test_async_generator_4xx_not_retried():
    calls = {"n": 0}

    @async_retry(RetryConfig(max_retries=3, initial_delay=0.0, max_delay=0.0))
    async def stream():
        calls["n"] += 1
        yield 1
        raise FakeHTTPError(401)

    collected = []
    with pytest.raises(FakeHTTPError):
        async for item in stream():
            collected.append(item)
    assert collected == [1]
    assert calls["n"] == 1