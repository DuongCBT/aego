"""In-memory fakes of the domain ports, shared across unit tests."""

import math
import uuid

from domain.entities.ai import AIConversation, AIMessage, AISuggestion
from domain.entities.audit_log import AuditLog
from domain.entities.builder import BuilderGraph
from domain.entities.compliance import (
    ComplianceArticle,
    ComplianceAssessment,
    ComplianceControl,
    ComplianceEvidence,
    ComplianceFramework,
    ComplianceGap,
    ComplianceTemplate,
    PolicyComplianceMapping,
    TemplateRule,
)
from domain.entities.department import Department
from domain.entities.policy import Policy
from domain.entities.policy_version import PolicyVersion
from domain.entities.user import Permission, Role, User
from domain.repositories.ai_conversation_repository import AIConversationRepository
from domain.repositories.ai_suggestion_repository import AISuggestionRepository
from domain.repositories.audit_log_repository import AuditLogRepository
from domain.repositories.builder_repository import BuilderRepository
from domain.repositories.compliance_assessment_repository import ComplianceAssessmentRepository
from domain.repositories.compliance_evidence_repository import ComplianceEvidenceRepository
from domain.repositories.compliance_gap_repository import ComplianceGapRepository
from domain.repositories.compliance_reference_repository import (
    ComplianceArticleRepository,
    ComplianceControlRepository,
    ComplianceFrameworkRepository,
)
from domain.repositories.compliance_template_repository import ComplianceTemplateRepository
from domain.entities.dashboard import DashboardWidget
from domain.entities.file import FileAsset, FilePermissionGrant, FileVersion
from domain.entities.notification import Notification, NotificationChannelConfig, NotificationTemplate
from domain.entities.rag import RagChunk, RagDocument
from domain.entities.masking_rule import MaskingRule
from domain.repositories.dashboard_widget_repository import DashboardWidgetRepository
from domain.repositories.department_repository import DepartmentRepository
from domain.repositories.embedding_provider import EmbeddingProvider
from domain.repositories.file_permission_repository import FilePermissionRepository
from domain.repositories.file_repository import FileRepository
from domain.repositories.file_storage import FileStorage, StoredFile
from domain.repositories.file_version_repository import FileVersionRepository
from domain.repositories.login_attempt_tracker import LoginAttemptTracker
from domain.repositories.masking_rule_repository import MaskingRuleRepository
from domain.repositories.model_provider import CompletionChunk, CompletionResult, ModelProvider
from domain.repositories.notification_channel_config_repository import (
    NotificationChannelConfigRepository,
)
from domain.repositories.notification_repository import NotificationRepository
from domain.repositories.notification_sender import NotificationSender
from domain.repositories.notification_template_repository import NotificationTemplateRepository
from domain.repositories.ocr_provider import OcrProvider, OcrResult
from domain.repositories.policy_compliance_repository import PolicyComplianceRepository
from domain.repositories.policy_repository import PolicyRepository
from domain.repositories.policy_version_repository import PolicyVersionRepository
from domain.repositories.rag_chunk_repository import RagChunkRepository, RetrievedChunk
from domain.repositories.rag_document_repository import RagDocumentRepository
from domain.repositories.refresh_token_store import RefreshTokenStore, StoredRefreshToken
from domain.repositories.role_repository import PermissionRepository, RoleRepository
from domain.repositories.text_extractor import TextExtractor
from domain.repositories.user_repository import UserRepository
from domain.repositories.virus_scanner import ScanResult, VirusScanner
from domain.value_objects.ai import AIProviderName
from domain.value_objects.compliance import GapStatus
from domain.value_objects.enums import PolicyVersionStatus, Severity
from domain.value_objects.notification import NotificationChannel, NotificationStatus
from domain.value_objects.rag import RagDocumentStatus


class FakeUserRepository(UserRepository):
    def __init__(self, users: list[User], roles: list[Role] | None = None) -> None:
        self._users = {u.id: u for u in users}
        self._roles = {r.id: r for r in (roles or [])}

    async def get_by_id(self, user_id):
        user = self._users.get(user_id)
        return user if user and user.deleted_at is None else None

    async def get_by_username(self, workspace_id, username):
        return next(
            (
                u
                for u in self._users.values()
                if u.username == username
                and u.workspace_id == workspace_id
                and u.deleted_at is None
            ),
            None,
        )

    async def get_by_email(self, email):
        return next(
            (u for u in self._users.values() if u.email == email and u.deleted_at is None),
            None,
        )

    async def add(self, user):
        self._users[user.id] = user

    async def update(self, user):
        self._users[user.id] = user

    async def list_by_workspace(
        self, workspace_id, *, search=None, status=None, department_id=None, page=0, size=20
    ):
        items = [
            u
            for u in self._users.values()
            if u.workspace_id == workspace_id and u.deleted_at is None
        ]
        if status is not None:
            items = [u for u in items if u.status == status]
        if department_id is not None:
            items = [u for u in items if u.department_id == department_id]
        if search:
            needle = search.lower()
            items = [
                u
                for u in items
                if needle in u.full_name.lower()
                or needle in u.username.lower()
                or needle in u.email.lower()
            ]
        return items[page * size : (page + 1) * size], len(items)

    async def assign_role(self, user_id, role_id, assigned_by):
        user = self._users[user_id]
        role = self._roles[role_id]
        if all(r.id != role_id for r in user.roles):
            user.roles.append(role)

    async def remove_role(self, user_id, role_id):
        user = self._users[user_id]
        user.roles = [r for r in user.roles if r.id != role_id]

    # test helper
    def raw_get(self, user_id) -> User | None:
        return self._users.get(user_id)


