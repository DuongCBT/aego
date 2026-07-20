from datetime import datetime, timezone

from domain.services.notification_retry import compute_next_retry_at

_NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)


def test_first_retry_waits_base_delay():
    result = compute_next_retry_at(1, 60.0, now=_NOW)
    assert (result - _NOW).total_seconds() == 60.0


def test_second_retry_doubles_delay():
    result = compute_next_retry_at(2, 60.0, now=_NOW)
    assert (result - _NOW).total_seconds() == 120.0


def test_third_retry_quadruples_delay():
    result = compute_next_retry_at(3, 60.0, now=_NOW)
    assert (result - _NOW).total_seconds() == 240.0


def test_retry_count_zero_treated_as_first_retry():
    result = compute_next_retry_at(0, 60.0, now=_NOW)
    assert (result - _NOW).total_seconds() == 60.0


def test_defaults_to_current_time_when_now_not_given():
    before = datetime.now(timezone.utc)
    result = compute_next_retry_at(1, 1.0)
    assert result > before
