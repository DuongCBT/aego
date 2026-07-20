from domain.services.audit_event_classifier import classify
from domain.value_objects.audit import AuditEventType


def test_policy_entity_classified_as_policy():
    assert classify("Policy", "POLICY_CREATED") == AuditEventType.POLICY


def test_policy_version_entity_classified_as_version():
    assert classify("PolicyVersion", "VERSION_PUBLISHED") == AuditEventType.VERSION


def test_login_action_overrides_user_entity_default():
    # entity_type="User" would map to ADMINISTRATION by default, but LOGIN*
    # actions must win regardless of entity_type.
    assert classify("User", "LOGIN") == AuditEventType.AUTHENTICATION
    assert classify("User", "LOGOUT") == AuditEventType.AUTHENTICATION
    assert classify("User", "LOGIN_FAILED") == AuditEventType.AUTHENTICATION


def test_security_relevant_user_actions_classified_as_security():
    assert classify("User", "ACCOUNT_LOCKED") == AuditEventType.SECURITY
    assert classify("User", "LOGIN_BLOCKED_LOCKED") == AuditEventType.SECURITY
    assert classify("User", "TOKEN_REUSE_DETECTED") == AuditEventType.SECURITY


def test_permission_denied_classified_as_authorization():
    assert classify("Permission", "PERMISSION_DENIED") == AuditEventType.AUTHORIZATION


def test_plain_user_administration_action_uses_entity_default():
    assert classify("User", "USER_DISABLED") == AuditEventType.ADMINISTRATION


def test_ai_and_compliance_entities():
    assert classify("AIConversation", "AI_CHAT_MESSAGE") == AuditEventType.AI
    assert classify("RagDocument", "RAG_DOCUMENT_UPLOADED") == AuditEventType.AI
    assert classify("ComplianceAssessment", "ASSESSMENT_COMPLETED") == AuditEventType.COMPLIANCE


def test_file_entities_classified_as_security():
    assert classify("File", "FILE_UPLOADED") == AuditEventType.SECURITY
    assert classify("FileVersion", "FILE_DOWNLOADED") == AuditEventType.SECURITY


def test_unknown_entity_type_defaults_to_system():
    assert classify("SomethingNew", "DID_A_THING") == AuditEventType.SYSTEM
