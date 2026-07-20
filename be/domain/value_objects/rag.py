from enum import StrEnum


class RagSourceType(StrEnum):
    """docs/08-ai/04-rag-design.md §5 knowledge sources; matches the
    rag_documents.source_type CHECK constraint in V6__vector_store.sql."""

    REGULATION = "REGULATION"
    INTERNAL_POLICY = "INTERNAL_POLICY"
    COMPLIANCE_TEMPLATE = "COMPLIANCE_TEMPLATE"
    POLICY_HISTORY = "POLICY_HISTORY"
    ENTERPRISE_DOC = "ENTERPRISE_DOC"


class RagDocumentStatus(StrEnum):
    """Business status. Matches rag_documents.status CHECK constraint."""

    ACTIVE = "ACTIVE"
    SUPERSEDED = "SUPERSEDED"
    DELETED = "DELETED"


class RagIndexingStatus(StrEnum):
    """Pipeline status (docs §6: Upload -> ... -> Index Update), distinct
    from RagDocumentStatus the same way ComplianceAssessment.status is
    distinct from the compliance verdict (see compliance module) - one
    tracks the ingestion process, the other the document's business
    lifecycle. Matches rag_documents.indexing_status (V10)."""

    PENDING = "PENDING"
    CHUNKING = "CHUNKING"
    EMBEDDING = "EMBEDDING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
