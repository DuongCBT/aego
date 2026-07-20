-- AEGO PostgreSQL schema — variant of postgres_schema_full.sql for a plain
-- Postgres server WITHOUT the pgvector extension (no `vector`/`hnsw` support).
-- Hand-adapted from that file: rag_document_chunks.embedding is a plain
-- DOUBLE PRECISION[] array instead of VECTOR(1536), and there is no
-- `CREATE EXTENSION vector` / HNSW similarity index.
--
-- CAVEAT: infrastructure/repositories/postgres_rag_chunk_repository.py scores
-- semantic search with RagDocumentChunkModel.embedding.cosine_distance(...),
-- a pgvector-only SQLAlchemy method - it will raise at runtime against a
-- plain array column. This file only lets the *rest* of the schema (auth,
-- policies, compliance, audit, etc.) exist on a pgvector-less server; the
-- RAG module's vector similarity search will not work until either pgvector
-- is installed or that repository is changed to score similarity in Python.
--
-- Regenerate after postgres_schema_full.sql changes by re-diffing this file
-- against it (same V6 edits: drop the extension, drop the hnsw index, swap
-- the embedding column type). Apply with:
--   psql -h <host> -U <user> -d <db> -f postgres_schema_full_no_pgvector.sql

BEGIN;

CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> 0001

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
);;

INSERT INTO alembic_version (version_num) VALUES ('0001') RETURNING alembic_version.version_num;

-- Running upgrade 0001 -> 0002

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
    ON policy_versions (policy_id) WHERE status = 'PUBLISHED';;

UPDATE alembic_version SET version_num='0002' WHERE alembic_version.version_num = '0001';

-- Running upgrade 0002 -> 0003

-- V3__compliance_tables.sql
-- Compliance domain: Regulation -> Requirement (article) -> Control -> mapping
-- to policy versions, plus assessments and gaps.
-- Source of truth: docs/03-domain/03-compliance-domain.md, docs/05-database/01-erd.md

