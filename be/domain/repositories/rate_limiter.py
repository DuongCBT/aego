from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class RateLimitResult:
    allowed: bool
    retry_after_seconds: int


class RateLimiter(ABC):
    """Port over Rate Limiting (docs/07-security/01-security-model.md §23:
    login attempts, AI generation requests, API requests, file uploads).
    Login already has its own dedicated mechanism (LoginAttemptTracker) that
    predates this port and stays separate since it counts failures, not
    requests."""

    @abstractmethod
    async def check(self, key: str, *, limit: int, window_seconds: int) -> RateLimitResult:
        """Increments the counter for `key` and reports whether this request
        is still within `limit` for the current `window_seconds` window."""
