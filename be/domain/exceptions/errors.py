class DomainError(Exception):
    """Base class for all domain-layer errors."""


class EntityNotFoundError(DomainError):
    def __init__(self, entity: str, identifier: str):
        super().__init__(f"{entity} not found: {identifier}")
        self.entity = entity
        self.identifier = identifier


class DuplicateEntityError(DomainError):
    def __init__(self, entity: str, field: str, value: str):
        super().__init__(f"{entity} with {field}='{value}' already exists")
        self.entity = entity
        self.field = field
        self.value = value


class InvalidStateTransitionError(DomainError):
    pass


class InvalidCredentialsError(DomainError):
    def __init__(self, message: str = "Invalid username or password"):
        super().__init__(message)


class AccountLockedError(DomainError):
    def __init__(self, message: str = "Account temporarily locked after repeated failed logins"):
        super().__init__(message)


class PermissionDeniedError(DomainError):
    def __init__(self, permission: str):
        super().__init__(f"Missing required permission: {permission}")
        self.permission = permission


class BusinessRuleViolationError(DomainError):
    """A request that is well-formed but violates a business rule
    (e.g. deleting your own account, deleting a non-empty department)."""


class GraphValidationError(DomainError):
    """Raised when a Builder graph fails structural validation (cycles,
    dangling nodes, missing condition/action, ...). Carries every issue
    found, not just the first, so the caller can fix them all at once."""

    def __init__(self, issues: list[str]):
        super().__init__("; ".join(issues) if issues else "Invalid graph")
        self.issues = issues


class GraphParseError(DomainError):
    """Raised when raw (e.g. imported) JSON cannot be parsed into a
    BuilderGraph — malformed shape, unknown node type, wrong field type."""


class AIProviderError(DomainError):
    """Base class for model-provider failures that reached the application
    layer (i.e. not retried away by infrastructure/ai/retry.py)."""


class AIProviderUnavailableError(AIProviderError):
    """No provider configured, or the configured provider has no API key."""


class AIProviderTransientError(AIProviderError):
    """Retryable condition (network hiccup, timeout, rate limit) raised by a
    concrete provider adapter. infrastructure/ai/retry.py catches this
    specific type; anything else is treated as non-retryable by design
    (docs/08-ai/03-ai-workflow.md: 'Do NOT retry: Invalid requests,
    Authorization failures, Business validation failures')."""


class AIResponseParseError(AIProviderError):
    """The model's response could not be parsed into the expected shape
    (e.g. requested JSON but got prose, or JSON missing required keys)."""


class PromptRenderError(DomainError):
    """A prompt template could not be rendered — a required {{variable}}
    was not supplied by the caller."""


class RagUnsupportedFormatError(DomainError):
    """Uploaded document extension has no text-extraction routine
    (docs/08-ai/04-rag-design.md §7: supported types are PDF, DOCX,
    Markdown, HTML, TXT, JSON, CSV; OCR for scanned docs is future scope)."""

    def __init__(self, extension: str):
        super().__init__(f"Unsupported document format: '{extension}'")
        self.extension = extension


class RagExtractionError(DomainError):
    """The file matched a supported extension but could not actually be
    parsed (corrupted document, docs §24 'Corrupted documents')."""


class FileOcrEngineUnavailableError(DomainError):
    """The configured OCR engine (Tesseract) is not available in this
    environment (binary not found on PATH). Raised instead of silently
    returning empty text, so callers mark the pipeline FAILED honestly."""


class NotificationDeliveryError(DomainError):
    """Base class for channel-send failures that reached the application
    layer (i.e. not retried away by domain/services/notification_retry.py).
    Deliberately separate from AIProviderError - a different domain with a
    different exception vocabulary, even though the retry shape is similar."""


class NotificationDeliveryTransientError(NotificationDeliveryError):
    """Retryable condition (network hiccup, timeout, 5xx from the channel
    endpoint). Anything else (4xx, invalid recipient, misconfigured
    channel) is treated as permanent and is never retried."""


class NotificationTemplateRenderError(DomainError):
    """A notification template could not be rendered — a required
    {{variable}} was not supplied by the caller."""

    def __init__(self, missing: list[str]):
        super().__init__(f"Missing required template variables: {sorted(missing)}")
        self.missing = missing
