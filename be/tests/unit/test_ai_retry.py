import pytest

from domain.exceptions.errors import AIProviderTransientError
from infrastructure.ai.retry import with_retry


async def test_succeeds_immediately_without_retrying():
    calls = 0

    async def operation():
        nonlocal calls
        calls += 1
        return "ok"

    result = await with_retry(operation, max_attempts=3, base_delay_seconds=0)
    assert result == "ok"
    assert calls == 1


async def test_retries_transient_failures_then_succeeds():
    calls = 0

    async def operation():
        nonlocal calls
        calls += 1
        if calls < 3:
            raise AIProviderTransientError("temporary")
        return "recovered"

    result = await with_retry(operation, max_attempts=5, base_delay_seconds=0)
    assert result == "recovered"
    assert calls == 3


async def test_exhausts_attempts_and_raises_last_error():
    calls = 0

    async def operation():
        nonlocal calls
        calls += 1
        raise AIProviderTransientError(f"failure {calls}")

    with pytest.raises(AIProviderTransientError, match="failure 3"):
        await with_retry(operation, max_attempts=3, base_delay_seconds=0)
    assert calls == 3


async def test_non_transient_error_is_not_retried():
    calls = 0

    async def operation():
        nonlocal calls
        calls += 1
        raise ValueError("not our problem")

    with pytest.raises(ValueError):
        await with_retry(operation, max_attempts=3, base_delay_seconds=0)
    assert calls == 1  # no retry attempted for a non-AIProviderTransientError
