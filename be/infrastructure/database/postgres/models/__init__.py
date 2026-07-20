"""Import every ORM model here so Base.metadata is fully populated (Alembic
env.py imports this package). The SQL migrations in ../../migrations/postgres
are the authoritative schema; these models mirror them column-for-column.
Never run Base.metadata.create_all() against a migration-managed database."""

from infrastructure.database.postgres.models.audit_log import AuditLogModel
from infrastructure.database.postgres.models.dashboard import DashboardWidgetModel
from infrastructure.database.postgres.models.department import DepartmentModel
from infrastructure.database.postgres.models.masking_rule import MaskingRuleModel
from infrastructure.database.postgres.models.compliance import (
    ComplianceArticleModel,
    ComplianceAssessmentModel,
    ComplianceControlModel,
    ComplianceEvidenceModel,
    ComplianceFrameworkModel,
    ComplianceGapModel,
    ComplianceTemplateArticleModel,
    ComplianceTemplateModel,
    ComplianceTemplateRuleModel,
    PolicyComplianceModel,
)
from infrastructure.database.postgres.models.file import (
    FileModel,
    FilePermissionModel,
    FileVersionModel,
)
from infrastructure.database.postgres.models.notification import (
    NotificationChannelConfigModel,
    NotificationModel,
    NotificationTemplateModel,
)
from infrastructure.database.postgres.models.policy import PolicyModel, PolicyVersionModel
from infrastructure.database.postgres.models.rag import RagDocumentChunkModel, RagDocumentModel
from infrastructure.database.postgres.models.user import (
    PermissionModel,
    RoleModel,
    UserModel,
    role_permissions,
    user_roles,
)
from infrastructure.database.postgres.models.workspace import WorkspaceModel

__all__ = [
    "AuditLogModel",
    "DashboardWidgetModel",
    "DepartmentModel",
    "MaskingRuleModel",
    "ComplianceArticleModel",
    "ComplianceAssessmentModel",
    "ComplianceControlModel",
    "ComplianceEvidenceModel",
    "ComplianceFrameworkModel",
    "ComplianceGapModel",
    "ComplianceTemplateArticleModel",
    "ComplianceTemplateModel",
    "ComplianceTemplateRuleModel",
    "FileModel",
    "FilePermissionModel",
    "FileVersionModel",
    "NotificationChannelConfigModel",
    "NotificationModel",
    "NotificationTemplateModel",
    "PolicyComplianceModel",
    "PolicyModel",
    "PolicyVersionModel",
    "RagDocumentChunkModel",
    "RagDocumentModel",
    "PermissionModel",
    "RoleModel",
    "UserModel",
    "role_permissions",
    "user_roles",
    "WorkspaceModel",
]
