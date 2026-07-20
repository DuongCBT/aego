from app.factory import _details_for
from domain.exceptions.errors import EntityNotFoundError, GraphValidationError, NotificationTemplateRenderError


def test_generic_domain_error_has_no_details():
    exc = EntityNotFoundError("Policy", "abc-123")
    assert _details_for(exc) == []


def test_graph_validation_error_details_are_the_issues_list():
    exc = GraphValidationError(["Node 'start' has no outgoing edge", "Cycle detected: A -> B -> A"])
    assert _details_for(exc) == ["Node 'start' has no outgoing edge", "Cycle detected: A -> B -> A"]


def test_notification_template_render_error_details_are_missing_variables():
    exc = NotificationTemplateRenderError(["policyName", "actorName"])
    assert _details_for(exc) == ["policyName", "actorName"]
