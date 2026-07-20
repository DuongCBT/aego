# AEGO Database Migrations

Complete schema for the polyglot persistence design
(docs/05-database/07-polyglot-persistence.md):

- **PostgreSQL** — identity/RBAC, policy & version metadata, compliance,
  audit, and the pgvector RAG store (`postgres/V1…V7`)
- **MongoDB** — document content: policy snapshots, builder graphs, AI
  conversations/suggestions, templates, prompt library, knowledge cache
  (`mongodb/init_collections.js`)
- **Redis** — no schema; keyspace defined in `docs/05-database/08-redis-design.md`

## Quickstart (local end-to-end)

```bash
docker compose -f docker/docker-compose.yml up -d   # pgvector + mongo + redis (repo root)
cd be
alembic upgrade head                                 # applies V1-V7 via the Alembic chain
python scripts/bootstrap_admin.py --email admin@example.com   # first System Administrator
uvicorn main:app --reload
```

### PostgreSQL

The raw SQL files in `postgres/` (Flyway-style `V<seq>__<description>.sql`
naming per docs/05-database/05-migrations.md) are wrapped 1:1 by Alembic
revisions `0001`-`0007` in `alembic/versions/` — **`alembic upgrade head` is
the only supported way to apply them**. Alembic runs them over a synchronous
psycopg2 connection (asyncpg cannot execute multi-statement scripts); the app
itself stays on asyncpg. On Windows, offline dumps need UTF-8 stdout:
`PYTHONUTF8=1 alembic upgrade head --sql`.

Executed migration files must never be edited — always add a new `V<seq>` SQL
file plus a matching Alembic revision.

For environments without Python/Alembic, `postgres_schema_full.sql` (sibling
of this README) is a generated offline dump of the full V1-V16 chain — apply
it directly with `psql -f postgres_schema_full.sql` against a fresh
pgvector-enabled Postgres instance. Regenerate it (see the header comment in
that file) any time a new migration is added; never hand-edit it.

If the target Postgres does not have the pgvector extension available, use
`postgres_schema_full_no_pgvector.sql` instead — same schema, but
`rag_document_chunks.embedding` is a plain `DOUBLE PRECISION[]` array and
there is no `vector` extension / HNSW index. This is a hand-adapted variant
(kept in sync manually, see its header), and its CAVEAT applies: RAG semantic
search (`postgres_rag_chunk_repository.py`'s `cosine_distance` query) will
not work against it until pgvector is installed or that repository is
changed to score similarity outside the database.

### MongoDB

```bash
mongosh "$MONGODB_URI/$MONGODB_DB_NAME" mongodb/init_collections.js
```

Idempotent: re-running updates validators and skips existing indexes.
Document evolution is application-managed via the `schemaVersion` field
(no SQL-style migrations for MongoDB).

## Relationship overview (PostgreSQL)

```
workspaces 1─N users N─M roles N─M permissions
workspaces 1─N policies 1─N policy_versions ──(document ids)──> MongoDB
policy_versions N─M compliance_articles          (via policy_compliance)
compliance_frameworks 1─N compliance_articles 1─N compliance_controls
workspaces 1─N compliance_assessments 1─N compliance_gaps
users 1─N audit_log                              (append-only, trigger-protected)
rag_documents 1─N rag_document_chunks            (pgvector, ON DELETE CASCADE)
```

## Invariants enforced at the database level

| Invariant (source) | Mechanism |
|---|---|
| Unique policy name per workspace, reusable after soft delete | partial unique index `WHERE deleted_at IS NULL` |
| At most one Draft version per policy | partial unique index on `policy_versions(policy_id) WHERE status='DRAFT'` |
| At most one Published version per policy | partial unique index `WHERE status='PUBLISHED'` |
| Audit records immutable | `BEFORE UPDATE OR DELETE` trigger raises exception |
| Enum-valued status/severity columns | CHECK constraints (portable, evolvable vs native enums) |
| `policy_versions` / `audit_log` never deleted | no soft-delete columns; deletion blocked by trigger (audit) and convention (versions) |

## ORM synchronization

`infrastructure/database/postgres/models/*` mirror these migrations
column-for-column (verified by the parity check in the development workflow).
The migrations remain the authoritative schema: CHECK constraints and triggers
exist only in SQL, and **`Base.metadata.create_all()` must never be run**
against a migration-managed database — use `alembic upgrade head`.
