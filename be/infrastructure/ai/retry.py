"""Exponential-backoff retry, used only around calls that raise
AIProviderTransientError (docs/08-ai/03-ai-workflow.md: retry network
failures/timeouts/rate limits; never retry invalid requests or auth
failures — those surface immediately as AIProviderError)."""

import asyncio
from collections.abc import Awaitable, Callable
from typing import TypeVar

from domain.exceptions.errors import AIProviderTransientError

T = TypeVar("T")


async def with_retry(
    operation: Callable[[], Awaitable[T]],
    *,
    max_attempts: int = 3,
    base_delay_seconds: float = 0.5,
) -> T:
    last_error: AIProviderTransientError | None = None
    for attempt in range(max_attempts):
        try:
            return await operation()
        except AIProviderTransientError as exc:
            last_error = exc
            if attempt < max_attempts - 1:
                await asyncio.sleep(base_delay_seconds * (2**attempt))
    assert last_error is not None  # loop always executes >=1 time (max_attempts >= 1)
    raise last_error
