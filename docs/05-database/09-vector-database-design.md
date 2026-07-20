# Vector Database Design

# 1. Purpose

This document defines the vector storage design backing RAG
(docs/08-ai/04-rag-design.md). The concrete schema is implemented in
`be/infrastructure/database/migrations/postgres/V6__vector_store.sql`.

---

# 2. Technology Choice: pgvector

The RAG design lists pgvector, Qdrant, Milvus, Weaviate, and Pinecone as
options. AEGO starts with **pgvector** because:

- Embeddings stay transactionally consistent with business metadata (one
  backup/recovery point, no cross-store sync jobs).
- Workspace isolation reuses plain SQL `WHERE` filtering — no second
  authorization model to maintain.
- Hybrid search (keyword + vector + metadata, as required by the RAG design)
  is a single SQL query combining `tsvector` and vector distance.
- No new operational component until scale demands it.

The retrieval code must go through a repository interface
(`domain/repositories/…`) so a dedicated vector database can replace pgvector
later without touching business logic.

---

# 3. Schema (summary — V6 is authoritative)

```
rag_documents                     rag_document_chunks
├── id (UUID PK)                  ├── id (UUID PK)
├── workspace_id (NULL = global)  ├── document_id → rag_documents (CASCADE)
├── title                         ├── workspace_id (denormalized filter)
├── source_type                   ├── chunk_index
├── framework_id → frameworks     ├── content (TEXT)
├── language / version / status   ├── token_count
├── tags TEXT[]                   ├── keywords TSVECTOR (generated)
└── metadata JSONB                ├── embedding VECTOR(1536)
                                  ├── embedding_model / embedding_version
                                  └── UNIQUE (document_id, chunk_index)
```

- **Chunking:** 500–1000 tokens per chunk, 10–20% overlap (RAG design §chunking).
- **Dimension:** 1536 (OpenAI `text-embedding-3-small` class). Changing to a
  model with another dimension requires a rebuild migration; `embedding_model`
  and `embedding_version` columns exist to manage staged rebuilds.
- **`workspace_id NULL`** marks the shared regulatory corpus (PDPL, GDPR, …)
  retrievable by every tenant; tenant documents always carry their workspace id.

# 4. Indexes

| Index | Type | Serves |
|---|---|---|
| `idx_rag_chunks_embedding` | HNSW (`vector_cosine_ops`, m=16, ef_construction=64) | semantic similarity |
| `idx_rag_chunks_keywords` | GIN on generated `tsvector` | keyword leg of hybrid search |
| `idx_rag_chunks_workspace` | B-tree | tenant isolation filter |
| `idx_rag_documents_framework` / `_source_type` / `_tags` | B-tree / GIN | metadata filtering before ranking |

HNSW is chosen over IVFFlat because ingestion is incremental (no training step)
and the corpus starts small.

# 5. Hybrid retrieval query shape

```sql
WITH filtered AS (
    SELECT c.*
    FROM rag_document_chunks c
    JOIN rag_documents d ON d.id = c.document_id
    WHERE (c.workspace_id = :workspace_id OR c.workspace_id IS NULL)
      AND d.status = 'ACTIVE'
      AND (:framework_id IS NULL OR d.framework_id = :framework_id)
)
SELECT id, content,
       1 - (embedding <=> :query_embedding)              AS vector_score,
       ts_rank(keywords, plainto_tsquery('simple', :q))  AS keyword_score
FROM filtered
ORDER BY (1 - (embedding <=> :query_embedding)) * 0.7
       + ts_rank(keywords, plainto_tsquery('simple', :q)) * 0.3 DESC
LIMIT :top_k;
```

Metadata filtering happens **before** ranking (RAG design requirement); the
0.7/0.3 weighting is a starting point to be tuned against retrieval metrics.

# 6. Operational notes

- Requires the `pgvector` extension (`pgvector/pgvector:pg16` Docker image or
  package install); `CREATE EXTENSION vector` is executed by V6.
- Deleting a `rag_documents` row cascades to its chunks (derivative data only).
- Embedding rebuild flow: ingest chunks with `embedding_version = N+1` →
  switch retrieval filter → delete version N rows.
- Monitor: HNSW index size, recall against a labeled query set, retrieval latency.
