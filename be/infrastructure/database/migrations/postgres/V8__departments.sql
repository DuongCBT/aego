-- V8__departments.sql
-- Departments: workspace-scoped organizational units users belong to.
-- Backs the "Department" DLP condition dimension (docs/03-domain/01-domain-model.md
-- condition examples) and the User Management module.

CREATE TABLE departments (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id UUID NOT NULL REFERENCES workspaces (id),
    name         VARCHAR(255) NOT NULL,
    description  TEXT,
    version      INTEGER NOT NULL DEFAULT 0,          -- optimistic lock
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by   UUID REFERENCES users (id),
    updated_by   UUID REFERENCES users (id),
    deleted_at   TIMESTAMPTZ,
    deleted_by   UUID REFERENCES users (id)
);

-- Duplicate names forbidden within a workspace; soft delete releases the name.
CREATE UNIQUE INDEX uq_departments_workspace_name
    ON departments (workspace_id, name) WHERE deleted_at IS NULL;
CREATE INDEX idx_departments_workspace ON departments (workspace_id);

CREATE TRIGGER trg_departments_updated_at
    BEFORE UPDATE ON departments FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- Users optionally belong to one department of their workspace.
ALTER TABLE users ADD COLUMN department_id UUID REFERENCES departments (id);
CREATE INDEX idx_users_department ON users (department_id);
