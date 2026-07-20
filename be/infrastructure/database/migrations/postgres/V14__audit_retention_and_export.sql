-- V14__audit_retention_and_export.sql
-- Audit Module: Search/Export/Retention/Activity-view bullets. No new
-- tables - Audit Log storage, filtering, and event classification already
-- exist (V4, V12). Retention policy (docs/07-security/03-audit-log.md §22)
-- is a static code-level registry (domain/services/audit_retention_policy.py),
-- same simplification already made for Data Classification, so this
-- migration only adds the permission gating the retention purge endpoint.

-- ---------------------------------------------------------------------------
-- audit.manage: docs/07-security/02-rbac.md §13 predates Retention and has
-- no entry for it - same net-new gap as RAG/File/Notification. Deliberately
-- separate from audit.read/audit.export: §24 says viewing "should be
-- read-only", so the ability to trigger a destructive-looking (archive+
-- purge) operation is gated more narrowly.
-- ---------------------------------------------------------------------------
INSERT INTO permissions (code, description) VALUES
    ('audit.manage', 'Trigger audit log retention archive-and-purge')
ON CONFLICT (code) DO NOTHING;

INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id
FROM (VALUES
    ('Organization Administrator', 'audit.manage'),
    ('Security Engineer',          'audit.manage')
) AS m (role_name, permission_code)
JOIN roles r ON r.name = m.role_name
JOIN permissions p ON p.code = m.permission_code
ON CONFLICT DO NOTHING;
