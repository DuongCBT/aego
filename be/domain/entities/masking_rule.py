import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass(slots=True)
class MaskingRule:
    """Workspace-configured sensitive-data masking rule (Settings UI). Distinct
    from the Rule Engine's built-in read-only SENSITIVE_DATA_PATTERNS/
    dictionary catalogs (api/routers/rule_engine.py) - those are static
    reference lists a Condition node can point at; a MaskingRule is a
    persisted, per-workspace, toggleable masking behavior (pattern ->
    replacement, optionally routed through a token vault) with no
    equivalent anywhere else in the domain model."""

    id: uuid.UUID
    workspace_id: uuid.UUID
    name: str
    sensitive_type: str
    pattern: str
    replacement: str
    is_enabled: bool
    use_token_vault: bool
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    created_by: uuid.UUID | None = None
    updated_by: uuid.UUID | None = None

    @classmethod
    def create(
        cls,
        workspace_id: uuid.UUID,
        name: str,
        sensitive_type: str,
        pattern: str,
        replacement: str,
        actor_id: uuid.UUID,
        *,
        use_token_vault: bool = False,
    ) -> "MaskingRule":
        now = datetime.now(timezone.utc)
        return cls(
            id=uuid.uuid4(),
            workspace_id=workspace_id,
            name=name,
            sensitive_type=sensitive_type,
            pattern=pattern,
            replacement=replacement,
            is_enabled=True,
            use_token_vault=use_token_vault,
            created_at=now,
            updated_at=now,
            created_by=actor_id,
            updated_by=actor_id,
        )

    def update(
        self,
        actor_id: uuid.UUID,
        *,
        name: str | None = None,
        sensitive_type: str | None = None,
        pattern: str | None = None,
        replacement: str | None = None,
        use_token_vault: bool | None = None,
    ) -> None:
        if name is not None:
            self.name = name
        if sensitive_type is not None:
            self.sensitive_type = sensitive_type
        if pattern is not None:
            self.pattern = pattern
        if replacement is not None:
            self.replacement = replacement
        if use_token_vault is not None:
            self.use_token_vault = use_token_vault
        self._touch(actor_id)

    def set_enabled(self, is_enabled: bool, actor_id: uuid.UUID) -> None:
        self.is_enabled = is_enabled
        self._touch(actor_id)

    def _touch(self, actor_id: uuid.UUID) -> None:
        self.updated_at = datetime.now(timezone.utc)
        self.updated_by = actor_id
