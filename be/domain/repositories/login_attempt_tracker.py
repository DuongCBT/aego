from abc import ABC, abstractmethod


class LoginAttemptTracker(ABC):
    """Failed-login counter port backing account lockout
    (docs/06-api/02-authentication.md: 5 failed attempts -> 15-minute lock)."""

    @abstractmethod
    async def record_failure(self, email: str) -> int:
        """Increment and return the current failure count within the window."""

    @abstractmethod
    async def is_locked(self, email: str) -> bool: ...

    @abstractmethod
    async def reset(self, email: str) -> None: ...
