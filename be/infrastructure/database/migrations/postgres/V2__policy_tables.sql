-- V2__policy_tables.sql
-- Policy aggregate metadata. Content (rules/builder graph/AI output) lives in
-- MongoDB and is referenced by document id only.
-- Source of truth: docs/05-database/02-table-design.md, 04-versioning.md

-- ---------------------------------------------------------------------------
-- policies (aggregate root; metadata only)
-- ---------------------------------------------------------------------------
CREATE TABLE policies (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id    UUID NOT NULL REFERENCES workspaces (id),
    name            VARCHAR(255) NOT NULL,
    description     TEXT,
    severity        VARCHAR(16) NOT NULL
                    CONSTRAINT ck_policies_severity
                    CHECK (severity IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    status          VARCHAR(16) NOT NULL DEFAULT 'DRAFT'
                    CONSTRAINT ck_policies_status
                    CHECK (status IN ('DRAFT', 'IN_REVIEW', 'APPROVED', 'ACTIVE', 'SUSPENDED', 'ARCHIVED')),
    current_version INTEGER NOT NULL DEFAULT 1
                    CONSTRAINT ck_policies_current_version CHECK (current_version >= 1),
    owner_id        UUID NOT NULL REFERENCES users (id),
    version         INTEGER NOT NULL DEFAULT 0,        -- optimistic lock
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by      UUID REFERENCES users (id),
    updated_by      UUID REFERENCES users (id),
    deleted_at      TIMESTAMPTZ,
    deleted_by      UUID REFERENCES users (id)
);

-- Duplicate names forbidden within a workspace; soft delete releases the name.
CREATE UNIQUE INDEX uq_policies_workspace_name
    ON policies (workspace_id, name) WHERE deleted_at IS NULL;

CREATE TRIGGER trg_policies_updated_at
    BEFORE UPDATE ON policies FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- ---------------------------------------------------------------------------
-- policy_versions (immutable snapshots; never updated after publish, never deleted)
-- ---------------------------------------------------------------------------
CREATE TABLE policy_versions (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    policy_id           UUID NOT NULL REFERENCES policies (id),
    version_number      INTEGER NOT NULL
                        CONSTRAINT ck_policy_versions_number CHECK (version_number >= 1),
    status              VARCHAR(16) NOT NULL DEFAULT 'DRAFT'
                        CONSTRAINT ck_policy_versions_status
                        CHECK (status IN ('DRAFT', 'REVIEW', 'APPROVED', 'PUBLISHED', 'ARCHIVED')),
    builder_document_id VARCHAR(64),   -- MongoDB builder_documents._id
    policy_document_id  VARCHAR(64),   -- MongoDB policy_documents._id
    ai_document_id      VARCHAR(64),   -- MongoDB ai_suggestions._id (nullable: manual versions)
    created_by          UUID NOT NULL REFERENCES users (id),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    published_at        TIMESTAMPTZ,
    CONSTRAINT uq_policy_versions_policy_number UNIQUE (policy_id, version_number)
);

-- Domain invariants enforced at DB level (docs/03-domain/02-policy-lifecycle.md):
-- a policy may have at most one editable Draft and at most one Published version.
CREATE UNIQUE INDEX uq_policy_versions_single_draft
    ON policy_versions (policy_id) WHERE status = 'DRAFT';
CREATE UNIQUE INDEX uq_policy_versions_single_published
    ON policy_versions (policy_id) WHERE status = 'PUBLISHED';
