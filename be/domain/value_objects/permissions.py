"""Permission code catalog. Must stay in sync with docs/07-security/02-rbac.md
(the authoritative RBAC spec) — dot-notation, one constant per row in its
permission tables. Codes not yet backed by a router are still declared here
so future routers reuse the same catalog instead of inventing new strings."""


class Permissions:
    # Policy (docs/07-security/02-rbac.md §7)
    POLICY_READ = "policy.read"
    POLICY_CREATE = "policy.create"
    POLICY_UPDATE = "policy.update"
    POLICY_DELETE = "policy.delete"
    POLICY_ACTIVATE = "policy.activate"
    POLICY_ARCHIVE = "policy.archive"
    POLICY_EXPORT = "policy.export"

    # Policy Version (§8)
    VERSION_READ = "version.read"
    VERSION_COMPARE = "version.compare"
    VERSION_RESTORE = "version.restore"
    VERSION_PUBLISH = "version.publish"

    # Builder (§9)
    BUILDER_READ = "builder.read"
    BUILDER_EDIT = "builder.edit"
    BUILDER_VALIDATE = "builder.validate"
    BUILDER_PUBLISH = "builder.publish"
    BUILDER_IMPORT = "builder.import"
    BUILDER_EXPORT = "builder.export"

    # Masking Rule (not in docs/07-security/02-rbac.md - same net-new gap
    # as every other module this session. Listing reuses builder.read
    # (same router, same "read the rule-engine config" concept as the
    # sibling pattern/dictionary catalog endpoints); only mutation gets its
    # own permission. Added by V16__masking_rules.sql.)
    RULE_ENGINE_MASKING_MANAGE = "rule_engine.masking.manage"

    # Approval (§10)
    APPROVAL_READ = "approval.read"
    APPROVAL_SUBMIT = "approval.submit"
    APPROVAL_APPROVE = "approval.approve"
    APPROVAL_REJECT = "approval.reject"

    # Compliance (§11)
    COMPLIANCE_READ = "compliance.read"
    COMPLIANCE_TEMPLATE_APPLY = "compliance.template.apply"
    COMPLIANCE_ASSESSMENT_CREATE = "compliance.assessment.create"
    COMPLIANCE_ASSESSMENT_READ = "compliance.assessment.read"
    COMPLIANCE_GAP_ANALYZE = "compliance.gap.analyze"

    # AI (§12)
    AI_CHAT = "ai.chat"
    AI_GENERATE = "ai.generate"
    AI_IMPROVE = "ai.improve"
    AI_EXPLAIN = "ai.explain"
    AI_GAP = "ai.gap"

    # RAG / Knowledge Base (not in docs/07-security/02-rbac.md - the RBAC
    # spec predates the RAG module. Net-new, added by
    # infrastructure/database/migrations/postgres/V10__rag_versioning_and_permissions.sql,
    # dot-notation matching every other section's shape.)
    RAG_READ = "rag.read"
    RAG_UPLOAD = "rag.upload"
    RAG_INDEX = "rag.index"
    RAG_DELETE = "rag.delete"

    # File (not in docs/07-security/02-rbac.md - same gap as RAG. Net-new,
    # added by infrastructure/database/migrations/postgres/V11__file_module.sql.)
    FILE_UPLOAD = "file.upload"
    FILE_READ = "file.read"
    FILE_DOWNLOAD = "file.download"
    FILE_DELETE = "file.delete"
    FILE_SHARE = "file.share"

    # Notification (not in docs/07-security/02-rbac.md - same gap as RAG/
    # File. Net-new, added by infrastructure/database/migrations/postgres/
    # V13__notification_module.sql.)
    NOTIFICATION_READ = "notification.read"
    NOTIFICATION_SEND = "notification.send"
    NOTIFICATION_MANAGE = "notification.manage"
    NOTIFICATION_RETRY = "notification.retry"

    # Audit (§13)
    AUDIT_READ = "audit.read"
    AUDIT_EXPORT = "audit.export"
    # Not in docs/07-security/02-rbac.md's §13 table (which predates
    # Retention). Net-new, same gap pattern as RAG/File/Notification, added
    # by V14__audit_retention_and_export.sql. Gates the retention purge
    # endpoint specifically - §24 says "Access should be read-only" for
    # viewing, so this is deliberately a narrower, separate permission from
    # audit.read/audit.export rather than folding purge into either of them.
    AUDIT_MANAGE = "audit.manage"

    # Dashboard (not in docs/07-security/02-rbac.md - same net-new gap as
    # RAG/File/Notification/Audit's audit.manage. Added by
    # V15__dashboard_widgets.sql.)
    DASHBOARD_READ = "dashboard.read"
    DASHBOARD_MANAGE = "dashboard.manage"

    # User (§14)
    USER_READ = "user.read"
    USER_CREATE = "user.create"
    USER_UPDATE = "user.update"
    USER_DISABLE = "user.disable"
    USER_DELETE = "user.delete"

    # Organization / Workspace (§15)
    ORGANIZATION_READ = "organization.read"
    ORGANIZATION_UPDATE = "organization.update"
    ORGANIZATION_SETTINGS = "organization.settings"

    # System (§16, reserved for System Administrator)
    SYSTEM_SETTINGS = "system.settings"
    SYSTEM_LOGS = "system.logs"
    SYSTEM_METRICS = "system.metrics"
    SYSTEM_ORGANIZATION_MANAGE = "system.organization.manage"
    SYSTEM_ROLE_MANAGE = "system.role.manage"
