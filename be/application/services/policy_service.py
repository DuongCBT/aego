import uuid

from domain.entities.audit_log import AuditLog
from domain.entities.policy import Policy
from domain.entities.policy_version import PolicyVersion
from domain.exceptions.errors import (
    BusinessRuleViolationError,
    DuplicateEntityError,
    EntityNotFoundError,
)
from domain.repositories.audit_log_repository import AuditLogRepository
from domain.repositories.policy_repository import PolicyRepository
from domain.repositories.policy_version_repository import PolicyVersionRepository
from domain.value_objects.enums import PolicyStatus, Severity

_MAX_CLONE_NAME_ATTEMPTS = 20


class PolicyService:
    """Orchestrates policy metadata + version-lifecycle use cases.
    Business/content-level rules (graph validity, rule content) belong to the
    future Builder API — this service only owns metadata and the two status
    machines documented for the aggregate:

    - Policy.status   (Draft/InReview/Approved/Active/Suspended/Archived) —
      the policy's overall operational state (docs/03-domain/02-policy-lifecycle.md)
    - PolicyVersion.status (Draft/Review/Approved/Published/Archived) — the
      lifecycle of one immutable content snapshot (docs/05-database/04-versioning.md)

    The two machines are deliberately independent, not mirrored: a Policy
    that is already Active can still have a later Draft version worked on,
    submitted, approved and published without moving the Policy backward
    (docs/03-domain/02-policy-lifecycle.md: "Active: editing creates a new
    Draft Version" — it does not say activation regresses). Version review
    reuses the approval.submit/approve/reject permissions since they are the
    same conceptual action as Policy-level review, just on a different
    resource — docs/07-security/02-rbac.md defines no separate version.submit
    /approve/reject codes.

    PolicyVersion is a child entity of the Policy aggregate (not an
    independently referenceable root per docs/03-domain/01-domain-model.md),
    so its lifecycle stays inside this service rather than a separate one."""

    def __init__(
        self,
        policy_repository: PolicyRepository,
        policy_version_repository: PolicyVersionRepository,
        audit_log_repository: AuditLogRepository,
    ) -> None:
        self._policies = policy_repository
        self._versions = policy_version_repository
        self._audit_logs = audit_log_repository

    # -- Policy CRUD ---------------------------------------------------------

    async def create_policy(
        self,
        *,
        workspace_id: uuid.UUID,
        name: str,
        description: str | None,
        severity: Severity,
        owner_id: uuid.UUID,
    ) -> Policy:
        existing = await self._policies.get_by_name(workspace_id, name)
        if existing is not None:
            raise DuplicateEntityError("Policy", "name", name)

        policy = Policy.create(workspace_id, name, description, severity, owner_id)
        await self._policies.add(policy)

        initial_version = PolicyVersion.create_draft(policy.id, 1, owner_id)
        await self._versions.add(initial_version)

        await self._audit_logs.add(
            AuditLog.record(owner_id, "Policy", policy.id, "POLICY_CREATED", {"name": name})
        )
        return policy

    async def get_policy(self, workspace_id: uuid.UUID, policy_id: uuid.UUID) -> Policy:
        policy = await self._policies.get_by_id(workspace_id, policy_id)
        if policy is None or policy.is_deleted():
            raise EntityNotFoundError("Policy", str(policy_id))
        return policy

    async def list_policies(
        self,
        workspace_id: uuid.UUID,
        *,
        status: PolicyStatus | None = None,
        search: str | None = None,
        page: int = 0,
        size: int = 20,
    ) -> tuple[list[Policy], int]:
        return await self._policies.list_by_workspace(
            workspace_id, status=status, search=search, page=page, size=size
        )

    async def delete_policy(self, workspace_id: uuid.UUID, policy_id: uuid.UUID, actor_id: uuid.UUID) -> None:
        """Soft-delete (Policy.soft_delete() only allows this from Draft -
        docs/03-domain/02-policy-lifecycle.md: an in-review/active/archived
        policy must be Archived through the normal lifecycle instead)."""
        policy = await self.get_policy(workspace_id, policy_id)
        policy.soft_delete()
        await self._policies.update(policy)
        await self._audit_logs.add(
            AuditLog.record(actor_id, "Policy", policy.id, "POLICY_DELETED", {"name": policy.name})
        )

    # -- Clone -----------------------------------------------------------

    async def clone_policy(
        self, workspace_id: uuid.UUID, policy_id: uuid.UUID, actor_id: uuid.UUID
    ) -> Policy:
        """Creates a new Policy from the source's metadata as a fresh Draft
        (docs/06-api/03-policy-api.md: 'version history NOT copied'). Content
        carryover (Builder graph / rule document) is out of scope here and
        belongs to the Builder module — the clone starts with an empty v1
        Draft, same as a brand-new policy."""
        source = await self.get_policy(workspace_id, policy_id)
        name = await self._unique_clone_name(workspace_id, source.name)

        clone = await self.create_policy(
            workspace_id=workspace_id,
            name=name,
            description=source.description,
            severity=source.severity,
            owner_id=actor_id,
        )
        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "Policy", clone.id, "POLICY_CLONED", {"sourcePolicyId": str(source.id)}
            )
        )
        return clone

    async def _unique_clone_name(self, workspace_id: uuid.UUID, source_name: str) -> str:
        candidate = f"{source_name} (Copy)"
        if await self._policies.get_by_name(workspace_id, candidate) is None:
            return candidate
        for attempt in range(2, _MAX_CLONE_NAME_ATTEMPTS + 1):
            candidate = f"{source_name} (Copy {attempt})"
            if await self._policies.get_by_name(workspace_id, candidate) is None:
                return candidate
        raise BusinessRuleViolationError(
            f"Could not generate a unique name for cloning '{source_name}'"
        )

    # -- Policy status lifecycle (Approval / Status) --------------------------

    async def submit_for_review(
        self, workspace_id: uuid.UUID, policy_id: uuid.UUID, actor_id: uuid.UUID
    ) -> Policy:
        return await self._transition(
            workspace_id, policy_id, actor_id, PolicyStatus.IN_REVIEW, "POLICY_SUBMITTED"
        )

    async def approve(
        self, workspace_id: uuid.UUID, policy_id: uuid.UUID, actor_id: uuid.UUID
    ) -> Policy:
        return await self._transition(
            workspace_id, policy_id, actor_id, PolicyStatus.APPROVED, "POLICY_APPROVED"
        )

    async def reject(
        self, workspace_id: uuid.UUID, policy_id: uuid.UUID, actor_id: uuid.UUID
    ) -> Policy:
        return await self._transition(
            workspace_id, policy_id, actor_id, PolicyStatus.DRAFT, "POLICY_REJECTED"
        )

    async def activate(
        self, workspace_id: uuid.UUID, policy_id: uuid.UUID, actor_id: uuid.UUID
    ) -> Policy:
        return await self._transition(
            workspace_id, policy_id, actor_id, PolicyStatus.ACTIVE, "POLICY_ACTIVATED"
        )

    async def suspend(
        self, workspace_id: uuid.UUID, policy_id: uuid.UUID, actor_id: uuid.UUID
    ) -> Policy:
        return await self._transition(
            workspace_id, policy_id, actor_id, PolicyStatus.SUSPENDED, "POLICY_SUSPENDED"
        )

    async def resume(
        self, workspace_id: uuid.UUID, policy_id: uuid.UUID, actor_id: uuid.UUID
    ) -> Policy:
        return await self._transition(
            workspace_id, policy_id, actor_id, PolicyStatus.ACTIVE, "POLICY_RESUMED"
        )

    async def archive(
        self, workspace_id: uuid.UUID, policy_id: uuid.UUID, actor_id: uuid.UUID
    ) -> Policy:
        return await self._transition(
            workspace_id, policy_id, actor_id, PolicyStatus.ARCHIVED, "POLICY_ARCHIVED"
        )

    async def _transition(
        self,
        workspace_id: uuid.UUID,
        policy_id: uuid.UUID,
        actor_id: uuid.UUID,
        target: PolicyStatus,
        audit_action: str,
    ) -> Policy:
        policy = await self.get_policy(workspace_id, policy_id)
        previous_status = policy.status
        policy.transition_to(target)
        await self._policies.update(policy)
        await self._audit_logs.add(
            AuditLog.record(
                actor_id,
                "Policy",
                policy.id,
                audit_action,
                {"from": previous_status.value, "to": target.value},
            )
        )
        return policy

    # -- Version / History ------------------------------------------------

    async def list_versions(
        self, workspace_id: uuid.UUID, policy_id: uuid.UUID
    ) -> list[PolicyVersion]:
        await self.get_policy(workspace_id, policy_id)  # workspace-scoping guard
        return await self._versions.list_by_policy(policy_id)

    async def get_version(
        self, workspace_id: uuid.UUID, policy_id: uuid.UUID, version_id: uuid.UUID
    ) -> PolicyVersion:
        await self.get_policy(workspace_id, policy_id)
        version = await self._versions.get_by_id(version_id)
        if version is None or version.policy_id != policy_id:
            raise EntityNotFoundError("PolicyVersion", str(version_id))
        return version

    # -- Version review (independent of Policy.status) ----------------------

    async def submit_version(
        self, workspace_id: uuid.UUID, policy_id: uuid.UUID, version_id: uuid.UUID, actor_id: uuid.UUID
    ) -> PolicyVersion:
        return await self._transition_version(
            workspace_id, policy_id, version_id, actor_id, "submit_for_review", "VERSION_SUBMITTED"
        )

    async def approve_version(
        self, workspace_id: uuid.UUID, policy_id: uuid.UUID, version_id: uuid.UUID, actor_id: uuid.UUID
    ) -> PolicyVersion:
        return await self._transition_version(
            workspace_id, policy_id, version_id, actor_id, "approve", "VERSION_APPROVED"
        )

    async def reject_version(
        self, workspace_id: uuid.UUID, policy_id: uuid.UUID, version_id: uuid.UUID, actor_id: uuid.UUID
    ) -> PolicyVersion:
        return await self._transition_version(
            workspace_id, policy_id, version_id, actor_id, "reject", "VERSION_REJECTED"
        )

    async def _transition_version(
        self,
        workspace_id: uuid.UUID,
        policy_id: uuid.UUID,
        version_id: uuid.UUID,
        actor_id: uuid.UUID,
        entity_method: str,
        audit_action: str,
    ) -> PolicyVersion:
        version = await self.get_version(workspace_id, policy_id, version_id)
        getattr(version, entity_method)()  # raises InvalidStateTransitionError if illegal
        await self._versions.update(version)
        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "PolicyVersion", version.id, audit_action,
                {"versionNumber": version.version_number, "status": version.status.value},
            )
        )
        return version

    # -- Publish -----------------------------------------------------------

    async def publish_version(
        self, workspace_id: uuid.UUID, policy_id: uuid.UUID, version_id: uuid.UUID, actor_id: uuid.UUID
    ) -> PolicyVersion:
        """Approved -> Published. Supersedes the previously published version
        (at most one Published version per policy — DB partial-unique index)
        and advances policy.current_version. Content itself never changes;
        only status/pointers do (docs/05-database/04-versioning.md)."""
        policy = await self.get_policy(workspace_id, policy_id)
        version = await self.get_version(workspace_id, policy_id, version_id)

        # Must run BEFORE version.publish(): repositories may return live
        # references (in-memory fakes) or rely on SQLAlchemy autoflush, either
        # of which would make this query see `version` as already Published
        # if it ran after the mutation below - masking the real previous one.
        previous_published = await self._versions.get_published(policy_id)

        version.publish()  # raises InvalidStateTransitionError unless Approved

        if previous_published is not None and previous_published.id != version.id:
            previous_published.archive()
            await self._versions.update(previous_published)

        await self._versions.update(version)

        policy.current_version = version.version_number
        await self._policies.update(policy)

        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "PolicyVersion", version.id, "VERSION_PUBLISHED",
                {"versionNumber": version.version_number},
            )
        )
        return version

    # -- Rollback ----------------------------------------------------------

    async def restore_version(
        self,
        workspace_id: uuid.UUID,
        policy_id: uuid.UUID,
        source_version_id: uuid.UUID,
        actor_id: uuid.UUID,
    ) -> PolicyVersion:
        """Rollback: clones an old version's content references into a brand
        new Draft version. The source version is never modified (immutable
        history); at most one Draft may exist at a time."""
        await self.get_policy(workspace_id, policy_id)
        source = await self.get_version(workspace_id, policy_id, source_version_id)

        if await self._versions.get_current_draft(policy_id) is not None:
            raise BusinessRuleViolationError(
                "Policy already has a Draft version; publish, reject, or archive "
                "it before restoring another version"
            )

        existing_versions = await self._versions.list_by_policy(policy_id)
        next_number = (existing_versions[0].version_number + 1) if existing_versions else 1

        restored = PolicyVersion.restore_from(source, next_number, actor_id)
        await self._versions.add(restored)

        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "PolicyVersion", restored.id, "VERSION_RESTORED",
                {"sourceVersion": source.version_number, "newVersion": next_number},
            )
        )
        return restored