class FakeAuditLogRepository(AuditLogRepository):
    def __init__(self) -> None:
        self.entries: list[AuditLog] = []

    async def add(self, entry: AuditLog) -> None:
        self.entries.append(entry)

    async def list_by_workspace(
        self, workspace_id, *, entity_type=None, event_type=None, event_types=None, status=None,
        user_id=None, correlation_id=None, date_from=None, date_to=None, page=0, size=20,
    ):
        items = [e for e in self.entries if e.workspace_id == workspace_id]
        if entity_type is not None:
            items = [e for e in items if e.entity_type == entity_type]
        if event_type is not None:
            items = [e for e in items if e.event_type == event_type]
        elif event_types:
            items = [e for e in items if e.event_type in event_types]
        if status is not None:
            items = [e for e in items if e.status == status]
        if user_id is not None:
            items = [e for e in items if e.user_id == user_id]
        if correlation_id is not None:
            items = [e for e in items if e.correlation_id == correlation_id]
        if date_from is not None:
            items = [e for e in items if e.created_at >= date_from]
        if date_to is not None:
            items = [e for e in items if e.created_at <= date_to]
        return items[page * size : (page + 1) * size], len(items)

    async def find_expired(self, event_type, *, older_than, limit):
        items = [
            e for e in self.entries if e.event_type == event_type and e.created_at < older_than
        ]
        items.sort(key=lambda e: e.created_at)
        return items[:limit]

    async def delete_by_ids(self, ids) -> int:
        id_set = set(ids)
        before = len(self.entries)
        self.entries = [e for e in self.entries if e.id not in id_set]
        return before - len(self.entries)

    def actions(self) -> list[str]:
        return [e.action for e in self.entries]


class FakeRefreshTokenStore(RefreshTokenStore):
    def __init__(self) -> None:
        self.tokens: dict[str, StoredRefreshToken] = {}

    async def save(self, jti, *, user_id, workspace_id, ttl_seconds, rotated_from=None):
        self.tokens[jti] = StoredRefreshToken(
            user_id=str(user_id),
            workspace_id=str(workspace_id),
            issued_at="now",
            rotated_from=rotated_from or "",
        )

    async def get(self, jti):
        return self.tokens.get(jti)

    async def revoke(self, jti):
        self.tokens.pop(jti, None)

    async def revoke_all_for_user(self, user_id):
        self.tokens = {
            jti: data for jti, data in self.tokens.items() if data["user_id"] != str(user_id)
        }


class FakeLoginAttemptTracker(LoginAttemptTracker):
    def __init__(self, max_attempts: int) -> None:
        self.counts: dict[str, int] = {}
        self._max = max_attempts

    async def record_failure(self, email: str) -> int:
        self.counts[email] = self.counts.get(email, 0) + 1
        return self.counts[email]

    async def is_locked(self, email: str) -> bool:
        return self.counts.get(email, 0) >= self._max

    async def reset(self, email: str) -> None:
        self.counts.pop(email, None)


class FakeRoleRepository(RoleRepository):
    def __init__(self, roles: list[Role]) -> None:
        self._roles = {r.id: r for r in roles}

    async def get_by_id(self, role_id):
        return self._roles.get(role_id)

    async def get_by_name(self, name):
        return next((r for r in self._roles.values() if r.name == name), None)

    async def list_all(self):
        return sorted(self._roles.values(), key=lambda r: r.name)


class FakePermissionRepository(PermissionRepository):
    def __init__(self, permissions: list[Permission]) -> None:
        self._permissions = permissions

    async def list_all(self):
        return sorted(self._permissions, key=lambda p: p.code)


class FakeDepartmentRepository(DepartmentRepository):
    def __init__(self, departments: list[Department] | None = None) -> None:
        self._departments = {d.id: d for d in (departments or [])}
        self.user_counts: dict[uuid.UUID, int] = {}

    async def get_by_id(self, workspace_id, department_id):
        dept = self._departments.get(department_id)
        if dept and dept.workspace_id == workspace_id and dept.deleted_at is None:
            return dept
        return None

    async def get_by_name(self, workspace_id, name):
        return next(
            (
                d
                for d in self._departments.values()
                if d.workspace_id == workspace_id and d.name == name and d.deleted_at is None
            ),
            None,
        )

    async def list_by_workspace(self, workspace_id):
        return sorted(
            (
                d
                for d in self._departments.values()
                if d.workspace_id == workspace_id and d.deleted_at is None
            ),
            key=lambda d: d.name,
        )

    async def count_users(self, department_id):
        return self.user_counts.get(department_id, 0)

    async def add(self, department):
        self._departments[department.id] = department

    async def update(self, department):
        self._departments[department.id] = department


