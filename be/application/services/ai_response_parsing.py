"""Shared response-parsing helpers used by every AI generation service.
Kept separate from prompt composition (domain/services/prompt_composer.py)
since this is about the OUTPUT side, not the request side."""

import json
from typing import Any

from domain.exceptions.errors import AIResponseParseError


def parse_json_response(content: str) -> dict[str, Any]:
    """Models frequently wrap JSON in ```json ... ``` fences even when asked
    not to - stripped defensively before parsing."""
    cleaned = content.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:]
        cleaned = cleaned.strip()
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise AIResponseParseError(f"Model response was not valid JSON: {exc}") from exc
    if not isinstance(parsed, dict):
        raise AIResponseParseError("Model response JSON was not an object")
    return parsed


def safe_confidence(value: Any) -> float | None:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return max(0.0, min(1.0, float(value)))
    return None
