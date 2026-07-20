-- V5__indexes.sql
-- Secondary indexes. PKs, unique constraints, and the partial-unique business
-- invariants were created with their tables (V1-V4); this migration adds the
-- read-path indexes from docs/05-database/03-index-strategy.md.

-- users ---------------------------------------------------------------------
CREATE INDEX idx_users_workspace ON users (workspace_id);
CREATE INDEX idx_users_workspace_full_name ON users (workspace_id, full_name);   -- user search
CREATE INDEX idx_users_preferences ON users USING gin (preferences);

-- workspaces ----------------------------------------------------------------
CREATE INDEX idx_workspaces_settings ON workspaces USING gin (settings);

-- junctions (PK covers the leading column; index the reverse lookups) --------
CREATE INDEX idx_user_roles_role ON user_roles (role_id);
CREATE INDEX idx_role_permissions_permission ON role_permissions (permission_id);

-- policies ------------------------------------------------------------------
-- "all active policies in a workspace" + list default sort (updated_at desc)
CREATE INDEX idx_policies_workspace_status ON policies (workspace_id, status) WHERE deleted_at IS NULL;
CREATE INDEX idx_policies_workspace_updated ON policies (workspace_id, updated_at DESC) WHERE deleted_at IS NULL;
CREATE INDEX idx_policies_owner ON policies (owner_id);

-- policy_versions -------------------------------------------------------------
-- (policy_id, version_number) lookups are covered by uq_policy_versions_policy_number.
CREATE INDEX idx_policy_versions_created_by ON policy_versions (created_by);
CREATE INDEX idx_policy_versions_status ON policy_versions (policy_id, status);

-- audit_log -------------------------------------------------------------------
CREATE INDEX idx_audit_user_created ON audit_log (user_id, created_at DESC);   -- user activity timeline
CREATE INDEX idx_audit_entity ON audit_log (entity_type, entity_id);           -- entity investigation
CREATE INDEX idx_audit_action ON audit_log (action);
CREATE INDEX idx_audit_created_at ON audit_log (created_at DESC);              -- global timeline / retention jobs
CREATE INDEX idx_audit_detail ON audit_log USING gin (detail);

-- compliance ------------------------------------------------------------------
CREATE INDEX idx_compliance_articles_keywords ON compliance_articles USING gin (keywords);
CREATE INDEX idx_compliance_controls_article ON compliance_controls (article_id);
CREATE INDEX idx_policy_compliance_version ON policy_compliance (policy_version_id);
CREATE INDEX idx_policy_compliance_article ON policy_compliance (compliance_article_id);
CREATE INDEX idx_policy_compliance_status ON policy_compliance (status);
CREATE INDEX idx_assessments_workspace_date ON compliance_assessments (workspace_id, assessment_date DESC);
CREATE INDEX idx_assessments_framework ON compliance_assessments (framework_id);
CREATE INDEX idx_gaps_assessment ON compliance_gaps (assessment_id);
CREATE INDEX idx_gaps_article ON compliance_gaps (article_id);
CREATE INDEX idx_gaps_severity ON compliance_gaps (severity);