class FakePolicyRepository(PolicyRepository):
    def __init__(self, policies: list[Policy] | None = None) -> None:
        self._policies = {p.id: p for p in (policies or [])}

    async def get_by_id(self, workspace_id, policy_id):
        policy = self._policies.get(policy_id)
        if policy and policy.workspace_id == workspace_id:
            return policy
        return None

    async def get_by_name(self, workspace_id, name):
        return next(
            (
                p
                for p in self._policies.values()
                if p.workspace_id == workspace_id and p.name == name and not p.is_deleted()
            ),
            None,
        )

    async def list_by_workspace(
        self, workspace_id, *, status=None, search=None, page=0, size=20
    ):
        items = [
            p
            for p in self._policies.values()
            if p.workspace_id == workspace_id and not p.is_deleted()
        ]
        if status is not None:
            items = [p for p in items if p.status == status]
        if search:
            needle = search.lower()
            items = [
                p
                for p in items
                if needle in p.name.lower() or (p.description and needle in p.description.lower())
            ]
        return items[page * size : (page + 1) * size], len(items)

    async def add(self, policy):
        self._policies[policy.id] = policy

    async def update(self, policy):
        self._policies[policy.id] = policy

    # test helper
    def raw_get(self, policy_id) -> Policy | None:
        return self._policies.get(policy_id)


class FakePolicyVersionRepository(PolicyVersionRepository):
    def __init__(self, versions: list[PolicyVersion] | None = None) -> None:
        self._versions = {v.id: v for v in (versions or [])}

    async def get_by_id(self, version_id):
        return self._versions.get(version_id)

    async def get_by_policy_and_number(self, policy_id, version_number):
        return next(
            (
                v
                for v in self._versions.values()
                if v.policy_id == policy_id and v.version_number == version_number
            ),
            None,
        )

    async def list_by_policy(self, policy_id):
        return sorted(
            (v for v in self._versions.values() if v.policy_id == policy_id),
            key=lambda v: v.version_number,
            reverse=True,
        )

    async def get_current_draft(self, policy_id):
        return await self._get_by_status(policy_id, PolicyVersionStatus.DRAFT)

    async def get_published(self, policy_id):
        return await self._get_by_status(policy_id, PolicyVersionStatus.PUBLISHED)

    async def get_pending_review(self, policy_id):
        return await self._get_by_status(policy_id, PolicyVersionStatus.REVIEW)

    async def _get_by_status(self, policy_id, status):
        matches = sorted(
            (
                v
                for v in self._versions.values()
                if v.policy_id == policy_id and v.status == status
            ),
            key=lambda v: v.version_number,
            reverse=True,
        )
        return matches[0] if matches else None

    async def add(self, version):
        self._versions[version.id] = version

    async def update(self, version):
        self._versions[version.id] = version

    # test helper
    def raw_get(self, version_id) -> PolicyVersion | None:
        return self._versions.get(version_id)


class FakeBuilderRepository(BuilderRepository):
    def __init__(self) -> None:
        self._graphs: dict[str, BuilderGraph] = {}
        self._next_doc_id = 1

    async def get_by_policy_version(self, policy_version_id: str) -> BuilderGraph | None:
        return self._graphs.get(policy_version_id)

    async def save(self, graph: BuilderGraph) -> str:
        existing = self._graphs.get(graph.policy_version_id)
        if existing is not None and existing.document_id is not None:
            document_id = existing.document_id
        else:
            document_id = f"doc-{self._next_doc_id}"
            self._next_doc_id += 1
        graph.document_id = document_id
        self._graphs[graph.policy_version_id] = graph
        return document_id


class FakeAIConversationRepository(AIConversationRepository):
    def __init__(self) -> None:
        self._conversations: dict[str, AIConversation] = {}
        self._messages: dict[str, list[AIMessage]] = {}
        self._next_id = 1

    def _new_id(self) -> str:
        object_id = f"conv-{self._next_id}"
        self._next_id += 1
        return object_id

    async def add_conversation(self, conversation: AIConversation) -> AIConversation:
        conversation.id = self._new_id()
        self._conversations[conversation.id] = conversation
        self._messages[conversation.id] = []
        return conversation

    async def get_conversation(self, conversation_id: str) -> AIConversation | None:
        return self._conversations.get(conversation_id)

    async def list_conversations(self, workspace_id, user_id) -> list[AIConversation]:
        return sorted(
            (
                c
                for c in self._conversations.values()
                if c.workspace_id == workspace_id and c.user_id == user_id
            ),
            key=lambda c: c.updated_at,
            reverse=True,
        )

    async def update_conversation(self, conversation: AIConversation) -> None:
        self._conversations[conversation.id] = conversation

    async def add_message(self, message: AIMessage) -> AIMessage:
        message.id = f"msg-{len(self._messages.get(message.conversation_id, [])) + 1}"
        self._messages.setdefault(message.conversation_id, []).append(message)
        return message

    async def list_messages(self, conversation_id: str) -> list[AIMessage]:
        return list(self._messages.get(conversation_id, []))


class FakeAISuggestionRepository(AISuggestionRepository):
    def __init__(self) -> None:
        self._suggestions: dict[str, AISuggestion] = {}
        self._next_id = 1

    async def add(self, suggestion: AISuggestion) -> AISuggestion:
        suggestion.id = f"sugg-{self._next_id}"
        self._next_id += 1
        self._suggestions[suggestion.id] = suggestion
        return suggestion

    async def get_by_id(self, suggestion_id: str) -> AISuggestion | None:
        return self._suggestions.get(suggestion_id)

    async def list_by_policy_version(self, policy_version_id: str) -> list[AISuggestion]:
        return [
            s for s in self._suggestions.values() if s.policy_version_id == policy_version_id
        ]

    async def update(self, suggestion: AISuggestion) -> None:
        self._suggestions[suggestion.id] = suggestion


