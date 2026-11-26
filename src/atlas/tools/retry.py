"""Retry a model call with exponential backoff when Gemini is busy (429) or down (503)."""

import asyncio
import logging
from collections.abc import Awaitable, Callable

from google.genai import errors

logger = logging.getLogger(__name__)

# 429 = too many requests, 503 = service unavailable. Other errors (bad key, bad request)
# will not fix themselves, so we do not retry them.
RETRYABLE_CODES = {429, 503}


def is_retryable(error: Exception) -> bool:
    """True if waiting and trying again could help."""
    return isinstance(error, errors.APIError) and error.code in RETRYABLE_CODES


async def with_backoff[T](
    call: Callable[[], Awaitable[T]],
    attempts: int = 4,
    base_delay: float = 1.0,
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
) -> T:
    """Run `call()`. On a retryable error wait 1s, 2s, 4s... and try again.

    After `attempts` tries the last error is raised. `sleep` is a parameter so tests
    do not really wait.
    """
    for attempt in range(1, attempts + 1):
        try:
            return await call()
        except Exception as error:
            if not is_retryable(error) or attempt == attempts:
                raise
            delay = base_delay * 2 ** (attempt - 1)
            logger.warning(
                "model busy (code=%s), retry %d/%d in %.1fs",
                error.code,  # type: ignore[attr-defined]
                attempt,
                attempts - 1,
                delay,
            )
            await sleep(delay)
    raise AssertionError("unreachable")  # the loop always returns or raises
