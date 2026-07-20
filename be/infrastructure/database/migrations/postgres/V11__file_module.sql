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
ON CONFLICT DO NOTHING;
