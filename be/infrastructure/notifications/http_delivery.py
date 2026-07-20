"""Shared HTTP delivery for Teams/Slack/Webhook senders (all three are
'POST a JSON payload to a configured URL', differing only in payload shape
and headers)."""

import httpx

from domain.exceptions.errors import NotificationDeliveryError, NotificationDeliveryTransientError


async def post_json(
    url: str, payload: dict, *, headers: dict[str, str] | None = None, timeout_seconds: float = 10.0,
) -> None:
    try:
        async with httpx.AsyncClient(timeout=timeout_seconds) as client:
            response = await client.post(url, json=payload, headers=headers or {})
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        status_code = exc.response.status_code
        # Message never includes the URL or exc's raw text: Teams/Slack
        # webhook URLs carry a secret token in the path itself
        # (docs/07-security/04-data-classification.md §8 Restricted /
        # Access Tokens) - only the status code is safe to surface.
        if status_code >= 500 or status_code == 429:
            raise NotificationDeliveryTransientError(f"Channel endpoint returned HTTP {status_code}") from exc
        raise NotificationDeliveryError(f"Channel endpoint rejected the request: HTTP {status_code}") from exc
    except httpx.RequestError as exc:
        raise NotificationDeliveryTransientError(
            f"Could not reach channel endpoint ({type(exc).__name__})"
        ) from exc
