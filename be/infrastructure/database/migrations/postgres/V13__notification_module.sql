-- V13__notification_module.sql
-- Notification module: no dedicated domain/API doc exists (same situation
-- as RAG's V10 and File's V11) - grounded instead in the scattered
-- references across docs/02-requirements/03-business-rules.md §17
-- (Notification Rules), docs/02-requirements/01-functional-requirements.md
-- §17 (In-App + Email now; Teams/Slack listed as "Future", implemented now
-- per this module's explicit scope), docs/03-domain/02-policy-lifecycle.md
-- §15 (Notification Events), and docs/05-database/08-redis-design.md §5
-- (notification fan-out - explicitly deferred there; this module uses a
-- durable Postgres queue instead, not Redis Streams).

-- ---------------------------------------------------------------------------
-- notification_templates (Template bullet). Workspace-scoped: v1 has no
-- shared global template catalog, each workspace manages its own.
-- ---------------------------------------------------------------------------
CREATE TABLE notification_templates (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id     UUID NOT NULL REFERENCES workspaces (id),
    code             VARCHAR(64) NOT NULL,
    channel          VARCHAR(16) NOT NULL
                     CONSTRAINT ck_notification_templates_channel
                     CHECK (channel IN ('EMAIL', 'TEAMS', 'SLACK', 'WEBHOOK', 'SYSTEM')),
    name             VARCHAR(255) NOT NULL,
    subject_template TEXT,
    body_template    TEXT NOT NULL,
    is_active        BOOLEAN NOT NULL DEFAULT TRUE,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by       UUID REFERENCES users (id),
    updated_by       UUID REFERENCES users (id),
    CONSTRAINT uq_notification_templates_workspace_code_channel UNIQUE (workspace_id, code, channel)
);

CREATE TRIGGER trg_notification_templates_updated_at
    BEFORE UPDATE ON notification_templates FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE INDEX idx_notification_templates_workspace ON notification_templates (workspace_id);

-- ---------------------------------------------------------------------------
-- notification_channel_configs (per-workspace integration endpoints for
-- Teams/Slack/Webhook - Email uses system-wide SMTP settings, same pattern
-- as AI provider credentials being system-level rather than per-workspace).
-- ---------------------------------------------------------------------------
CREATE TABLE notification_channel_configs (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id   UUID NOT NULL REFERENCES workspaces (id),
    channel        VARCHAR(16) NOT NULL
                   CONSTRAINT ck_notification_channel_configs_channel
                   CHECK (channel IN ('TEAMS', 'SLACK', 'WEBHOOK')),
    webhook_url    TEXT NOT NULL,
    extra_headers  JSONB NOT NULL DEFAULT '{}'::jsonb,
    is_active      BOOLEAN NOT NULL DEFAULT TRUE,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by     UUID REFERENCES users (id),
    updated_by     UUID REFERENCES users (id),
    CONSTRAINT uq_notification_channel_configs_workspace_channel UNIQUE (workspace_id, channel)
);

CREATE TRIGGER trg_notification_channel_configs_updated_at
    BEFORE UPDATE ON notification_channel_configs FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- ---------------------------------------------------------------------------
-- notifications (Queue + Retry bullets: durable queue table, one row per
-- notification attempt-group; status/retry_count/next_retry_at track the
-- delivery state machine).
-- ---------------------------------------------------------------------------
CREATE TABLE notifications (
    id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id       UUID NOT NULL REFERENCES workspaces (id),
    channel            VARCHAR(16) NOT NULL
                       CONSTRAINT ck_notifications_channel
                       CHECK (channel IN ('EMAIL', 'TEAMS', 'SLACK', 'WEBHOOK', 'SYSTEM')),
    recipient          VARCHAR(512) NOT NULL,
    recipient_user_id  UUID REFERENCES users (id),
    template_code      VARCHAR(64),
    subject            TEXT,
    body               TEXT NOT NULL,
    variables          JSONB NOT NULL DEFAULT '{}'::jsonb,
    status             VARCHAR(16) NOT NULL DEFAULT 'PENDING'
                       CONSTRAINT ck_notifications_status
                       CHECK (status IN ('PENDING', 'SENDING', 'SENT', 'FAILED', 'RETRYING', 'CANCELLED')),
    retry_count        INTEGER NOT NULL DEFAULT 0,
    max_retries        INTEGER NOT NULL DEFAULT 3,
    next_retry_at      TIMESTAMPTZ,
    last_error         TEXT,
    sent_at            TIMESTAMPTZ,
    read_at            TIMESTAMPTZ,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by         UUID REFERENCES users (id)
);

CREATE INDEX idx_notifications_workspace_status ON notifications (workspace_id, status);
CREATE INDEX idx_notifications_retry_due ON notifications (status, next_retry_at);
CREATE INDEX idx_notifications_recipient_user ON notifications (recipient_user_id);

-- ---------------------------------------------------------------------------
-- Notification permission catalog (docs/07-security/02-rbac.md has no
-- Notification section, same gap as RAG/File - net-new, dot-notation,
-- must stay in sync with be/domain/value_objects/permissions.py)
-- ---------------------------------------------------------------------------
INSERT INTO permissions (code, description) VALUES
    ('notification.read',   'View notifications and delivery status'),
    ('notification.send',   'Send/enqueue notifications'),
    ('notification.manage', 'Manage notification templates and channel configuration'),
    ('notification.retry',  'Manually retry or trigger retry processing for failed notifications')
ON CONFLICT (code) DO NOTHING;

INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id
FROM (VALUES
    ('Organization Administrator', 'notification.read'),
    ('Organization Administrator', 'notification.manage'),
    ('Compliance Officer',         'notification.read'),
    ('Compliance Officer',         'notification.send'),
    ('Security Engineer',          'notification.read'),
    ('Security Engineer',          'notification.send'),
    ('Security Engineer',          'notification.manage'),
    ('Security Engineer',          'notification.retry'),
    ('Reviewer',                   'notification.read'),
    ('Auditor',                    'notification.read'),
    ('Viewer',                     'notification.read')
) AS m (role_name, permission_code)
JOIN roles r ON r.name = m.role_name
JOIN permissions p ON p.code = m.permission_code
ON CONFLICT DO NOTHING;