class FakeModelProvider(ModelProvider):
    """Scripted responses: each call to complete()/stream() pops the next
    entry queued via `responses`. Raises IndexError if more calls happen
    than were scripted - a deliberately loud failure for unexpected calls."""

    def __init__(self, responses: list[str] | None = None, provider_name: AIProviderName = AIProviderName.GEMINI) -> None:
        self._responses = list(responses or [])
        self._provider_name = provider_name
        self.requests: list[list] = []

    @property
    def provider_name(self) -> AIProviderName:
        return self._provider_name

    def queue_response(self, content: str) -> None:
        self._responses.append(content)

    async def complete(self, request) -> CompletionResult:
        self.requests.append(request)
        content = self._responses.pop(0)
        return CompletionResult(
            content=content, provider=self._provider_name, model="fake-model",
            prompt_tokens=10, completion_tokens=5,
        )

    async def stream(self, request):
        self.requests.append(request)
        content = self._responses.pop(0)
        for word in content.split(" "):
            yield CompletionChunk(delta=word + " ")


class FailNTimesModelProvider(ModelProvider):
    """Raises AIProviderTransientError the first `fail_count` calls, then
    succeeds - used to exercise infrastructure/ai/retry.py without any real
    SDK/network dependency."""

    def __init__(self, fail_count: int, *, error_factory) -> None:
        self._remaining_failures = fail_count
        self._error_factory = error_factory
        self.attempts = 0

    @property
    def provider_name(self) -> AIProviderName:
        return AIProviderName.GEMINI

    async def complete(self, request) -> CompletionResult:
        self.attempts += 1
        if self._remaining_failures > 0:
            self._remaining_failures -= 1
            raise self._error_factory()
        return CompletionResult(content="ok", provider=AIProviderName.GEMINI, model="fake-model")

    async def stream(self, request):
        raise NotImplementedError
        yield  # pragma: no cover - makes this an async generator


class FakeComplianceFrameworkRepository(ComplianceFrameworkRepository):
    def __init__(self, frameworks: list[ComplianceFramework] | None = None) -> None:
        self._frameworks = {f.id: f for f in (frameworks or [])}

    async def get_by_id(self, framework_id):
        return self._frameworks.get(framework_id)

    async def get_by_code(self, code):
        return next((f for f in self._frameworks.values() if f.code == code), None)

    async def list_all(self, *, country=None, keyword=None, page=0, size=20):
        items = list(self._frameworks.values())
        if country:
            items = [f for f in items if f.country == country]
        if keyword:
            needle = keyword.lower()
            items = [f for f in items if needle in f.name.lower() or needle in f.code.lower()]
        items.sort(key=lambda f: f.name)
        return items[page * size : (page + 1) * size], len(items)


class FakeComplianceArticleRepository(ComplianceArticleRepository):
    def __init__(self, articles: list[ComplianceArticle] | None = None) -> None:
        self._articles = {a.id: a for a in (articles or [])}

    async def get_by_id(self, article_id):
        return self._articles.get(article_id)

    async def list_by_framework(self, framework_id):
        return sorted(
            (a for a in self._articles.values() if a.framework_id == framework_id),
            key=lambda a: a.article_number,
        )

    async def list_by_ids(self, article_ids):
        return [self._articles[i] for i in article_ids if i in self._articles]


class FakeComplianceControlRepository(ComplianceControlRepository):
    def __init__(self, controls: list[ComplianceControl] | None = None) -> None:
        self._controls = {c.id: c for c in (controls or [])}

    async def get_by_id(self, control_id):
        return self._controls.get(control_id)

    async def list_by_article(self, article_id):
        return [c for c in self._controls.values() if c.article_id == article_id]

    async def list_by_articles(self, article_ids):
        article_id_set = set(article_ids)
        return [c for c in self._controls.values() if c.article_id in article_id_set]

    async def list_all(self, *, category=None, severity=None, keyword=None, page=0, size=20):
        items = list(self._controls.values())
        if category:
            items = [c for c in items if c.category.value == category]
        if severity:
            items = [c for c in items if c.severity is not None and c.severity.value == severity]
        if keyword:
            items = [c for c in items if keyword.lower() in c.name.lower()]
        items.sort(key=lambda c: c.name)
        return items[page * size : (page + 1) * size], len(items)


class FakeComplianceTemplateRepository(ComplianceTemplateRepository):
    def __init__(self, templates: list[ComplianceTemplate] | None = None) -> None:
        self._templates = {t.id: t for t in (templates or [])}
        self._rules: dict[uuid.UUID, list[TemplateRule]] = {}
        self._covered_articles: dict[uuid.UUID, list[uuid.UUID]] = {}

    async def get_by_id(self, template_id):
        return self._templates.get(template_id)

    async def list_all(self, *, industry=None, status=None, keyword=None, page=0, size=20):
        items = list(self._templates.values())
        if industry:
            items = [t for t in items if t.industry == industry]
        if status:
            items = [t for t in items if t.status.value == status]
        if keyword:
            items = [t for t in items if keyword.lower() in t.name.lower()]
        items.sort(key=lambda t: t.name)
        return items[page * size : (page + 1) * size], len(items)

    async def add(self, template):
        self._templates[template.id] = template

    async def update(self, template):
        self._templates[template.id] = template

    async def list_rules(self, template_id):
        return list(self._rules.get(template_id, []))

    async def add_rule(self, rule):
        self._rules.setdefault(rule.template_id, []).append(rule)

    async def list_covered_article_ids(self, template_id):
        return list(self._covered_articles.get(template_id, []))

    async def link_article(self, template_id, article_id):
        ids = self._covered_articles.setdefault(template_id, [])
        if article_id not in ids:
            ids.append(article_id)


