from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "AEGO API"
    environment: str = "development"
    debug: bool = False

    # PostgreSQL
    postgres_dsn: str = "postgresql+asyncpg://aego:aego@localhost:5432/aego"

    # MongoDB
    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db_name: str = "aego"

    # Redis (keyspace: docs/05-database/08-redis-design.md)
    redis_url: str = "redis://localhost:6379/0"

    # JWT
    jwt_secret_key: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 14

    # Account lockout (docs/06-api/02-authentication.md: 5 attempts -> 15 min)
    max_failed_login_attempts: int = 5
    lockout_duration_minutes: int = 15

    # AI (docs/08-ai: provider-independent by design). Swapping the active
    # provider is a config change only - see infrastructure/ai/provider_factory.py.
    ai_provider: str = "gemini"  # gemini | openai | claude

    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.0-flash"

    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"

    claude_api_key: str | None = None
    claude_model: str = "claude-sonnet-5"

    ai_max_retry_attempts: int = 3
    ai_retry_base_delay_seconds: float = 0.5

    # Compliance Evidence storage (docs/06-api/06-compliance-api.md §20, §31).
    # Local filesystem for v1; swap infrastructure/storage/local_file_storage.py
    # for an S3-backed FileStorage implementation without touching callers.
    evidence_storage_dir: str = "./data/evidence"
    evidence_max_size_bytes: int = 25 * 1024 * 1024

    # RAG (docs/08-ai/04-rag-design.md). Embedding dimension is FIXED at 1536
    # by rag_document_chunks.embedding VECTOR(1536) (V6 migration) - whichever
    # provider is active must be configured to emit 1536-dim vectors.
    # Anthropic/Claude has no embeddings API, so unlike ai_provider this has
    # only two options.
    embedding_provider: str = "openai"  # openai | gemini
    embedding_dimension: int = 1536

    openai_embedding_model: str = "text-embedding-3-small"
    gemini_embedding_model: str = "text-embedding-004"

    rag_storage_dir: str = "./data/rag"
    rag_max_upload_size_bytes: int = 25 * 1024 * 1024

    # 500-1000 tokens, 10-20% overlap (docs §9). "Tokens" here are
    # whitespace-delimited words, not a real BPE tokenizer - see
    # domain/services/rag_chunker.py for why.
    rag_chunk_size_tokens: int = 800
    rag_chunk_overlap_ratio: float = 0.15

    # Hybrid ranking weights (docs/05-database/09-vector-database-design.md §5).
    rag_vector_weight: float = 0.7
    rag_keyword_weight: float = 0.3
    rag_default_top_k: int = 8

    # File module (docs/07-security/01-security-model.md §17 File Upload
    # Security: virus scanned, type validated, size validated, parsed
    # safely, stored securely).
    file_storage_dir: str = "./data/files"
    file_max_size_bytes: int = 50 * 1024 * 1024

    # Executable/script types rejected outright regardless of declared
    # content-type (docs §17: "Executable files should be rejected unless
    # explicitly supported" - this codebase does not explicitly support any).
    file_blocked_extensions: str = "exe,dll,bat,cmd,sh,ps1,msi,scr,com,vbs,js,jar,app"

    ocr_enabled: bool = True

    # CORS (frontend runs on a different origin - Vite dev server - than
    # this API). Comma-separated list; no wildcard default since credentials
    # (Bearer tokens read from a stored cookie/header) are allowed.
    cors_allowed_origins: str = "http://localhost:5173"

    # Rate Limiting (docs/07-security/01-security-model.md §23). Login has
    # its own dedicated lockout (max_failed_login_attempts above); these
    # cover general abuse protection across the rest of the API.
    rate_limit_enabled: bool = True
    rate_limit_requests_per_minute: int = 100
    rate_limit_ai_per_minute: int = 10
    rate_limit_upload_per_minute: int = 5

    # Notification module. Email uses system-wide SMTP (same pattern as AI
    # provider credentials); Teams/Slack/Webhook endpoints are per-workspace
    # (see notification_channel_configs) since a webhook URL is inherently
    # tenant-specific.
    smtp_host: str = "localhost"
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_use_tls: bool = True
    smtp_from_address: str = "no-reply@aego.local"

    notification_max_retries: int = 3
    notification_retry_base_delay_seconds: float = 60.0  # first retry ~1 min later
    notification_immediate_retry_attempts: int = 2  # in-process attempts before queuing a delayed retry
    notification_http_timeout_seconds: float = 10.0

    # Audit retention (docs/07-security/03-audit-log.md §22 vs §23 -
    # expired records are archived here before being purged from
    # audit_log, never destroyed outright). Same LocalFileStorage adapter
    # as Evidence/RAG/File, just a different base directory.
    audit_archive_dir: str = "./data/audit-archive"
    audit_export_max_rows: int = 10_000

    # Dashboard. Cache TTL matches the key/duration already reserved in
    # docs/05-database/08-redis-design.md §5 ("aego:cache:dash:{workspaceId}",
    # 60s). policy_health_stale_after_days/ai_usage_window_days have no doc
    # spec - reasonable defaults for the heuristics in
    # domain/services/policy_health_calculator.py and
    # application/services/dashboard_data_service.py.
    dashboard_cache_ttl_seconds: int = 60
    dashboard_policy_stale_after_days: int = 90
    dashboard_ai_usage_window_days: int = 30
    dashboard_top_risk_limit: int = 10
    dashboard_recent_activity_limit: int = 10


@lru_cache
def get_settings() -> Settings:
    return Settings()
