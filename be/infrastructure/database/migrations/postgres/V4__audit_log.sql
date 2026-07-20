-- V4__audit_log.sql
-- Append-only audit trail. Immutability is a documented domain invariant
-- (docs/02-requirements/03-business-rules.md) and is enforced here at the DB
-- level with a trigger, not just by application convention.

CREATE TABLE audit_log (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     UUID REFERENCES users (id),   -- NULL for system-generated events
    entity_type VARCHAR(64) NOT NULL,
    entity_id   UUID,
    action      VARCHAR(64) NOT NULL,
    detail      JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE OR REPLACE FUNCTION audit_log_immutable() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'audit_log records are immutable (attempted %)', TG_OP;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_audit_log_immutable
    BEFORE UPDATE OR DELETE ON audit_log
    FOR EACH ROW EXECUTE FUNCTION audit_log_immutable();