class FakePolicyComplianceRepository(PolicyComplianceRepository):
    """Needs to resolve each mapping's owning Policy (for workspace scoping)
    via the same FakePolicyRepository/FakePolicyVersionRepository instances
    the test wires up elsewhere, mirroring the join the real Postgres
    implementation does through policy_versions -> policies."""

    def __init__(
        self, policy_repository: "FakePolicyRepository", version_repository: "FakePolicyVersionRepository"
    ) -> None:
        self._mappings: list[PolicyComplianceMapping] = []
        self._policies = policy_repository
        self._versions = version_repository

    async def add(self, mapping):
        self._mappings.append(mapping)

    async def list_by_policy_version(self, policy_version_id):
        return sorted(
            (m for m in self._mappings if m.policy_version_id == policy_version_id),
            key=lambda m: m.created_at, reverse=True,
        )

    async def latest_by_workspace(self, workspace_id, article_ids):
        article_id_set = set(article_ids)
        candidates = sorted(
            (m for m in self._mappings if m.compliance_article_id in article_id_set),
            key=lambda m: m.created_at,
        )
        latest: dict[uuid.UUID, PolicyComplianceMapping] = {}
        for mapping in candidates:
            version = self._versions.raw_get(mapping.policy_version_id)
            if version is None:
                continue
            policy = self._policies.raw_get(version.policy_id)
            if policy is None or policy.workspace_id != workspace_id or policy.is_deleted():
                continue
            latest[mapping.compliance_article_id] = mapping  # later created_at overwrites
        return list(latest.values())


class FakeComplianceAssessmentRepository(ComplianceAssessmentRepository):
    def __init__(self) -> None:
        self._assessments: dict[uuid.UUID, ComplianceAssessment] = {}

    async def get_by_id(self, workspace_id, assessment_id):
        assessment = self._assessments.get(assessment_id)
        if assessment and assessment.workspace_id == workspace_id:
            return assessment
        return None

    async def list_by_workspace(self, workspace_id, *, page=0, size=20):
        items = sorted(
            (a for a in self._assessments.values() if a.workspace_id == workspace_id),
            key=lambda a: a.assessment_date, reverse=True,
        )
        return items[page * size : (page + 1) * size], len(items)

    async def add(self, assessment):
        self._assessments[assessment.id] = assessment

    async def update(self, assessment):
        self._assessments[assessment.id] = assessment


_GAP_SEVERITY_RANK = {Severity.CRITICAL: 0, Severity.HIGH: 1, Severity.MEDIUM: 2, Severity.LOW: 3}


class FakeComplianceGapRepository(ComplianceGapRepository):
    def __init__(self) -> None:
        self._gaps: dict[uuid.UUID, ComplianceGap] = {}
        self._workspace_by_assessment: dict[uuid.UUID, uuid.UUID] = {}

    async def get_by_id(self, gap_id):
        return self._gaps.get(gap_id)

    async def list_by_assessment(self, assessment_id):
        return [g for g in self._gaps.values() if g.assessment_id == assessment_id]

    async def list_open_by_workspace(self, workspace_id, *, limit=10):
        items = [
            g for g in self._gaps.values()
            if g.status == GapStatus.OPEN and self._workspace_by_assessment.get(g.assessment_id) == workspace_id
        ]
        items.sort(key=lambda g: (_GAP_SEVERITY_RANK.get(g.severity, 99), -g.created_at.timestamp()))
        return items[:limit]

    async def add(self, gap):
        self._gaps[gap.id] = gap

    async def update(self, gap):
        self._gaps[gap.id] = gap

    # test helper - real repo derives this via a JOIN through
    # compliance_assessments; ComplianceGap itself has no workspace_id.
    def register_assessment_workspace(self, assessment_id: uuid.UUID, workspace_id: uuid.UUID) -> None:
        self._workspace_by_assessment[assessment_id] = workspace_id


class FakeComplianceEvidenceRepository(ComplianceEvidenceRepository):
    def __init__(self) -> None:
        self._evidence: dict[uuid.UUID, ComplianceEvidence] = {}

    async def get_by_id(self, workspace_id, evidence_id):
        evidence = self._evidence.get(evidence_id)
        if evidence and evidence.workspace_id == workspace_id:
            return evidence
        return None

    async def list_by_workspace(self, workspace_id, *, assessment_id=None, page=0, size=20):
        items = [
            e for e in self._evidence.values()
            if e.workspace_id == workspace_id and not e.is_deleted()
        ]
        if assessment_id is not None:
            items = [e for e in items if e.assessment_id == assessment_id]
        items.sort(key=lambda e: e.created_at, reverse=True)
        return items[page * size : (page + 1) * size], len(items)

    async def add(self, evidence):
        self._evidence[evidence.id] = evidence

    async def update(self, evidence):
        self._evidence[evidence.id] = evidence


