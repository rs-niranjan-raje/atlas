import asyncio

import pytest
from google.genai import errors

from atlas.tools.retry import is_retryable, with_backoff


def api_error(code: int) -> errors.APIError:
    return errors.APIError(code, {"error": {"code": code, "message": "test", "status": "X"}})


def flaky(failures: list[Exception], result: str = "ok"):
    """A call that raises each error in `failures` in turn, then returns `result`."""
    calls = {"n": 0}

    async def call() -> str:
        calls["n"] += 1
        if failures:
            raise failures.pop(0)
        return result

    return call, calls


def recording_sleep():
    delays: list[float] = []

    async def sleep(seconds: float) -> None:
        delays.append(seconds)

    return sleep, delays


def test_success_on_first_try_does_not_sleep():
    call, calls = flaky([])
    sleep, delays = recording_sleep()
    assert asyncio.run(with_backoff(call, sleep=sleep)) == "ok"
    assert calls["n"] == 1
    assert delays == []


def test_retries_503_then_succeeds_with_growing_waits():
    call, calls = flaky([api_error(503), api_error(503)])
    sleep, delays = recording_sleep()
    assert asyncio.run(with_backoff(call, sleep=sleep)) == "ok"
    assert calls["n"] == 3
    assert delays == [1.0, 2.0]


def test_retries_429():
    call, calls = flaky([api_error(429)])
    sleep, _ = recording_sleep()
    assert asyncio.run(with_backoff(call, sleep=sleep)) == "ok"
    assert calls["n"] == 2


def test_gives_up_after_all_attempts_and_raises_last_error():
    call, calls = flaky([api_error(503)] * 10)
    sleep, delays = recording_sleep()
    with pytest.raises(errors.APIError):
        asyncio.run(with_backoff(call, attempts=3, sleep=sleep))
    assert calls["n"] == 3
    assert delays == [1.0, 2.0]  # no sleep after the last failure


def test_does_not_retry_other_errors():
    call, calls = flaky([api_error(400)])
    sleep, delays = recording_sleep()
    with pytest.raises(errors.APIError):
        asyncio.run(with_backoff(call, sleep=sleep))
    assert calls["n"] == 1
    assert delays == []


def test_does_not_retry_non_api_errors():
    call, calls = flaky([ValueError("bug")])
    sleep, _ = recording_sleep()
    with pytest.raises(ValueError):
        asyncio.run(with_backoff(call, sleep=sleep))
    assert calls["n"] == 1


def test_is_retryable():
    assert is_retryable(api_error(503))
    assert is_retryable(api_error(429))
    assert not is_retryable(api_error(401))
    assert not is_retryable(ValueError("x"))
