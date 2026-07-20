-- V6__vector_store.sql
-- RAG vector store on pgvector (chosen from the options in
-- docs/08-ai/04-rag-design.md: pgvector / Qdrant / Milvus / Weaviate / Pinecone).
-- pgvector keeps embeddings transactionally consistent with business metadata
-- and reuses workspace isolation via plain SQL; swapping to a dedicated vector
-- DB later only requires replacing the repository implementation.
--
-- REQUIRES: the pgvector extension binary (Docker image pgvector/pgvector:pg16,
-- or `CREATE EXTENSION vector` on a server where it is installed).

CREATE EXTENSION IF NOT EXISTS vector;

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
    embedding         VECTOR(1536),
    embedding_model   VARCHAR(64) NOT NULL,
    embedding_version INTEGER NOT NULL DEFAULT 1,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_rag_chunks_document_index UNIQUE (document_id, chunk_index)
);

-- Vector similarity (cosine) - HNSW: better recall/latency than IVFFlat for
-- incremental ingestion since it needs no training step.
CREATE INDEX idx_rag_chunks_embedding ON rag_document_chunks
    USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64);

-- Keyword leg of hybrid search (docs/08-ai/04-rag-design.md: keyword + vector + metadata).
CREATE INDEX idx_rag_chunks_keywords ON rag_document_chunks USING gin (keywords);
CREATE INDEX idx_rag_chunks_workspace ON rag_document_chunks (workspace_id);
CREATE INDEX idx_rag_chunks_document ON rag_document_chunks (document_id);
