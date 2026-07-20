"""Template (docs bullet): renders {{variable}} placeholders in a
notification's subject/body. Same {{var}} convention as domain/services/
prompt_composer.py, implemented as its own small function here rather than
importing that one - prompt rendering there is conceptually tied to the AI
module's prompt strategy, not notification templates, even though the
substitution mechanics happen to be identical."""

import re
from typing import Any

from domain.exceptions.errors import NotificationTemplateRenderError

_VARIABLE_PATTERN = re.compile(r"\{\{(\w+)\}\}")


def render_template(text: str, variables: dict[str, Any]) -> str:
    missing: set[str] = set()

    def _substitute(match: re.Match[str]) -> str:
        key = match.group(1)
        if key not in variables:
            missing.add(key)
            return match.group(0)
        return str(variables[key])

    rendered = _VARIABLE_PATTERN.sub(_substitute, text)
    if missing:
        raise NotificationTemplateRenderError(sorted(missing))
    return rendered
