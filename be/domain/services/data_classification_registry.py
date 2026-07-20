"""Data Classification (docs/07-security/04-data-classification.md §10-§18):
a static registry mapping resource type -> classification level. The doc
itself defines classification per TABLE/COLLECTION (§15's two tables), not
per row, so a lookup keyed by resource type is the faithful implementation
- it avoids a schema migration adding a classification column to every one
of the ~15 tables across two databases for a value that is constant per
type anyway."""

from domain.value_objects.data_classification import DataClassification

_DEFAULT = DataClassification.INTERNAL

# docs §15 "Database Classification" (PostgreSQL + MongoDB tables) plus the
# File module (not in the doc's fixed table set - classified here by the
# same reasoning the doc applies to Business Data, §10).
_REGISTRY: dict[str, DataClassification] = {
    # PostgreSQL
    "User": DataClassification.CONFIDENTIAL,
    "Role": DataClassification.INTERNAL,
    "Permission": DataClassification.INTERNAL,
    "Policy": DataClassification.CONFIDENTIAL,
    "PolicyVersion": DataClassification.CONFIDENTIAL,
    "AuditLog": DataClassification.CONFIDENTIAL,
    "ComplianceAssessment": DataClassification.CONFIDENTIAL,
    "ComplianceEvidence": DataClassification.CONFIDENTIAL,
    "ComplianceTemplate": DataClassification.CONFIDENTIAL,
    "ComplianceGap": DataClassification.CONFIDENTIAL,
    "Workspace": DataClassification.INTERNAL,
    "Department": DataClassification.INTERNAL,
    # MongoDB
    "BuilderGraph": DataClassification.CONFIDENTIAL,
    "AIConversation": DataClassification.CONFIDENTIAL,
    "AISuggestion": DataClassification.CONFIDENTIAL,
    "RagDocument": DataClassification.INTERNAL,  # "Document Metadata"
    "RagQuery": DataClassification.INTERNAL,  # "Knowledge Chunks" / "Vector References"
    # File module
    "File": DataClassification.CONFIDENTIAL,
    "FileVersion": DataClassification.CONFIDENTIAL,
    # Restricted (docs §8) - listed for completeness/documentation even
    # though these are never modeled as retrievable business rows.
    "RefreshToken": DataClassification.RESTRICTED,
    "PasswordHash": DataClassification.RESTRICTED,
    "ApiKey": DataClassification.RESTRICTED,
}


def classify_resource(resource_type: str) -> DataClassification:
    return _REGISTRY.get(resource_type, _DEFAULT)


def requires_encryption(classification: DataClassification) -> bool:
    """docs §18 Data Handling Requirements table."""
    return classification in (DataClassification.CONFIDENTIAL, DataClassification.RESTRICTED)


def requires_audit(classification: DataClassification) -> bool:
    return classification in (DataClassification.CONFIDENTIAL, DataClassification.RESTRICTED)


def requires_rbac(classification: DataClassification) -> bool:
    return classification != DataClassification.PUBLIC


def full_registry() -> dict[str, DataClassification]:
    """For the reference API endpoint (docs §27 Governance) - returns a copy
    so callers can't mutate the module-level registry."""
    return dict(_REGISTRY)
