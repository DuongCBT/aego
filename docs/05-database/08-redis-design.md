# Redis Design

# 1. Purpose

This document defines the Redis keyspace design for AEGO.

Redis has no schema language; this document **is** the schema. Every key an
application component writes must follow a pattern defined here.

Redis serves four workloads called out in the non-functional requirements and
the authentication/security documents:

- Authentication state (refresh tokens, lockout, password reset)
- Rate limiting (login, AI generation, upload, export)
- Caching (permissions, dashboard statistics, RAG query results)
- Asynchronous task status (the `202 Accepted` + polling pattern)

Redis is never the source of truth for business data. Losing the entire Redis
dataset must degrade the system (users re-login, caches refill), never corrupt it.

---

# 2. Deployment Topology

Two logical databases with different durability requirements:

| Logical DB | Workload | Eviction | Persistence |
|---|---|---|---|
| `redis-auth` (DB 0) | refresh tokens, lockout, reset tokens | `noeviction` | AOF (`appendfsync everysec`) |
| `redis-cache` (DB 1) | caches, rate limits, task status | `allkeys-lru` | none required |

In development a single instance with two database indexes is acceptable.
In production, prefer two separate instances so cache pressure can never evict
authentication state.

Security: `requirepass`/ACL mandatory, TLS in transit, no direct client access
(backend only), never store plaintext secrets or PII in keys.

---

# 3. Keyspace

All keys are namespaced `aego:<domain>:<...>`. TTLs reference the settings in
`be/config/settings.py` where applicable.

## 3.1 Authentication (DB 0)

| Key pattern | Type | TTL | Purpose |
|---|---|---|---|
| `aego:auth:refresh:{jti}` | HASH `{userId, workspaceId, issuedAt, rotatedFrom}` | `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh-token allowlist. Refresh = GET + DEL old + SET new (rotation, docs/06-api/02-authentication.md). Logout/revocation = DEL. A refresh token absent from Redis is invalid even if its signature verifies. |
| `aego:auth:refresh:user:{userId}` | SET of `jti` | rolling (same as members) | Revoke-all-sessions for a user (password change, admin disable). |
| `aego:auth:lockout:{sha256(email)}` | STRING counter | 15 min | Failed-login counter; `INCR` on failure, threshold 5 → account locked (HTTP 423). Key uses a hash of the email, not the email itself. |
| `aego:auth:reset:{sha256(token)}` | STRING `userId` | 30 min | Password-reset token, single use (GETDEL). |

## 3.2 Rate limiting (DB 1)

Fixed-window counters: `INCR` + `EXPIRE NX`; reject when the counter exceeds
the limit. Scopes come from docs/06-api/01-api-guidelines.md (auth, AI
generation, file upload, import/export).

| Key pattern | Type | Window | Default limit |
|---|---|---|---|
| `aego:rl:login:{ip}` | STRING counter | 60 s | 10 |
| `aego:rl:ai:{userId}` | STRING counter | 60 s | 10 |
| `aego:rl:upload:{userId}` | STRING counter | 60 s | 5 |
| `aego:rl:export:{userId}` | STRING counter | 60 s | 10 |

## 3.3 Caching (DB 1)

| Key pattern | Type | TTL | Purpose / invalidation |
|---|---|---|---|
| `aego:cache:perm:{userId}` | SET of permission codes | 300 s | Per-user permission cache (never shared across users, per docs/07-security). Invalidate (DEL) on any role/permission change for that user. |
| `aego:cache:dash:{workspaceId}` | STRING (JSON) | 60 s | Dashboard statistics. Time-based expiry only. |
| `aego:cache:rag:{sha256(workspaceId + query)}` | STRING (JSON) | 3600 s | RAG retrieval results (query-level; document-level cache lives in MongoDB `knowledge_cache`). Flush on document ingestion for the workspace. |
| `aego:cache:ai:provider:status` | STRING | 60 s | AI provider health for the Settings page. |

## 3.4 Async tasks (DB 1)

| Key pattern | Type | TTL | Purpose |
|---|---|---|---|
| `aego:task:{taskId}` | HASH `{status, progress, resultRef, error, createdBy}` | 24 h | Status for long-running operations (AI generation, compliance analysis, import/export). `status ∈ PENDING/RUNNING/DONE/FAILED`; `resultRef` points to the persisted result (Postgres/Mongo id), never the payload itself. |

---

# 4. Rules

- Every key must have a TTL except nothing — **all** AEGO keys carry a TTL.
- Key components that could contain PII (email, tokens) are hashed first.
- Cache reads must tolerate misses (fall through to the source of truth).
- Authorization decisions may be cached per user only, never across users.
- Task payloads/results are not stored in Redis — only status and references.

---

# 5. Future

- Distributed locks (SETNX) for concurrent policy editing sessions
- Pub/Sub or Streams for notification fan-out
- Session-based sliding-window rate limiting (Lua) if fixed windows prove too coarse
