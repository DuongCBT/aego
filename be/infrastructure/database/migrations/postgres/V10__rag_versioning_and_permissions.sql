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
ON CONFLICT DO NOTHING;
