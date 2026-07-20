import pytest

from domain.exceptions.errors import NotificationTemplateRenderError
from domain.services.notification_template_renderer import render_template


def test_renders_a_single_variable():
    assert render_template("Hello {{name}}!", {"name": "Alice"}) == "Hello Alice!"


def test_renders_multiple_variables():
    result = render_template("{{greeting}}, {{name}}!", {"greeting": "Hi", "name": "Bob"})
    assert result == "Hi, Bob!"


def test_text_with_no_placeholders_is_unchanged():
    assert render_template("Plain text", {}) == "Plain text"


def test_repeated_placeholder_substituted_every_occurrence():
    result = render_template("{{name}} met {{name}}", {"name": "Alice"})
    assert result == "Alice met Alice"


def test_missing_variable_raises():
    with pytest.raises(NotificationTemplateRenderError) as exc_info:
        render_template("Hello {{name}}!", {})
    assert "name" in exc_info.value.missing


def test_non_string_variable_is_stringified():
    assert render_template("Count: {{count}}", {"count": 5}) == "Count: 5"
