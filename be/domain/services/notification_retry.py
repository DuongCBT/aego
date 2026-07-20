"""Retry (docs bullet): exponential backoff scheduling for queued
notifications. Pure - the application layer persists the result, this
module only computes it. Mirrors the shape of infrastructure/ai/retry.py's
backoff (base * 2^n) but stays a separate, dedicated implementation since
notification delivery is a different domain with its own exception
vocabulary (domain/exceptions/errors.py NotificationDeliveryTransientError),
not AI's."""

from datetime import datetime, timedelta, timezone


def compute_next_retry_at(
    retry_count: int, base_delay_seconds: float, *, now: datetime | None = None
) -> datetime:
    """retry_count is the count AFTER incrementing for this failure (1-based:
    1st retry waits base_delay, 2nd waits base_delay*2, 3rd waits
    base_delay*4, ...)."""
    reference = now or datetime.now(timezone.utc)
    delay_seconds = base_delay_seconds * (2 ** max(retry_count - 1, 0))
    return reference + timedelta(seconds=delay_seconds)