class FakeDashboardWidgetRepository(DashboardWidgetRepository):
    def __init__(self) -> None:
        self._widgets: dict[uuid.UUID, DashboardWidget] = {}

    async def get_by_id(self, widget_id):
        return self._widgets.get(widget_id)

    async def list_by_user(self, workspace_id, user_id):
        items = [
            w for w in self._widgets.values()
            if w.workspace_id == workspace_id and w.user_id == user_id
        ]
        items.sort(key=lambda w: w.position)
        return items

    async def add(self, widget):
        self._widgets[widget.id] = widget

    async def update(self, widget):
        self._widgets[widget.id] = widget

    async def delete(self, widget_id):
        self._widgets.pop(widget_id, None)


class FakeMaskingRuleRepository(MaskingRuleRepository):
    def __init__(self) -> None:
        self._rules: dict[uuid.UUID, MaskingRule] = {}

    async def get_by_id(self, rule_id):
        return self._rules.get(rule_id)

    async def list_by_workspace(self, workspace_id):
        items = [r for r in self._rules.values() if r.workspace_id == workspace_id]
        items.sort(key=lambda r: r.created_at)
        return items

    async def add(self, rule):
        self._rules[rule.id] = rule

    async def update(self, rule):
        self._rules[rule.id] = rule

    async def delete(self, rule_id):
        self._rules.pop(rule_id, None)


class FakeFileStorage(FileStorage):
    def __init__(self) -> None:
        self.saved: dict[str, bytes] = {}
        self._next_id = 1

    async def save(self, *, workspace_id: str, file_name: str, content: bytes) -> StoredFile:
        path = f"fake://{workspace_id}/{self._next_id}-{file_name}"
        self._next_id += 1
        self.saved[path] = content
        return StoredFile(storage_path=path, size_bytes=len(content))

    async def load(self, storage_path: str) -> bytes:
        return self.saved[storage_path]

    async def delete(self, storage_path: str) -> None:
        self.saved.pop(storage_path, None)


class FakeRagDocumentRepository(RagDocumentRepository):
    def __init__(self, documents: list[RagDocument] | None = None) -> None:
        self._documents = {d.id: d for d in (documents or [])}

    async def get_by_id(self, document_id):
        return self._documents.get(document_id)

    async def list_by_workspace(
        self, workspace_id, *, source_type=None, framework_id=None, status=None, keyword=None,
        page=0, size=20,
    ):
        items = [d for d in self._documents.values() if d.workspace_id in (workspace_id, None)]
        if source_type is not None:
            items = [d for d in items if d.source_type == source_type]
        if framework_id is not None:
            items = [d for d in items if d.framework_id == framework_id]
        if status is not None:
            items = [d for d in items if d.status == status]
        if keyword:
            items = [d for d in items if keyword.lower() in d.title.lower()]
        items.sort(key=lambda d: d.updated_at, reverse=True)
        return items[page * size : (page + 1) * size], len(items)

    async def add(self, document):
        self._documents[document.id] = document

    async def update(self, document):
        self._documents[document.id] = document

    # test helper
    def raw_get(self, document_id) -> RagDocument | None:
        return self._documents.get(document_id)


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def _keyword_score(query: str, content: str) -> float:
    query_words = set(query.lower().split())
    if not query_words:
        return 0.0
    content_words = set(content.lower().split())
    return len(query_words & content_words) / len(query_words)


class FakeRagChunkRepository(RagChunkRepository):
    """Needs the matching FakeRagDocumentRepository to resolve each chunk's
    owning document for status/workspace/framework filtering and to fill in
    RetrievedChunk's joined metadata - mirrors the real repository's SQL
    JOIN. Scoring is a simplified stand-in (manual cosine similarity +
    word-overlap keyword score), not pgvector/tsvector, but preserves the
    same ranking shape for testing rerank/citation logic downstream."""

    def __init__(self, document_repository: FakeRagDocumentRepository) -> None:
        self._chunks: dict[uuid.UUID, RagChunk] = {}
        self._documents = document_repository

    async def add_batch(self, chunks):
        for chunk in chunks:
            self._chunks[chunk.id] = chunk

    async def list_by_document(self, document_id):
        return sorted(
            (c for c in self._chunks.values() if c.document_id == document_id),
            key=lambda c: c.chunk_index,
        )

    async def delete_by_document(self, document_id):
        self._chunks = {cid: c for cid, c in self._chunks.items() if c.document_id != document_id}

    async def hybrid_search(
        self, workspace_id, query_text, query_embedding, *, framework_id=None, tags=None,
        top_k=8, vector_weight=0.7, keyword_weight=0.3,
    ):
        results: list[RetrievedChunk] = []
        for chunk in self._chunks.values():
            if chunk.embedding is None:
                continue
            document = self._documents.raw_get(chunk.document_id)
            if document is None or document.status != RagDocumentStatus.ACTIVE:
                continue
            if document.workspace_id is not None and document.workspace_id != workspace_id:
                continue
            if framework_id is not None and document.framework_id != framework_id:
                continue
            if tags and not (set(tags) & set(document.tags)):
                continue

            vector_score = _cosine_similarity(chunk.embedding, query_embedding)
            keyword_score = _keyword_score(query_text, chunk.content)
            hybrid_score = vector_score * vector_weight + keyword_score * keyword_weight
            results.append(
                RetrievedChunk(
                    chunk_id=chunk.id, document_id=chunk.document_id, document_title=document.title,
                    source_type=document.source_type, framework_id=document.framework_id,
                    chunk_index=chunk.chunk_index, content=chunk.content,
                    vector_score=vector_score, keyword_score=keyword_score, hybrid_score=hybrid_score,
                    document_updated_at=document.updated_at,
                )
            )
        results.sort(key=lambda r: r.hybrid_score, reverse=True)
        return results[:top_k]


