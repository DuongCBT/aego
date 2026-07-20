"""Infers the Event Type category (docs/07-security/03-audit-log.md §8) from
an audit record's entity_type/action. This lets AuditLog.record() default
event_type correctly for the ~20+ existing call sites across every module
without requiring each one to pass it explicitly - only entries that need a
category this table gets wrong, or a non-default status, touch the call
site directly."""

from domain.value_objects.audit import AuditEventType

_CATEGORY_BY_ENTITY_TYPE: dict[str, AuditEventType] = {
    "User": AuditEventType.ADMINISTRATION,
    "Role": AuditEventType.ADMINISTRATION,
    "Permission": AuditEventType.AUTHORIZATION,
    "Department": AuditEventType.ADMINISTRATION,
    "Workspace": AuditEventType.ADMINISTRATION,
    "Policy": AuditEventType.POLICY,
    "PolicyVersion": AuditEventType.VERSION,
    "BuilderGraph": AuditEventType.BUILDER,
    "AIConversation": AuditEventType.AI,
    "AISuggestion": AuditEventType.AI,
    "RagDocument": AuditEventType.AI,
    "RagQuery": AuditEventType.AI,
    "ComplianceAssessment": AuditEventType.COMPLIANCE,
    "ComplianceGap": AuditEventType.COMPLIANCE,
    "ComplianceEvidence": AuditEventType.COMPLIANCE,
    "ComplianceTemplate": AuditEventType.COMPLIANCE,
    "File": AuditEventType.SECURITY,
    "FileVersion": AuditEventType.SECURITY,
}

# Checked before the entity_type table, and before each other in this order:
# some actions need a category their entity_type alone wouldn't give (e.g.
# login/logout carry entity_type="User" but are AUTHENTICATION, not
# ADMINISTRATION; a security-relevant "User" event like ACCOUNT_LOCKED must
# outrank the generic ADMINISTRATION mapping for "User").
_CATEGORY_BY_ACTION_PREFIX: tuple[tuple[str, AuditEventType], ...] = (
    ("PERMISSION_DENIED", AuditEventType.AUTHORIZATION),
    ("TOKEN_REUSE_DETECTED", AuditEventType.SECURITY),
    ("ACCOUNT_LOCKED", AuditEventType.SECURITY),
    ("LOGIN_BLOCKED_LOCKED", AuditEventType.SECURITY),
    ("LOGIN", AuditEventType.AUTHENTICATION),
    ("LOGOUT", AuditEventType.AUTHENTICATION),
    ("TOKEN_", AuditEventType.AUTHENTICATION),
    ("SESSIONS_REVOKED", AuditEventType.AUTHENTICATION),
)


def classify(entity_type: str, action: str) -> AuditEventType:
    for prefix, category in _CATEGORY_BY_ACTION_PREFIX:
        if action.startswith(prefix):
            return category
    return _CATEGORY_BY_ENTITY_TYPE.get(entity_type, AuditEventType.SYSTEM)
