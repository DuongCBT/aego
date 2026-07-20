-- V12__audit_log_enrichment.sql
-- Brings audit_log up to the structure in docs/07-security/03-audit-log.md
-- §7 (Audit Event Structure): adds Workspace ID, Session ID, Event Type
-- (category), Status, IP Address, User Agent, Correlation ID. entity_type/
-- entity_id already serve as Resource Type/Resource ID (no change needed).

ALTER TABLE audit_log
    ADD COLUMN workspace_id   UUID REFERENCES workspaces (id),
    ADD COLUMN session_id     VARCHAR(64),
    ADD COLUMN event_type     VARCHAR(32) NOT NULL DEFAULT 'SYSTEM'
                              CONSTRAINT ck_audit_log_event_type
                              CHECK (event_type IN ('AUTHENTICATION', 'AUTHORIZATION', 'POLICY', 'VERSION',
                                                     'BUILDER', 'AI', 'COMPLIANCE', 'SECURITY',
                                                     'ADMINISTRATION', 'SYSTEM')),
    ADD COLUMN status         VARCHAR(16) NOT NULL DEFAULT 'SUCCESS'
                              CONSTRAINT ck_audit_log_status
                              CHECK (status IN ('SUCCESS', 'FAILED', 'DENIED', 'CANCELLED')),
    ADD COLUMN ip_address     VARCHAR(64),
    ADD COLUMN user_agent     TEXT,
    ADD COLUMN correlation_id VARCHAR(64);

-- Backfill workspace_id for any pre-existing rows from the acting user
-- (system-generated rows with user_id NULL stay NULL - there is nothing to
-- derive it from, same as they already behave today).
UPDATE audit_log
SET workspace_id = users.workspace_id
FROM users
WHERE audit_log.user_id = users.id
  AND audit_log.workspace_id IS NULL;

CREATE INDEX idx_audit_log_workspace ON audit_log (workspace_id);
CREATE INDEX idx_audit_log_event_type ON audit_log (event_type);
CREATE INDEX idx_audit_log_status ON audit_log (status);
CREATE INDEX idx_audit_log_correlation ON audit_log (correlation_id);
