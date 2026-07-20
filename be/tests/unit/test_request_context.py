from infrastructure.observability.request_context import (
    RequestContext,
    get_request_context,
    new_correlation_id,
    reset_request_context,
    set_request_context,
    update_request_context,
)


def test_default_context_is_empty():
    context = get_request_context()
    assert context.correlation_id is None
    assert context.ip_address is None


def test_set_and_get_context():
    token = set_request_context(RequestContext(correlation_id="abc", ip_address="1.2.3.4"))
    try:
        context = get_request_context()
        assert context.correlation_id == "abc"
        assert context.ip_address == "1.2.3.4"
    finally:
        reset_request_context(token)


def test_update_context_preserves_untouched_fields():
    token = set_request_context(RequestContext(correlation_id="abc", ip_address="1.2.3.4"))
    try:
        update_request_context(session_id="sess-1")
        context = get_request_context()
        assert context.correlation_id == "abc"  # untouched
        assert context.ip_address == "1.2.3.4"  # untouched
        assert context.session_id == "sess-1"  # newly set
    finally:
        reset_request_context(token)


def test_reset_restores_previous_context():
    outer_token = set_request_context(RequestContext(correlation_id="outer"))
    inner_token = set_request_context(RequestContext(correlation_id="inner"))
    reset_request_context(inner_token)
    assert get_request_context().correlation_id == "outer"
    reset_request_context(outer_token)
    assert get_request_context().correlation_id is None


def test_new_correlation_id_is_unique_and_hex():
    first = new_correlation_id()
    second = new_correlation_id()
    assert first != second
    assert all(c in "0123456789abcdef" for c in first)
