-- V1__identity_and_workspace.sql
-- Identity & tenancy: workspaces, users, roles, permissions, junctions.
-- Source of truth: docs/05-database/02-table-design.md, docs/07-security/02-rbac.md

CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Shared trigger: keeps updated_at correct even for writes that bypass the ORM.
CREATE OR REPLACE FUNCTION set_updated_at() RETURNS trigger AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- ---------------------------------------------------------------------------
-- workspaces (tenant boundary; every business object belongs to exactly one)
-- ---------------------------------------------------------------------------
CREATE TABLE workspaces (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name         VARCHAR(255) NOT NULL,
    description  TEXT,
    status       VARCHAR(32) NOT NULL DEFAULT 'ACTIVE'
                 CONSTRAINT ck_workspaces_status CHECK (status IN ('ACTIVE', 'SUSPENDED')),
    settings     JSONB NOT NULL DEFAULT '{}'::jsonb,
    version      INTEGER NOT NULL DEFAULT 0,          -- optimistic lock
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by   UUID,                                 -- FK added below (circular with users)
    updated_by   UUID,
    deleted_at   TIMESTAMPTZ,                          -- soft delete
    deleted_by   UUID
);

-- Partial unique: a soft-deleted workspace releases its name for reuse.
CREATE UNIQUE INDEX uq_workspaces_name ON workspaces (name) WHERE deleted_at IS NULL;

CREATE TRIGGER trg_workspaces_updated_at
    BEFORE UPDATE ON workspaces FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- ---------------------------------------------------------------------------
-- users
-- ---------------------------------------------------------------------------
CREATE TABLE users (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id  UUID NOT NULL REFERENCES workspaces (id),
    username      VARCHAR(150) NOT NULL,
    email         VARCHAR(255) NOT NULL,
    full_name     VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,               -- Argon2id (docs/07-security)
    status        VARCHAR(32) NOT NULL DEFAULT 'ACTIVE'
                  CONSTRAINT ck_users_status CHECK (status IN ('ACTIVE', 'DISABLED')),
    last_login    TIMESTAMPTZ,
    preferences   JSONB NOT NULL DEFAULT '{}'::jsonb,
    version       INTEGER NOT NULL DEFAULT 0,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by    UUID REFERENCES users (id),
    updated_by    UUID REFERENCES users (id),
    deleted_at    TIMESTAMPTZ,
    deleted_by    UUID REFERENCES users (id)
);

CREATE UNIQUE INDEX uq_users_email ON users (email) WHERE deleted_at IS NULL;
CREATE UNIQUE INDEX uq_users_workspace_username ON users (workspace_id, username) WHERE deleted_at IS NULL;

CREATE TRIGGER trg_users_updated_at
    BEFORE UPDATE ON users FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- Close the circular audit-column references now that users exists.
ALTER TABLE workspaces
    ADD CONSTRAINT fk_workspaces_created_by_users FOREIGN KEY (created_by) REFERENCES users (id),
    ADD CONSTRAINT fk_workspaces_updated_by_users FOREIGN KEY (updated_by) REFERENCES users (id),
    ADD CONSTRAINT fk_workspaces_deleted_by_users FOREIGN KEY (deleted_by) REFERENCES users (id);

-- ---------------------------------------------------------------------------
-- roles / permissions (RBAC; permissions only ever reach users through roles)
-- ---------------------------------------------------------------------------
CREATE TABLE roles (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name        VARCHAR(100) NOT NULL UNIQUE,
    description TEXT,
    is_system   BOOLEAN NOT NULL DEFAULT FALSE,        -- built-in roles cannot be deleted
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by  UUID REFERENCES users (id),
    updated_by  UUID REFERENCES users (id)
);

CREATE TRIGGER trg_roles_updated_at
    BEFORE UPDATE ON roles FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TABLE permissions (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code        VARCHAR(100) NOT NULL UNIQUE,          -- dot notation: policy.read, ai.generate
    description TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Junction tables: composite PK instead of surrogate id (documented deviation
-- from the standard-columns rule; matches docs/05-database/02-table-design.md).
CREATE TABLE user_roles (
    user_id    UUID NOT NULL REFERENCES users (id),
    role_id    UUID NOT NULL REFERENCES roles (id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by UUID REFERENCES users (id),
    PRIMARY KEY (user_id, role_id)
);

CREATE TABLE role_permissions (
    role_id       UUID NOT NULL REFERENCES roles (id),
    permission_id UUID NOT NULL REFERENCES permissions (id),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by    UUID REFERENCES users (id),
    PRIMARY KEY (role_id, permission_id)
);
