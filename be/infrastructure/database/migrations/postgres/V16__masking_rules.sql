-- V16__masking_rules.sql
-- Masking Rule module: persisted, per-workspace, toggleable sensitive-data
-- masking rules for the Settings UI (pattern -> replacement, optional token
-- vault routing). Distinct from the Rule Engine's built-in read-only
-- SENSITIVE_DATA_PATTERNS/dictionary catalogs (no table, code constants) -
-- those are reference lists a Condition node can point at; this is a
-- mutable workspace resource with no prior backend counterpart at all.

CREATE TABLE masking_rules (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id    UUID NOT NULL REFERENCES workspaces (id),
    name            VARCHAR(255) NOT NULL,
    sensitive_type  VARCHAR(64) NOT NULL,
    pattern         TEXT NOT NULL,
    replacement     VARCHAR(255) NOT NULL,
    is_enabled      BOOLEAN NOT NULL DEFAULT TRUE,
    use_token_vault BOOLEAN NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by      UUID REFERENCES users (id),
    updated_by      UUID REFERENCES users (id)
);

CREATE TRIGGER trg_masking_rules_updated_at
    BEFORE UPDATE ON masking_rules FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE INDEX idx_masking_rules_workspace ON masking_rules (workspace_id);

-- ---------------------------------------------------------------------------
-- Masking Rule permission catalog (docs/07-security/02-rbac.md has no
-- Masking Rule section - same net-new gap as every other module this
-- session). Listing reuses the existing builder.read permission (same
-- router, same "view rule-engine config" concept as the sibling
-- pattern/dictionary catalog endpoints).
-- ---------------------------------------------------------------------------
INSERT INTO permissions (code, description) VALUES
    ('rule_engine.masking.manage', 'Create, update, delete, and toggle workspace masking rules')
ON CONFLICT (code) DO NOTHING;

INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id
FROM (VALUES
    ('Organization Administrator', 'rule_engine.masking.manage'),
    ('Security Engineer',          'rule_engine.masking.manage')
) AS m (role_name, permission_code)
JOIN roles r ON r.name = m.role_name
JOIN permissions p ON p.code = m.permission_code
ON CONFLICT DO NOTHING;