class FakeEmbeddingProvider(EmbeddingProvider):
    """Deterministic bag-of-words embedding (not a real model): each word
    hashes to a fixed axis, so text sharing more words produces higher
    cosine similarity - enough to exercise ranking without a real API."""

    def __init__(self, dimension: int = 16, model: str = "fake-embedding") -> None:
        self._dimension = dimension
        self._model = model
        self.requests: list[list[str]] = []

    @property
    def provider_name(self) -> str:
        return "fake"

    @property
    def model_name(self) -> str:
        return self._model

    @property
    def dimension(self) -> int:
        return self._dimension

    async def embed(self, texts: list[str]) -> list[list[float]]:
        self.requests.append(list(texts))
        return [self._embed_one(text) for text in texts]

    def _embed_one(self, text: str) -> list[float]:
        vector = [0.0] * self._dimension
        for word in text.lower().split():
            vector[hash(word) % self._dimension] += 1.0
        return vector


class FailingEmbeddingProvider(EmbeddingProvider):
    """Always raises - exercises RagIndexingService's failure path without
    a real API dependency."""

    def __init__(self, error_factory) -> None:
        self._error_factory = error_factory

    @property
    def provider_name(self) -> str:
        return "failing"

    @property
    def model_name(self) -> str:
        return "failing-model"

    @property
    def dimension(self) -> int:
        return 16

    async def embed(self, texts: list[str]) -> list[list[float]]:
        raise self._error_factory()


class FakeRedisClient:
    """Minimal in-memory stand-in for redis.asyncio.Redis, covering the
    subset of the API RedisRateLimiter (incr/expire/ttl) and
    DashboardDataService's cache (get/set) use - not a full Redis
    reimplementation."""

    def __init__(self, *, fail: bool = False) -> None:
        self._store: dict[str, str] = {}
        self._ttls: dict[str, int] = {}
        self._fail = fail  # simulates a Redis outage, for fail-open tests

    async def incr(self, key: str) -> int:
        self._raise_if_failing()
        value = int(self._store.get(key, 0)) + 1
        self._store[key] = str(value)
        return value

    async def expire(self, key: str, seconds: int) -> None:
        self._raise_if_failing()
        self._ttls[key] = seconds

    async def ttl(self, key: str) -> int:
        self._raise_if_failing()
        return self._ttls.get(key, -1)

    async def get(self, key: str) -> str | None:
        self._raise_if_failing()
        return self._store.get(key)

    async def set(self, key: str, value: str, ex: int | None = None) -> None:
        self._raise_if_failing()
        self._store[key] = value
        if ex is not None:
            self._ttls[key] = ex

    async def delete(self, key: str) -> None:
        self._raise_if_failing()
        self._store.pop(key, None)
        self._ttls.pop(key, None)

    def _raise_if_failing(self) -> None:
        if self._fail:
            from redis.exceptions import ConnectionError as RedisConnectionError

            raise RedisConnectionError("simulated Redis outage")


class FakeTextExtractor(TextExtractor):
    def __init__(self, fixed_text: str | None = None) -> None:
        self._fixed_text = fixed_text

    def extract(self, *, file_name: str, content: bytes) -> str:
        if self._fixed_text is not None:
            return self._fixed_text
        return content.decode("utf-8", errors="replace")


class FakeNotificationRepository(NotificationRepository):
    def __init__(self, notifications: list[Notification] | None = None) -> None:
        self._notifications = {n.id: n for n in (notifications or [])}

    async def get_by_id(self, notification_id):
        return self._notifications.get(notification_id)

    async def list_by_workspace(
        self, workspace_id, *, channel=None, status=None, recipient_user_id=None, page=0, size=20,
    ):
        items = [n for n in self._notifications.values() if n.workspace_id == workspace_id]
        if channel is not None:
            items = [n for n in items if n.channel == channel]
        if status is not None:
            items = [n for n in items if n.status == status]
        if recipient_user_id is not None:
            items = [n for n in items if n.recipient_user_id == recipient_user_id]
        items.sort(key=lambda n: n.created_at, reverse=True)
        return items[page * size : (page + 1) * size], len(items)

    async def list_due_retries(self, now, *, limit=100):
        due = [
            n for n in self._notifications.values()
            if n.status == NotificationStatus.RETRYING
            and n.next_retry_at is not None and n.next_retry_at <= now
        ]
        due.sort(key=lambda n: n.next_retry_at)
        return due[:limit]

    async def count_unread(self, workspace_id, recipient_user_id):
        return sum(
            1 for n in self._notifications.values()
            if n.workspace_id == workspace_id and n.channel == NotificationChannel.SYSTEM
            and n.recipient_user_id == recipient_user_id and n.read_at is None
        )

    async def add(self, notification):
        self._notifications[notification.id] = notification

    async def update(self, notification):
        self._notifications[notification.id] = notification


