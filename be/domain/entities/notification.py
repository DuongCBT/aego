import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from domain.exceptions.errors import InvalidStateTransitionError
from domain.services.notification_retry import compute_next_retry_at
from domain.value_objects.notification import NotificationChannel, NotificationStatus

_TERMINAL_STATUSES = frozenset({NotificationStatus.SENT, NotificationStatus.CANCELLED})


@dataclass(slots=True)
class Notification:
    """One queued notification (Queue + Retry bullets). A durable Postgres
    row rather than an in-memory/Redis queue (docs/05-database/08-redis-
    design.md §5 explicitly defers Pub/Sub-based fan-out to 'Future') - the
    row survives process restarts, and its status/retry_count/next_retry_at
    ARE the queue state machine."""

    id: uuid.UUID
    workspace_id: uuid.UUID
    channel: NotificationChannel
    recipient: str
    body: str
    status: NotificationStatus
    retry_count: int
    max_retries: int
    created_at: datetime
    recipient_user_id: uuid.UUID | None = None
    template_code: str | None = None
    subject: str | None = None
    variables: dict[str, Any] = field(default_factory=dict)
    next_retry_at: datetime | None = None
    last_error: str | None = None
    sent_at: datetime | None = None
    read_at: datetime | None = None
    created_by: uuid.UUID | None = None

    @classmethod
    def create(
        cls,
        workspace_id: uuid.UUID,
        channel: NotificationChannel,
        recipient: str,
        body: str,
        *,
        recipient_user_id: uuid.UUID | None = None,
        template_code: str | None = None,
        subject: str | None = None,
        variables: dict[str, Any] | None = None,
        max_retries: int = 3,
        created_by: uuid.UUID | None = None,
    ) -> "Notification":
        return cls(
            id=uuid.uuid4(), workspace_id=workspace_id, channel=channel, recipient=recipient,
            body=body, status=NotificationStatus.PENDING, retry_count=0, max_retries=max_retries,
            created_at=datetime.now(timezone.utc), recipient_user_id=recipient_user_id,
            template_code=template_code, subject=subject, variables=variables or {},
            created_by=created_by,
        )

    def mark_sending(self) -> None:
        if self.status not in (NotificationStatus.PENDING, NotificationStatus.RETRYING):
            raise InvalidStateTransitionError(
                f"Notification cannot start sending from {self.status}"
            )
        self.status = NotificationStatus.SENDING

    def mark_sent(self) -> None:
        if self.status != NotificationStatus.SENDING:
            raise InvalidStateTransitionError(f"Notification cannot be marked sent from {self.status}")
        self.status = NotificationStatus.SENT
        self.sent_at = datetime.now(timezone.utc)
        self.last_error = None
        self.next_retry_at = None

    def mark_failed(
        self, error: str, *, retryable: bool, base_delay_seconds: float, now: datetime | None = None
    ) -> None:
        """Terminal FAILED for a permanent error, or for a retryable error
        once max_retries is exhausted; otherwise RETRYING with the next
        attempt time computed via exponential backoff."""
        if self.status != NotificationStatus.SENDING:
            raise InvalidStateTransitionError(f"Notification cannot fail from {self.status}")
        self.last_error = error
        if retryable and self.retry_count < self.max_retries:
            self.retry_count += 1
            self.status = NotificationStatus.RETRYING
            self.next_retry_at = compute_next_retry_at(self.retry_count, base_delay_seconds, now=now)
        else:
            self.status = NotificationStatus.FAILED
            self.next_retry_at = None

    def reset_for_manual_retry(self) -> None:
        """Overrides a terminal FAILED state so an operator can force one
        more attempt (docs 'Retry' bullet: manual retry). Does not reset
        retry_count - the backoff budget already spent stays spent."""
        if self.status != NotificationStatus.FAILED:
            raise InvalidStateTransitionError(f"Notification cannot be manually retried from {self.status}")
        self.status = NotificationStatus.RETRYING
        self.next_retry_at = None

    def cancel(self) -> None:
        if self.status != NotificationStatus.PENDING:
            raise InvalidStateTransitionError(f"Notification cannot be cancelled from {self.status}")
        self.status = NotificationStatus.CANCELLED

    def mark_read(self) -> None:
        self.read_at = datetime.now(timezone.utc)

    def is_terminal(self) -> bool:
        return self.status in _TERMINAL_STATUSES

    def is_due_for_retry(self, now: datetime) -> bool:
        return (
            self.status == NotificationStatus.RETRYING
            and self.next_retry_at is not None
            and self.next_retry_at <= now
        )


@dataclass(slots=True)
class NotificationTemplate:
    """Template bullet: reusable subject/body with {{variable}} placeholders
    (domain/services/notification_template_renderer.py), one per
    (workspace, code, channel) - a template is channel-specific because
    Email needs a subject, Slack/Teams/Webhook don't."""

    id: uuid.UUID
    workspace_id: uuid.UUID
    code: str
    channel: NotificationChannel
    name: str
    body_template: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    subject_template: str | None = None
    created_by: uuid.UUID | None = None
    updated_by: uuid.UUID | None = None

    @classmethod
    def create(
        cls,
        workspace_id: uuid.UUID,
        code: str,
        channel: NotificationChannel,
        name: str,
        body_template: str,
        *,
        subject_template: str | None = None,
        created_by: uuid.UUID | None = None,
    ) -> "NotificationTemplate":
        now = datetime.now(timezone.utc)
        return cls(
            id=uuid.uuid4(), workspace_id=workspace_id, code=code, channel=channel, name=name,
            body_template=body_template, is_active=True, created_at=now, updated_at=now,
            subject_template=subject_template, created_by=created_by, updated_by=created_by,
        )

    def deactivate(self, actor_id: uuid.UUID | None) -> None:
        self.is_active = False
        self.updated_by = actor_id
        self.updated_at = datetime.now(timezone.utc)

    def update_content(
        self, *, name: str | None = None, subject_template: str | None = None,
        body_template: str | None = None, actor_id: uuid.UUID | None = None,
    ) -> None:
        if name is not None:
            self.name = name
        if subject_template is not None:
            self.subject_template = subject_template
        if body_template is not None:
            self.body_template = body_template
        self.updated_by = actor_id
        self.updated_at = datetime.now(timezone.utc)


@dataclass(slots=True)
class NotificationChannelConfig:
    """Per-workspace Teams/Slack/Webhook integration endpoint. Email has no
    equivalent row - it uses system-wide SMTP settings, the same pattern AI
    provider credentials use (config.settings, not per-workspace)."""

    id: uuid.UUID
    workspace_id: uuid.UUID
    channel: NotificationChannel
    webhook_url: str
    extra_headers: dict[str, str]
    is_active: bool
    created_at: datetime
    updated_at: datetime
    created_by: uuid.UUID | None = None
    updated_by: uuid.UUID | None = None

    @classmethod
    def create(
        cls,
        workspace_id: uuid.UUID,
        channel: NotificationChannel,
        webhook_url: str,
        *,
        extra_headers: dict[str, str] | None = None,
        created_by: uuid.UUID | None = None,
    ) -> "NotificationChannelConfig":
        now = datetime.now(timezone.utc)
        return cls(
            id=uuid.uuid4(), workspace_id=workspace_id, channel=channel, webhook_url=webhook_url,
            extra_headers=extra_headers or {}, is_active=True, created_at=now, updated_at=now,
            created_by=created_by, updated_by=created_by,
        )

    def deactivate(self, actor_id: uuid.UUID | None) -> None:
        self.is_active = False
        self.updated_by = actor_id
        self.updated_at = datetime.now(timezone.utc)
