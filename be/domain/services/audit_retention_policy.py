from datetime import datetime, timedelta, timezone

from domain.value_objects.audit import AuditEventType

# docs/07-security/03-audit-log.md §22 Retention Policy. None = Permanent
# (never purged). §22's table only names 6 of the 10 AuditEventType
# categories; the remaining 4 are mapped onto the closest listed category
# rather than inventing a new tier:
#   - AUTHORIZATION  -> paired with SECURITY (access-control violations are
#     security-sensitive, kept at the longer 5-year tier).
#   - VERSION, BUILDER -> paired with POLICY ("Policy Changes" = Permanent;
#     version restores and builder graph edits are part of the same policy
#     lifecycle).
#   - SYSTEM -> paired with ADMINISTRATION (uncategorized operational
#     events default to the conservative 5-year tier, same as admin
#     changes).
RETENTION_DAYS_BY_EVENT_TYPE: dict[AuditEventType, int | None] = {
    AuditEventType.AUTHENTICATION: 730,  # 2 years
    AuditEventType.AUTHORIZATION: 1825,  # 5 years (paired with SECURITY)
    AuditEventType.POLICY: None,  # Permanent
    AuditEventType.VERSION: None,  # Permanent (paired with POLICY)
    AuditEventType.BUILDER: None,  # Permanent (paired with POLICY)
    AuditEventType.AI: 730,  # 2 years
    AuditEventType.COMPLIANCE: None,  # Permanent
    AuditEventType.SECURITY: 1825,  # 5 years
    AuditEventType.ADMINISTRATION: 1825,  # 5 years
    AuditEventType.SYSTEM: 1825,  # 5 years (paired with ADMINISTRATION)
}


def retention_days_for(event_type: AuditEventType) -> int | None:
    return RETENTION_DAYS_BY_EVENT_TYPE[event_type]


def compute_cutoff(event_type: AuditEventType, *, now: datetime | None = None) -> datetime | None:
    """Returns the created_at cutoff below which entries of this event_type
    are eligible for archive-and-purge, or None if the category is
    Permanent and has no cutoff."""
    days = retention_days_for(event_type)
    if days is None:
        return None
    reference = now or datetime.now(timezone.utc)
    return reference - timedelta(days=days)
