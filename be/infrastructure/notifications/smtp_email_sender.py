import asyncio
import smtplib
from email.mime.text import MIMEText

from domain.entities.notification import Notification, NotificationChannelConfig
from domain.exceptions.errors import NotificationDeliveryError, NotificationDeliveryTransientError
from domain.repositories.notification_sender import NotificationSender
from domain.value_objects.notification import NotificationChannel

# Connection-level failures are retryable; anything smtplib raises once a
# session is established (bad auth, refused recipient/sender, malformed
# message) is a permanent SMTPException subclass and must NOT retry - listed
# first so the more specific match wins over the broader except below.
_TRANSIENT_ERRORS = (smtplib.SMTPConnectError, smtplib.SMTPServerDisconnected, TimeoutError, OSError)


class SmtpEmailSender(NotificationSender):
    """Email via system-wide SMTP settings (config.settings, same pattern as
    AI provider credentials - not per-workspace). Uses the stdlib smtplib
    (synchronous) wrapped in asyncio.to_thread rather than adding an
    aiosmtplib dependency for one call site."""

    def __init__(
        self, host: str, port: int, *, username: str | None, password: str | None,
        use_tls: bool, from_address: str,
    ) -> None:
        self._host = host
        self._port = port
        self._username = username
        self._password = password
        self._use_tls = use_tls
        self._from_address = from_address

    @property
    def channel(self) -> NotificationChannel:
        return NotificationChannel.EMAIL

    async def send(self, notification: Notification, config: NotificationChannelConfig | None) -> None:
        await asyncio.to_thread(self._send_sync, notification)

    def _send_sync(self, notification: Notification) -> None:
        message = MIMEText(notification.body, "plain", "utf-8")
        message["Subject"] = notification.subject or "AEGO Notification"
        message["From"] = self._from_address
        message["To"] = notification.recipient

        try:
            with smtplib.SMTP(self._host, self._port, timeout=10) as client:
                if self._use_tls:
                    client.starttls()
                if self._username and self._password:
                    client.login(self._username, self._password)
                client.sendmail(self._from_address, [notification.recipient], message.as_string())
        except _TRANSIENT_ERRORS as exc:
            raise NotificationDeliveryTransientError(f"SMTP connection failed: {type(exc).__name__}") from exc
        except smtplib.SMTPException as exc:
            raise NotificationDeliveryError(f"SMTP rejected the message: {type(exc).__name__}") from exc