-- ---------------------------------------------------------------------------
-- compliance_frameworks (regulations: PDPL, GDPR, ISO 27001, NIST, ...)
-- Read-only for end users; maintained via seed/admin tooling.
-- ---------------------------------------------------------------------------
CREATE TABLE compliance_frameworks (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code           VARCHAR(64) NOT NULL UNIQUE,
    name           VARCHAR(255) NOT NULL,
    country        VARCHAR(64),
    version        VARCHAR(64),
    effective_date DATE,
    description    TEXT,
    source_url     TEXT,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TRIGGER trg_compliance_frameworks_updated_at
    BEFORE UPDATE ON compliance_frameworks FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- ---------------------------------------------------------------------------
-- compliance_articles (regulation requirements, e.g. "PDPL Article 18")
-- ---------------------------------------------------------------------------
CREATE TABLE compliance_articles (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    framework_id   UUID NOT NULL REFERENCES compliance_frameworks (id),
    article_number VARCHAR(64) NOT NULL,
    title          VARCHAR(512) NOT NULL,
    description    TEXT,
    priority       VARCHAR(16)
                   CONSTRAINT ck_compliance_articles_priority
                   CHECK (priority IS NULL OR priority IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    category       VARCHAR(128),
    keywords       TEXT[] NOT NULL DEFAULT '{}',
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_compliance_articles_framework_number UNIQUE (framework_id, article_number)
);

CREATE TRIGGER trg_compliance_articles_updated_at
    BEFORE UPDATE ON compliance_articles FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- ---------------------------------------------------------------------------
-- compliance_controls (technical controls satisfying one or more articles)
-- ---------------------------------------------------------------------------
CREATE TABLE compliance_controls (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    article_id          UUID NOT NULL REFERENCES compliance_articles (id),
    name                VARCHAR(255) NOT NULL,
    category            VARCHAR(16) NOT NULL
                        CONSTRAINT ck_compliance_controls_category
                        CHECK (category IN ('PREVENTIVE', 'DETECTIVE', 'CORRECTIVE', 'COMPENSATING')),
    severity            VARCHAR(16)
                        CONSTRAINT ck_compliance_controls_severity
                        CHECK (severity IS NULL OR severity IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    implementation_type VARCHAR(64),
    description         TEXT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TRIGGER trg_compliance_controls_updated_at
    BEFORE UPDATE ON compliance_controls FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- ---------------------------------------------------------------------------
-- policy_compliance (N:M resolver: which version satisfies which article).
-- Re-analysis appends a new row rather than mutating history, so there is
-- deliberately NO unique constraint on (policy_version_id, compliance_article_id).
-- ---------------------------------------------------------------------------
CREATE TABLE policy_compliance (
    id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    policy_version_id     UUID NOT NULL REFERENCES policy_versions (id),
    compliance_article_id UUID NOT NULL REFERENCES compliance_articles (id),
    status                VARCHAR(32) NOT NULL
                          CONSTRAINT ck_policy_compliance_status
                          CHECK (status IN ('COMPLIANT', 'PARTIALLY_COMPLIANT', 'NON_COMPLIANT', 'NOT_APPLICABLE')),
    confidence            NUMERIC(4, 3)
                          CONSTRAINT ck_policy_compliance_confidence
                          CHECK (confidence IS NULL OR (confidence >= 0 AND confidence <= 1)),
    recommendation        TEXT,
    created_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by            UUID REFERENCES users (id)
);

-- ---------------------------------------------------------------------------
-- compliance_assessments (point-in-time evaluation of a workspace vs a framework)
-- ---------------------------------------------------------------------------
CREATE TABLE compliance_assessments (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id    UUID NOT NULL REFERENCES workspaces (id),
    framework_id    UUID NOT NULL REFERENCES compliance_frameworks (id),
    assessment_date TIMESTAMPTZ NOT NULL DEFAULT now(),
    assessment_type VARCHAR(16) NOT NULL DEFAULT 'AUTOMATIC'
                    CONSTRAINT ck_compliance_assessments_type
                    CHECK (assessment_type IN ('AUTOMATIC', 'MANUAL', 'HYBRID')),
    score           NUMERIC(5, 2)
                    CONSTRAINT ck_compliance_assessments_score
                    CHECK (score IS NULL OR (score >= 0 AND score <= 100)),
    status          VARCHAR(32) NOT NULL DEFAULT 'RUNNING'
                    CONSTRAINT ck_compliance_assessments_status
                    CHECK (status IN ('RUNNING', 'COMPLETED', 'FAILED')),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by      UUID REFERENCES users (id)
);

CREATE TRIGGER trg_compliance_assessments_updated_at
    BEFORE UPDATE ON compliance_assessments FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- ---------------------------------------------------------------------------
-- compliance_gaps (missing controls/policies found by an assessment)
-- ---------------------------------------------------------------------------
CREATE TABLE compliance_gaps (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    assessment_id UUID NOT NULL REFERENCES compliance_assessments (id),
    article_id    UUID NOT NULL REFERENCES compliance_articles (id),
    severity      VARCHAR(16) NOT NULL
                  CONSTRAINT ck_compliance_gaps_severity
                  CHECK (severity IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    description   TEXT NOT NULL,
    status        VARCHAR(16) NOT NULL DEFAULT 'OPEN'
                  CONSTRAINT ck_compliance_gaps_status
                  CHECK (status IN ('OPEN', 'IN_PROGRESS', 'RESOLVED', 'ACCEPTED')),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TRIGGER trg_compliance_gaps_updated_at
    BEFORE UPDATE ON compliance_gaps FOR EACH ROW EXECUTE FUNCTION set_updated_at();;

UPDATE alembic_version SET version_num='0003' WHERE alembic_version.version_num = '0002';

-- Running upgrade 0003 -> 0004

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
    FOR EACH ROW EXECUTE FUNCTION audit_log_immutable();;

UPDATE alembic_version SET version_num='0004' WHERE alembic_version.version_num = '0003';

-- Running upgrade 0004 -> 0005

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
CREATE INDEX idx_gaps_severity ON compliance_gaps (severity);;

UPDATE alembic_version SET version_num='0005' WHERE alembic_version.version_num = '0004';

-- Running upgrade 0005 -> 0006

-- V6__vector_store.sql
-- RAG vector store — adapted here for a plain Postgres without pgvector.
-- No `CREATE EXTENSION vector`; embedding column below is a plain array,
-- and there is no ANN index over it (see file header CAVEAT).

-- ---------------------------------------------------------------------------
-- rag_documents (ingested knowledge sources; one row per logical document)
-- workspace_id NULL = shared/global regulatory corpus visible to all tenants.
-- ---------------------------------------------------------------------------
CREATE TABLE rag_documents (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id     UUID REFERENCES workspaces (id),
    title            VARCHAR(512) NOT NULL,
    source_type      VARCHAR(32) NOT NULL
                     CONSTRAINT ck_rag_documents_source_type
                     CHECK (source_type IN ('REGULATION', 'INTERNAL_POLICY', 'COMPLIANCE_TEMPLATE',
                                            'POLICY_HISTORY', 'ENTERPRISE_DOC')),
    framework_id     UUID REFERENCES compliance_frameworks (id),
    language         VARCHAR(16) NOT NULL DEFAULT 'en',
    document_version INTEGER NOT NULL DEFAULT 1,
    status           VARCHAR(16) NOT NULL DEFAULT 'ACTIVE'
                     CONSTRAINT ck_rag_documents_status
                     CHECK (status IN ('ACTIVE', 'SUPERSEDED', 'DELETED')),
    tags             TEXT[] NOT NULL DEFAULT '{}',
    metadata         JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by       UUID REFERENCES users (id)
);

CREATE TRIGGER trg_rag_documents_updated_at
    BEFORE UPDATE ON rag_documents FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE INDEX idx_rag_documents_workspace ON rag_documents (workspace_id);
CREATE INDEX idx_rag_documents_framework ON rag_documents (framework_id);
CREATE INDEX idx_rag_documents_source_type ON rag_documents (source_type);
CREATE INDEX idx_rag_documents_tags ON rag_documents USING gin (tags);

-- ---------------------------------------------------------------------------
-- rag_document_chunks (500-1000 token chunks, 10-20% overlap per RAG design)
-- Embedding dimension 1536 fits OpenAI text-embedding-3-small and comparable
-- models; switching models with another dimension requires a rebuild migration
-- (embedding_model/embedding_version columns exist to manage that rebuild).
-- ---------------------------------------------------------------------------
CREATE TABLE rag_document_chunks (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id       UUID NOT NULL REFERENCES rag_documents (id) ON DELETE CASCADE,
    workspace_id      UUID,                     -- denormalized from rag_documents for isolation filtering
    chunk_index       INTEGER NOT NULL,
    content           TEXT NOT NULL,
    token_count       INTEGER,
    keywords          TSVECTOR GENERATED ALWAYS AS (to_tsvector('simple', content)) STORED,
    embedding         DOUBLE PRECISION[],  -- plain array: no pgvector type/ANN index available
    embedding_model   VARCHAR(64) NOT NULL,
    embedding_version INTEGER NOT NULL DEFAULT 1,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_rag_chunks_document_index UNIQUE (document_id, chunk_index)
);

-- No vector similarity index here (pgvector's hnsw access method is
-- unavailable) - see file header CAVEAT.

-- Keyword leg of hybrid search (docs/08-ai/04-rag-design.md: keyword + vector + metadata).
CREATE INDEX idx_rag_chunks_keywords ON rag_document_chunks USING gin (keywords);
CREATE INDEX idx_rag_chunks_workspace ON rag_document_chunks (workspace_id);
CREATE INDEX idx_rag_chunks_document ON rag_document_chunks (document_id);;

UPDATE alembic_version SET version_num='0006' WHERE alembic_version.version_num = '0005';

-- Running upgrade 0006 -> 0007

-- V7__seed_reference_data.sql
-- Reference/seed data only (docs/05-database/05-migrations.md: roles,
-- permissions, compliance frameworks, default workspace - never business data).
-- Idempotent: every statement is ON CONFLICT DO NOTHING.
--
-- NOTE: no user is seeded. Passwords are Argon2id-hashed at the application
-- layer; create the first administrator with the bootstrap script (follow-up),
-- never by inserting a hash literal here.

-- ---------------------------------------------------------------------------
-- Built-in roles (docs/07-security/02-rbac.md §5; is_system = cannot be deleted)
-- ---------------------------------------------------------------------------
INSERT INTO roles (name, description, is_system) VALUES
    ('System Administrator',       'Manage platform, organizations, and system settings', TRUE),
    ('Organization Administrator', 'Manage organization settings, users, and roles',       TRUE),
    ('Compliance Officer',         'Create policies, manage templates, submit for review', TRUE),
    ('Security Engineer',          'Design DLP rules, use Policy Builder, test policies',  TRUE),
    ('Reviewer',                   'Review, approve, or reject policies',                  TRUE),
    ('Auditor',                    'View audit logs and policy history, export reports',   TRUE),
    ('Viewer',                     'Read-only access',                                     TRUE)
ON CONFLICT (name) DO NOTHING;

-- ---------------------------------------------------------------------------
-- Permission catalog (docs/07-security/02-rbac.md §7-§16, dot notation).
-- Must stay in sync with be/domain/value_objects/permissions.py.
-- ---------------------------------------------------------------------------
INSERT INTO permissions (code, description) VALUES
    ('policy.read',                  'View policies'),
    ('policy.create',                'Create policies'),
    ('policy.update',                'Edit draft policies'),
    ('policy.delete',                'Soft delete draft policies'),
    ('policy.activate',              'Activate approved policies'),
    ('policy.archive',               'Archive policies'),
    ('policy.export',                'Export policies'),
    ('version.read',                 'View versions'),
    ('version.compare',              'Compare versions'),
    ('version.restore',              'Restore historical version'),
    ('version.publish',              'Publish draft version'),
    ('builder.read',                 'View Builder'),
    ('builder.edit',                 'Edit Builder'),
    ('builder.validate',             'Validate graph'),
    ('builder.publish',              'Submit Builder changes'),
    ('builder.import',               'Import Builder'),
    ('builder.export',               'Export Builder'),
    ('approval.read',                'View approval requests'),
    ('approval.submit',              'Submit for review'),
    ('approval.approve',             'Approve policy'),
    ('approval.reject',              'Reject policy'),
    ('compliance.read',              'View compliance information'),
    ('compliance.template.apply',    'Apply templates'),
    ('compliance.assessment.create', 'Create assessments'),
    ('compliance.assessment.read',   'View assessments'),
    ('compliance.gap.analyze',       'Perform gap analysis'),
    ('ai.chat',                      'Chat with AI'),
    ('ai.generate',                  'Generate policies'),
    ('ai.improve',                   'Improve policy'),
    ('ai.explain',                   'Explain regulations'),
    ('ai.gap',                       'AI gap analysis'),
    ('audit.read',                   'View audit logs'),
    ('audit.export',                 'Export audit logs'),
    ('user.read',                    'View users'),
    ('user.create',                  'Create users'),
    ('user.update',                  'Update users'),
    ('user.disable',                 'Disable users'),
    ('user.delete',                  'Delete users'),
    ('organization.read',            'View organization'),
    ('organization.update',          'Update organization'),
    ('organization.settings',        'Manage settings'),
    ('system.settings',              'Manage system settings'),
    ('system.logs',                  'View system logs'),
    ('system.metrics',               'View system metrics'),
    ('system.organization.manage',   'Manage organizations'),
    ('system.role.manage',           'Manage roles')
ON CONFLICT (code) DO NOTHING;

-- ---------------------------------------------------------------------------
-- Role-permission matrix (docs/07-security/02-rbac.md §17 rows as given;
-- remaining cells extrapolated from the §5 role responsibilities).
-- ---------------------------------------------------------------------------

-- System Administrator: every permission.
INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id
FROM roles r CROSS JOIN permissions p
WHERE r.name = 'System Administrator'
ON CONFLICT DO NOTHING;

INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id
FROM (VALUES
    -- Organization Administrator
    ('Organization Administrator', 'policy.read'),
    ('Organization Administrator', 'policy.create'),
    ('Organization Administrator', 'policy.update'),
    ('Organization Administrator', 'policy.delete'),
    ('Organization Administrator', 'policy.activate'),
    ('Organization Administrator', 'policy.archive'),
    ('Organization Administrator', 'policy.export'),
    ('Organization Administrator', 'version.read'),
    ('Organization Administrator', 'version.compare'),
    ('Organization Administrator', 'version.restore'),
    ('Organization Administrator', 'builder.read'),
    ('Organization Administrator', 'approval.read'),
    ('Organization Administrator', 'compliance.read'),
    ('Organization Administrator', 'compliance.assessment.read'),
    ('Organization Administrator', 'ai.chat'),
    ('Organization Administrator', 'audit.read'),
    ('Organization Administrator', 'audit.export'),
    ('Organization Administrator', 'user.read'),
    ('Organization Administrator', 'user.create'),
    ('Organization Administrator', 'user.update'),
    ('Organization Administrator', 'user.disable'),
    ('Organization Administrator', 'user.delete'),
    ('Organization Administrator', 'organization.read'),
    ('Organization Administrator', 'organization.update'),
    ('Organization Administrator', 'organization.settings'),
    -- Compliance Officer
    ('Compliance Officer', 'policy.read'),
    ('Compliance Officer', 'policy.create'),
    ('Compliance Officer', 'policy.update'),
    ('Compliance Officer', 'policy.delete'),
    ('Compliance Officer', 'policy.export'),
    ('Compliance Officer', 'version.read'),
    ('Compliance Officer', 'version.compare'),
    ('Compliance Officer', 'version.restore'),
    ('Compliance Officer', 'builder.read'),
    ('Compliance Officer', 'builder.export'),
    ('Compliance Officer', 'approval.read'),
    ('Compliance Officer', 'approval.submit'),
    ('Compliance Officer', 'compliance.read'),
    ('Compliance Officer', 'compliance.template.apply'),
    ('Compliance Officer', 'compliance.assessment.create'),
    ('Compliance Officer', 'compliance.assessment.read'),
    ('Compliance Officer', 'compliance.gap.analyze'),
    ('Compliance Officer', 'ai.chat'),
    ('Compliance Officer', 'ai.generate'),
    ('Compliance Officer', 'ai.improve'),
    ('Compliance Officer', 'ai.explain'),
    ('Compliance Officer', 'ai.gap'),
    -- Security Engineer
    ('Security Engineer', 'policy.read'),
    ('Security Engineer', 'policy.create'),
    ('Security Engineer', 'policy.update'),
    ('Security Engineer', 'policy.delete'),
    ('Security Engineer', 'policy.export'),
    ('Security Engineer', 'version.read'),
    ('Security Engineer', 'version.compare'),
    ('Security Engineer', 'version.restore'),
    ('Security Engineer', 'builder.read'),
    ('Security Engineer', 'builder.edit'),
    ('Security Engineer', 'builder.validate'),
    ('Security Engineer', 'builder.publish'),
    ('Security Engineer', 'builder.import'),
    ('Security Engineer', 'builder.export'),
    ('Security Engineer', 'approval.read'),
    ('Security Engineer', 'approval.submit'),
    ('Security Engineer', 'compliance.read'),
    ('Security Engineer', 'compliance.assessment.read'),
    ('Security Engineer', 'ai.chat'),
    ('Security Engineer', 'ai.generate'),
    ('Security Engineer', 'ai.improve'),
    ('Security Engineer', 'ai.explain'),
    ('Security Engineer', 'ai.gap'),
    -- Reviewer
    ('Reviewer', 'policy.read'),
    ('Reviewer', 'policy.activate'),
    ('Reviewer', 'version.read'),
    ('Reviewer', 'version.compare'),
    ('Reviewer', 'version.publish'),
    ('Reviewer', 'builder.read'),
    ('Reviewer', 'approval.read'),
    ('Reviewer', 'approval.approve'),
    ('Reviewer', 'approval.reject'),
    ('Reviewer', 'compliance.read'),
    ('Reviewer', 'compliance.assessment.read'),
    ('Reviewer', 'ai.chat'),
    ('Reviewer', 'ai.explain'),
    -- Auditor
    ('Auditor', 'policy.read'),
    ('Auditor', 'policy.export'),
    ('Auditor', 'version.read'),
    ('Auditor', 'version.compare'),
    ('Auditor', 'builder.read'),
    ('Auditor', 'compliance.read'),
    ('Auditor', 'compliance.assessment.read'),
    ('Auditor', 'audit.read'),
    ('Auditor', 'audit.export'),
    -- Viewer
    ('Viewer', 'policy.read'),
    ('Viewer', 'version.read'),
    ('Viewer', 'builder.read'),
    ('Viewer', 'compliance.read')
) AS m (role_name, permission_code)
JOIN roles r ON r.name = m.role_name
JOIN permissions p ON p.code = m.permission_code
ON CONFLICT DO NOTHING;

-- ---------------------------------------------------------------------------
-- Compliance frameworks (docs/03-domain/03-compliance-domain.md + README)
-- ---------------------------------------------------------------------------
INSERT INTO compliance_frameworks (code, name, country, version, effective_date, description) VALUES
    ('PDPL_VN',  'Vietnam Personal Data Protection (Nghị định 13/2023/NĐ-CP)', 'VN', '13/2023', DATE '2023-07-01',
     'Vietnam decree on personal data protection'),
    ('GDPR',     'General Data Protection Regulation',                          'EU', '2016/679', DATE '2018-05-25',
     'EU regulation on data protection and privacy'),
    ('ISO_27001','ISO/IEC 27001 Information Security Management',              NULL, '2022',     DATE '2022-10-25',
     'International standard for information security management systems'),
    ('NIST_CSF', 'NIST Cybersecurity Framework',                                'US', '2.0',      DATE '2024-02-26',
     'US framework for managing cybersecurity risk'),
    ('PCI_DSS',  'Payment Card Industry Data Security Standard',                NULL, '4.0',      DATE '2022-03-31',
     'Security standard for organizations handling card data'),
    ('HIPAA',    'Health Insurance Portability and Accountability Act',         'US', '1996',     DATE '2003-04-14',
     'US regulation for protected health information')
ON CONFLICT (code) DO NOTHING;

-- ---------------------------------------------------------------------------
-- Default workspace
-- ---------------------------------------------------------------------------
INSERT INTO workspaces (name, description, status)
VALUES ('Default Workspace', 'Initial workspace created by seed migration', 'ACTIVE')
ON CONFLICT (name) WHERE deleted_at IS NULL DO NOTHING;;

UPDATE alembic_version SET version_num='0007' WHERE alembic_version.version_num = '0006';

-- Running upgrade 0007 -> 0008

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
CREATE INDEX idx_users_department ON users (department_id);;

UPDATE alembic_version SET version_num='0008' WHERE alembic_version.version_num = '0007';

-- Running upgrade 0008 -> 0009

-- V9__compliance_templates_and_evidence.sql
-- Compliance Template (+ its rules and covered-requirement mapping) and
-- Compliance Evidence, both documented in docs/03-domain/03-compliance-domain.md
-- (§8, §12) and docs/06-api/06-compliance-api.md (§10-12, §19-20) but not
-- yet present after V3__compliance_tables.sql.

-- ---------------------------------------------------------------------------
-- compliance_templates (reusable implementation blueprint; immutable once
-- PUBLISHED per docs/03-domain/03-compliance-domain.md §8)
-- ---------------------------------------------------------------------------
CREATE TABLE compliance_templates (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name        VARCHAR(255) NOT NULL,
    version     INTEGER NOT NULL DEFAULT 1,
    status      VARCHAR(16) NOT NULL DEFAULT 'DRAFT'
                CONSTRAINT ck_compliance_templates_status
                CHECK (status IN ('DRAFT', 'PUBLISHED', 'ARCHIVED')),
    industry    VARCHAR(128),
    description TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by  UUID REFERENCES users (id),
    updated_by  UUID REFERENCES users (id)
);

CREATE TRIGGER trg_compliance_templates_updated_at
    BEFORE UPDATE ON compliance_templates FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- ---------------------------------------------------------------------------
-- compliance_template_articles ("Covered Requirements": which articles this
-- template's controls implement — docs/06-api/06-compliance-api.md §11)
-- ---------------------------------------------------------------------------
CREATE TABLE compliance_template_articles (
    template_id UUID NOT NULL REFERENCES compliance_templates (id),
    article_id  UUID NOT NULL REFERENCES compliance_articles (id),
    PRIMARY KEY (template_id, article_id)
);

-- ---------------------------------------------------------------------------
-- compliance_template_rules (Template -> Policy Rules -> Conditions -> Actions,
-- docs/03-domain/03-compliance-domain.md §8). Deliberately reuses the same
-- condition/action vocabulary as the Builder/Rule Engine modules
-- (domain/value_objects/builder.py) rather than inventing a parallel one, so
-- "Apply Template" can compile each row straight into a Builder graph node.
-- ---------------------------------------------------------------------------
CREATE TABLE compliance_template_rules (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    template_id     UUID NOT NULL REFERENCES compliance_templates (id),
    name            VARCHAR(255) NOT NULL,
    field           VARCHAR(128) NOT NULL,
    operator        VARCHAR(32) NOT NULL,
    value           TEXT NOT NULL,
    data_type       VARCHAR(32) NOT NULL,
    action_kind     VARCHAR(32) NOT NULL,
    action_config   JSONB NOT NULL DEFAULT '{}'::jsonb,
    priority        INTEGER NOT NULL DEFAULT 100,
    display_order   INTEGER NOT NULL DEFAULT 0,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_compliance_template_rules_template ON compliance_template_rules (template_id);

-- ---------------------------------------------------------------------------
-- compliance_evidence (proof of compliance; immutable after submission —
-- docs/03-domain/03-compliance-domain.md §12, docs/06-api/06-compliance-api.md §30)
-- ---------------------------------------------------------------------------
CREATE TABLE compliance_evidence (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id  UUID NOT NULL REFERENCES workspaces (id),
    assessment_id UUID REFERENCES compliance_assessments (id),
    evidence_type VARCHAR(16) NOT NULL
                  CONSTRAINT ck_compliance_evidence_type
                  CHECK (evidence_type IN ('AUTOMATIC', 'MANUAL')),
    title         VARCHAR(255) NOT NULL,
    description   TEXT,
    file_name     VARCHAR(255),
    content_type  VARCHAR(128),
    size_bytes    BIGINT,
    storage_path  TEXT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by    UUID REFERENCES users (id),
    deleted_at    TIMESTAMPTZ,
    deleted_by    UUID REFERENCES users (id)
);

CREATE INDEX idx_compliance_evidence_workspace ON compliance_evidence (workspace_id);
CREATE INDEX idx_compliance_evidence_assessment ON compliance_evidence (assessment_id);;

UPDATE alembic_version SET version_num='0009' WHERE alembic_version.version_num = '0008';

-- Running upgrade 0009 -> 0010

-- V10__rag_versioning_and_permissions.sql
-- Two additive changes for the RAG module (docs/08-ai/04-rag-design.md):
--
-- 1. rag_documents gains the columns needed for Document Upload (original
--    file reference), Background Indexing (pipeline status) and Versioning
--    (explicit supersession link) - none of these existed in V6, which only
--    modeled the already-extracted/chunked state.
-- 2. A new "RAG / Knowledge Base" permission section. docs/07-security/
--    02-rbac.md predates the RAG module and defines no codes for it at all
--    (unlike every other module so far, which always had at least a partial
--    match to reuse) - these are net-new, dot-notation, mirroring the shape
--    of every existing section. Must stay in sync with
--    be/domain/value_objects/permissions.py.

-- ---------------------------------------------------------------------------
-- rag_documents: upload/versioning/indexing columns
-- ---------------------------------------------------------------------------
ALTER TABLE rag_documents
    ADD COLUMN supersedes_document_id UUID REFERENCES rag_documents (id),
    ADD COLUMN indexing_status        VARCHAR(16) NOT NULL DEFAULT 'PENDING'
                                       CONSTRAINT ck_rag_documents_indexing_status
                                       CHECK (indexing_status IN
                                              ('PENDING', 'CHUNKING', 'EMBEDDING', 'COMPLETED', 'FAILED')),
    ADD COLUMN indexing_error         TEXT,
    ADD COLUMN original_file_name     VARCHAR(512),
    ADD COLUMN original_content_type  VARCHAR(128),
    ADD COLUMN original_storage_path  TEXT;

CREATE INDEX idx_rag_documents_supersedes ON rag_documents (supersedes_document_id);
CREATE INDEX idx_rag_documents_indexing_status ON rag_documents (indexing_status);

-- ---------------------------------------------------------------------------
-- RAG permission catalog
-- ---------------------------------------------------------------------------
INSERT INTO permissions (code, description) VALUES
    ('rag.read',   'Search and read knowledge base documents'),
    ('rag.upload', 'Upload knowledge base documents'),
    ('rag.index',  'Trigger (re)indexing of a knowledge base document'),
    ('rag.delete', 'Delete knowledge base documents')
ON CONFLICT (code) DO NOTHING;

-- Same role shape as the Compliance section (V7): System Admin gets
-- everything via the existing CROSS JOIN seed; Compliance Officer and
-- Security Engineer curate the knowledge base; everyone else with
-- compliance.read also gets rag.read (knowledge retrieval backs every AI
-- capability, docs/08-ai/04-rag-design.md §29: "reusable across all AI
-- capabilities").
INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id
FROM (VALUES
    ('Organization Administrator', 'rag.read'),
    ('Compliance Officer',         'rag.read'),
    ('Compliance Officer',         'rag.upload'),
    ('Compliance Officer',         'rag.index'),
    ('Compliance Officer',         'rag.delete'),
    ('Security Engineer',          'rag.read'),
    ('Security Engineer',          'rag.upload'),
    ('Security Engineer',          'rag.index'),
    ('Reviewer',                   'rag.read'),
    ('Auditor',                    'rag.read'),
    ('Viewer',                     'rag.read')
) AS m (role_name, permission_code)
JOIN roles r ON r.name = m.role_name
JOIN permissions p ON p.code = m.permission_code
ON CONFLICT DO NOTHING;;

UPDATE alembic_version SET version_num='0010' WHERE alembic_version.version_num = '0009';

-- Running upgrade 0010 -> 0011

-- V11__file_module.sql
-- Generic File Management module (docs/07-security/01-security-model.md §17
-- 'File Upload Security': virus scanned, type validated, size validated,
-- parsed safely, stored securely). No dedicated domain/API doc exists for
-- this module (same situation as RAG's V10) - schema and permissions are
-- new, following the shape of every other module.
--
-- Distinct from compliance_evidence (V9) and rag_documents (V6): those are
-- purpose-built for their own workflows (assessment evidence, knowledge
-- base ingestion). This is the general-purpose file identity + version
-- history + ACL used for any other file attachment in the platform.

-- ---------------------------------------------------------------------------
-- files (stable identity; content lives in file_versions)
-- ---------------------------------------------------------------------------
CREATE TABLE files (
    id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id       UUID NOT NULL REFERENCES workspaces (id),
    file_name          VARCHAR(512) NOT NULL,
    category           VARCHAR(32) NOT NULL DEFAULT 'OTHER'
                       CONSTRAINT ck_files_category
                       CHECK (category IN ('ATTACHMENT', 'EVIDENCE', 'RAG_DOCUMENT', 'EXPORT', 'AVATAR', 'OTHER')),
    is_shared          BOOLEAN NOT NULL DEFAULT TRUE,  -- FALSE = ACL-only via file_permissions
    current_version_id UUID,                           -- FK added below (file_versions doesn't exist yet)
    tags               TEXT[] NOT NULL DEFAULT '{}',
    metadata           JSONB NOT NULL DEFAULT '{}'::jsonb,
    version            INTEGER NOT NULL DEFAULT 0,      -- optimistic lock (CLAUDE.md DB rules)
    created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by         UUID REFERENCES users (id),
    updated_by         UUID REFERENCES users (id),
    deleted_at         TIMESTAMPTZ,
    deleted_by         UUID REFERENCES users (id)
);

CREATE TRIGGER trg_files_updated_at
    BEFORE UPDATE ON files FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE INDEX idx_files_workspace ON files (workspace_id);
CREATE INDEX idx_files_category ON files (category);
CREATE INDEX idx_files_tags ON files USING gin (tags);

-- ---------------------------------------------------------------------------
-- file_versions (immutable per-upload snapshot: content, scan, OCR state)
-- ---------------------------------------------------------------------------
CREATE TABLE file_versions (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    file_id             UUID NOT NULL REFERENCES files (id),
    version_number      INTEGER NOT NULL,
    storage_path        TEXT NOT NULL,
    original_file_name  VARCHAR(512) NOT NULL,
    content_type        VARCHAR(128),
    size_bytes          BIGINT NOT NULL,
    checksum_sha256     VARCHAR(64) NOT NULL,
    scan_status         VARCHAR(16) NOT NULL DEFAULT 'PENDING'
                        CONSTRAINT ck_file_versions_scan_status
                        CHECK (scan_status IN ('PENDING', 'CLEAN', 'INFECTED', 'SCAN_FAILED')),
    scan_engine         VARCHAR(64),
    scan_error          TEXT,
    scanned_at          TIMESTAMPTZ,
    ocr_status          VARCHAR(16) NOT NULL DEFAULT 'NOT_APPLICABLE'
                        CONSTRAINT ck_file_versions_ocr_status
                        CHECK (ocr_status IN ('NOT_APPLICABLE', 'PENDING', 'COMPLETED', 'FAILED')),
    ocr_engine          VARCHAR(64),
    ocr_text            TEXT,
    ocr_error           TEXT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by          UUID REFERENCES users (id),
    CONSTRAINT uq_file_versions_file_number UNIQUE (file_id, version_number)
);

CREATE INDEX idx_file_versions_file ON file_versions (file_id);

-- Deferred FK (files.current_version_id -> file_versions.id): same
-- chicken-and-egg pattern as AuditColumnsMixin's use_alter for the
-- workspaces <-> users cycle.
ALTER TABLE files
    ADD CONSTRAINT fk_files_current_version
    FOREIGN KEY (current_version_id) REFERENCES file_versions (id);

-- ---------------------------------------------------------------------------
-- file_permissions (fine-grained ACL on top of the coarse file.* RBAC
-- codes - only consulted when files.is_shared = FALSE)
-- ---------------------------------------------------------------------------
CREATE TABLE file_permissions (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    file_id        UUID NOT NULL REFERENCES files (id),
    principal_type VARCHAR(16) NOT NULL
                   CONSTRAINT ck_file_permissions_principal_type
                   CHECK (principal_type IN ('USER', 'ROLE')),
    principal_id   UUID NOT NULL,
    access_level   VARCHAR(16) NOT NULL
                   CONSTRAINT ck_file_permissions_access_level
                   CHECK (access_level IN ('READ', 'WRITE', 'OWNER')),
    granted_by     UUID REFERENCES users (id),
    granted_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_file_permissions_principal UNIQUE (file_id, principal_type, principal_id)
);

CREATE INDEX idx_file_permissions_file ON file_permissions (file_id);
CREATE INDEX idx_file_permissions_principal ON file_permissions (principal_type, principal_id);

-- ---------------------------------------------------------------------------
-- File permission catalog (docs/07-security/02-rbac.md has no File section,
-- same gap as RAG's V10 - net-new, dot-notation, must stay in sync with
-- be/domain/value_objects/permissions.py)
-- ---------------------------------------------------------------------------
INSERT INTO permissions (code, description) VALUES
    ('file.upload',   'Upload files and new file versions'),
    ('file.read',     'View file metadata'),
    ('file.download', 'Download file content'),
    ('file.delete',   'Delete files'),
    ('file.share',    'Manage file access permissions')
ON CONFLICT (code) DO NOTHING;

INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id
FROM (VALUES
    ('Organization Administrator', 'file.read'),
    ('Organization Administrator', 'file.download'),
    ('Compliance Officer',         'file.upload'),
    ('Compliance Officer',         'file.read'),
    ('Compliance Officer',         'file.download'),
    ('Compliance Officer',         'file.delete'),
    ('Compliance Officer',         'file.share'),
    ('Security Engineer',          'file.upload'),
    ('Security Engineer',          'file.read'),
    ('Security Engineer',          'file.download'),
    ('Security Engineer',          'file.share'),
    ('Reviewer',                   'file.read'),
    ('Reviewer',                   'file.download'),
    ('Auditor',                    'file.read'),
    ('Auditor',                    'file.download'),
    ('Viewer',                     'file.read')
) AS m (role_name, permission_code)
JOIN roles r ON r.name = m.role_name
JOIN permissions p ON p.code = m.permission_code
ON CONFLICT DO NOTHING;;

UPDATE alembic_version SET version_num='0011' WHERE alembic_version.version_num = '0010';

-- Running upgrade 0011 -> 0012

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
CREATE INDEX idx_audit_log_correlation ON audit_log (correlation_id);;

UPDATE alembic_version SET version_num='0012' WHERE alembic_version.version_num = '0011';

-- Running upgrade 0012 -> 0013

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
ON CONFLICT DO NOTHING;;

UPDATE alembic_version SET version_num='0013' WHERE alembic_version.version_num = '0012';

-- Running upgrade 0013 -> 0014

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
ON CONFLICT DO NOTHING;;

UPDATE alembic_version SET version_num='0014' WHERE alembic_version.version_num = '0013';

-- Running upgrade 0014 -> 0015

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
ON CONFLICT DO NOTHING;;

UPDATE alembic_version SET version_num='0015' WHERE alembic_version.version_num = '0014';

-- Running upgrade 0015 -> 0016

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
ON CONFLICT DO NOTHING;;

UPDATE alembic_version SET version_num='0016' WHERE alembic_version.version_num = '0015';

COMMIT;