class FakeNotificationTemplateRepository(NotificationTemplateRepository):
    def __init__(self, templates: list[NotificationTemplate] | None = None) -> None:
        self._templates = {t.id: t for t in (templates or [])}

    async def get_by_id(self, template_id):
        return self._templates.get(template_id)

    async def get_by_code(self, workspace_id, code, channel):
        return next(
            (
                t for t in self._templates.values()
                if t.workspace_id == workspace_id and t.code == code and t.channel == channel
            ),
            None,
        )

    async def list_by_workspace(self, workspace_id, *, channel=None, page=0, size=20):
        items = [t for t in self._templates.values() if t.workspace_id == workspace_id]
        if channel is not None:
            items = [t for t in items if t.channel == channel]
        items.sort(key=lambda t: t.name)
        return items[page * size : (page + 1) * size], len(items)

    async def add(self, template):
        self._templates[template.id] = template

    async def update(self, template):
        self._templates[template.id] = template


class FakeNotificationChannelConfigRepository(NotificationChannelConfigRepository):
    def __init__(self, configs: list[NotificationChannelConfig] | None = None) -> None:
        self._configs = {c.id: c for c in (configs or [])}

    async def get_by_id(self, config_id):
        return self._configs.get(config_id)

    async def get_by_channel(self, workspace_id, channel):
        return next(
            (c for c in self._configs.values() if c.workspace_id == workspace_id and c.channel == channel),
            None,
        )

    async def list_by_workspace(self, workspace_id):
        return [c for c in self._configs.values() if c.workspace_id == workspace_id]

    async def add(self, config):
        self._configs[config.id] = config

    async def update(self, config):
        self._configs[config.id] = config


class FakeNotificationSender(NotificationSender):
    """Scriptable single-channel sender - error_factory (if set) is called
    on every send(); otherwise send() succeeds and records the notification."""

    def __init__(self, channel: NotificationChannel, *, error_factory=None) -> None:
        self._channel = channel
        self._error_factory = error_factory
        self.sent: list[Notification] = []

    @property
    def channel(self) -> NotificationChannel:
        return self._channel

    async def send(self, notification, config) -> None:
        if self._error_factory is not None:
            raise self._error_factory()
        self.sent.append(notification)


class FakeFileRepository(FileRepository):
    def __init__(self, files: list[FileAsset] | None = None) -> None:
        self._files = {f.id: f for f in (files or [])}

    async def get_by_id(self, file_id):
        return self._files.get(file_id)

    async def list_by_workspace(self, workspace_id, *, category=None, keyword=None, page=0, size=20):
        items = [
            f for f in self._files.values()
            if f.workspace_id == workspace_id and not f.is_deleted()
        ]
        if category is not None:
            items = [f for f in items if f.category == category]
        if keyword:
            items = [f for f in items if keyword.lower() in f.file_name.lower()]
        items.sort(key=lambda f: f.updated_at, reverse=True)
        return items[page * size : (page + 1) * size], len(items)

    async def add(self, file):
        self._files[file.id] = file

    async def update(self, file):
        self._files[file.id] = file

    # test helper
    def raw_get(self, file_id) -> FileAsset | None:
        return self._files.get(file_id)


class FakeFileVersionRepository(FileVersionRepository):
    def __init__(self, versions: list[FileVersion] | None = None) -> None:
        self._versions = {v.id: v for v in (versions or [])}

    async def get_by_id(self, version_id):
        return self._versions.get(version_id)

    async def list_by_file(self, file_id):
        return sorted(
            (v for v in self._versions.values() if v.file_id == file_id),
            key=lambda v: v.version_number, reverse=True,
        )

    async def add(self, version):
        self._versions[version.id] = version

    async def update(self, version):
        self._versions[version.id] = version


class FakeFilePermissionRepository(FilePermissionRepository):
    def __init__(self) -> None:
        self._grants: list[FilePermissionGrant] = []

    async def list_by_file(self, file_id):
        return [g for g in self._grants if g.file_id == file_id]

    async def add(self, grant):
        self._grants.append(grant)

    async def revoke(self, file_id, principal_type, principal_id):
        self._grants = [
            g for g in self._grants
            if not (g.file_id == file_id and g.principal_type.value == principal_type and g.principal_id == principal_id)
        ]


class FakeVirusScanner(VirusScanner):
    """Scriptable stand-in - not the EICAR-detecting heuristic itself
    (that's tested directly against infrastructure/security/
    heuristic_virus_scanner.py), just a controllable result for exercising
    FileProcessingService's branching."""

    def __init__(self, *, is_clean: bool = True, signature: str | None = None, engine: str = "fake-scanner") -> None:
        self._is_clean = is_clean
        self._signature = signature
        self._engine = engine
        self.scanned_content: list[bytes] = []

    async def scan(self, content: bytes) -> ScanResult:
        self.scanned_content.append(content)
        return ScanResult(is_clean=self._is_clean, engine=self._engine, signature=self._signature)


class FakeOcrProvider(OcrProvider):
    def __init__(
        self, *, supports_all: bool = True, text: str = "extracted text", error_factory=None,
    ) -> None:
        self._supports_all = supports_all
        self._text = text
        self._error_factory = error_factory

    def supports(self, *, content_type, file_name) -> bool:
        return self._supports_all

    async def extract_text(self, *, file_name, content_type, content) -> OcrResult:
        if self._error_factory is not None:
            raise self._error_factory()
        return OcrResult(text=self._text, engine="fake-ocr")
