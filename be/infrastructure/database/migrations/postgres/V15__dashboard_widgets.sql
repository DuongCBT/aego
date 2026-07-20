-- V15__dashboard_widgets.sql
-- Dashboard module: Widget (persisted, per-user configurable layout)
-- bullet. Chart/Statistic are rendering hints on each row (display_type),
-- not separate tables. Policy Health/Compliance Score/Recent Activity/Top
-- Risk/AI Usage (widget_type) are computed live by DashboardDataService
-- from existing Policy/Compliance/Audit Log data - no new tables needed
-- for them. Grounded in docs/01-product/01-product-overview.md (Dashboard
-- module scope) and docs/02-requirements/01-functional-requirements.md §7;
-- no dedicated Dashboard domain/API doc exists (same situation as RAG's
-- V10, File's V11, Notification's V13).

CREATE TABLE dashboard_widgets (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id UUID NOT NULL REFERENCES workspaces (id),
    user_id      UUID NOT NULL REFERENCES users (id),
    widget_type  VARCHAR(32) NOT NULL
                 CONSTRAINT ck_dashboard_widgets_widget_type
                 CHECK (widget_type IN ('POLICY_HEALTH', 'COMPLIANCE_SCORE', 'RECENT_ACTIVITY',
                                         'TOP_RISK', 'AI_USAGE')),
    display_type VARCHAR(16) NOT NULL
                 CONSTRAINT ck_dashboard_widgets_display_type
                 CHECK (display_type IN ('STATISTIC', 'CHART', 'LIST')),
    title        VARCHAR(255) NOT NULL,
    position     INTEGER NOT NULL DEFAULT 0,
    size         VARCHAR(16) NOT NULL DEFAULT 'MEDIUM'
                 CONSTRAINT ck_dashboard_widgets_size
                 CHECK (size IN ('SMALL', 'MEDIUM', 'LARGE')),
    config       JSONB NOT NULL DEFAULT '{}'::jsonb,
    is_visible   BOOLEAN NOT NULL DEFAULT TRUE,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by   UUID REFERENCES users (id),
    updated_by   UUID REFERENCES users (id)
);

CREATE TRIGGER trg_dashboard_widgets_updated_at
    BEFORE UPDATE ON dashboard_widgets FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE INDEX idx_dashboard_widgets_user ON dashboard_widgets (workspace_id, user_id, position);

-- ---------------------------------------------------------------------------
-- Dashboard permission catalog (docs/07-security/02-rbac.md has no
-- Dashboard section - same net-new gap as RAG/File/Notification/
-- audit.manage). dashboard.manage covers only a user's own widget layout
-- (personal preference, not a security-sensitive action like
-- audit.manage's retention purge), so - unlike audit.manage - every role
-- gets it, including Viewer.
-- ---------------------------------------------------------------------------
INSERT INTO permissions (code, description) VALUES
    ('dashboard.read',   'View the Executive Dashboard and its widgets'),
    ('dashboard.manage', 'Add, remove, reorder, and configure own dashboard widgets')
ON CONFLICT (code) DO NOTHING;

INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id
FROM (VALUES
    ('Organization Administrator', 'dashboard.read'),
    ('Organization Administrator', 'dashboard.manage'),
    ('Compliance Officer',         'dashboard.read'),
    ('Compliance Officer',         'dashboard.manage'),
    ('Security Engineer',          'dashboard.read'),
    ('Security Engineer',          'dashboard.manage'),
    ('Reviewer',                   'dashboard.read'),
    ('Reviewer',                   'dashboard.manage'),
    ('Auditor',                    'dashboard.read'),
    ('Auditor',                    'dashboard.manage'),
    ('Viewer',                     'dashboard.read'),
    ('Viewer',                     'dashboard.manage')
) AS m (role_name, permission_code)
JOIN roles r ON r.name = m.role_name
JOIN permissions p ON p.code = m.permission_code
ON CONFLICT DO NOTHING;
