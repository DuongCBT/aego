from enum import StrEnum


class NotificationChannel(StrEnum):
    EMAIL = "EMAIL"
    TEAMS = "TEAMS"
    SLACK = "SLACK"
    WEBHOOK = "WEBHOOK"
    SYSTEM = "SYSTEM"  # in-app notification


class NotificationStatus(StrEnum):
    """Queue + Retry state machine.

    PENDING -> SENDING -> SENT
                       \\-> RETRYING -> SENDING -> ... -> SENT
                                                       \\-> FAILED (terminal, retries exhausted)
                       \\-> FAILED (terminal, permanent/non-retryable error)
    PENDING -> CANCELLED (never attempted)
    """

    PENDING = "PENDING"
    SENDING = "SENDING"
    SENT = "SENT"
    FAILED = "FAILED"
    RETRYING = "RETRYING"
    CANCELLED = "CANCELLED"


CHANNEL_CONFIGS_REQUIRE_ENDPOINT = frozenset(
    {NotificationChannel.TEAMS, NotificationChannel.SLACK, NotificationChannel.WEBHOOK}
)
