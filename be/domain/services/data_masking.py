"""Data Masking (docs/07-security/01-security-model.md §19 Output
Validation, docs/07-security/04-data-classification.md §24 Data Masking):
reduces accidental exposure of secrets in logs, error messages, and audit
metadata. This is a defensive last line, not a substitute for never putting
secrets in those places to begin with."""

import re

_EMAIL_MIN_MASK_STARS = 3

# Opaque credential-shaped prefixes as documented in docs §24's examples
# (API Key: "sk-...") plus the common vendor prefixes this codebase's own
# AI/embedding providers use, so a leaked key in an SDK exception message
# gets redacted before it reaches an audit log or an error response.
_SECRET_PREFIXES = ("sk-", "pk-", "Bearer ", "ghp_", "AIza", "sk-ant-")


def mask_email(email: str) -> str:
    """"john@company.com" -> "j****@company.com" (docs §24 example)."""
    local, sep, domain = email.partition("@")
    if not sep:
        return "*" * len(email) if email else "****"
    visible = local[:1]
    stars = "*" * max(len(local) - 1, _EMAIL_MIN_MASK_STARS)
    return f"{visible}{stars}@{domain}"


def mask_token(value: str, *, keep: int = 4) -> str:
    """Keeps a short visible prefix, stars out the rest — "sk-abc123..." ->
    "sk-a***..." (docs §24 example: "sk-************************")."""
    if len(value) <= keep:
        return "*" * len(value)
    return value[:keep] + "*" * (len(value) - keep)


def mask_secrets_in_text(text: str) -> str:
    """Best-effort redaction of opaque secret-shaped substrings that may
    have leaked into free text (typically an external SDK's exception
    message echoing back part of the request, including an API key)."""
    masked = text
    for prefix in _SECRET_PREFIXES:
        pattern = re.compile(re.escape(prefix) + r"[A-Za-z0-9_\-]+")
        masked = pattern.sub(lambda match: mask_token(match.group(0), keep=len(prefix) + 1), masked)
    return masked
