import uuid

import pytest

from application.services.rag_ingestion_service import RagIngestionService
from domain.exceptions.errors import BusinessRuleViolationError, EntityNotFoundError
from domain.value_objects.rag import RagDocumentStatus, RagSourceType
from tests.fakes import (
    FakeAuditLogRepository,
    FakeFileStorage,
    FakeRagDocumentRepository,
    FakeTextExtractor,
)

WORKSPACE_ID = uuid.uuid4()
ACTOR_ID = uuid.uuid4()


@pytest.fixture
def service_ctx():
    documents = FakeRagDocumentRepository()
    storage = FakeFileStorage()
    extractor = FakeTextExtractor()
    audit = FakeAuditLogRepository()
    service = RagIngestionService(
        documents, storage, extractor, audit, max_upload_size_bytes=1024,
    )
    return service, documents, storage, audit


async def test_upload_with_file_extracts_text_and_stores_original(service_ctx):
    service, _documents, storage, audit = service_ctx

    document, text = await service.upload_document(
        workspace_id=WORKSPACE_ID, title="PDPL Article 18", source_type=RagSourceType.REGULATION,
        actor_id=ACTOR_ID, file_name="pdpl.txt", content_type="text/plain",
        content=b"Personal data must be classified.",
    )

    assert text == "Personal data must be classified."
    assert document.original_storage_path in storage.saved
    assert document.status == RagDocumentStatus.ACTIVE
    assert document.document_version == 1
    assert "RAG_DOCUMENT_UPLOADED" in audit.actions()


async def test_upload_with_raw_text_stores_no_file(service_ctx):
    service, _documents, storage, _audit = service_ctx

    document, text = await service.upload_document(
        workspace_id=WORKSPACE_ID, title="Internal SOP", source_type=RagSourceType.ENTERPRISE_DOC,
        actor_id=ACTOR_ID, raw_text="Follow the escalation procedure.",
    )

    assert text == "Follow the escalation procedure."
    assert document.original_storage_path is None
    assert storage.saved == {}


async def test_upload_without_file_or_text_raises(service_ctx):
    service, *_ = service_ctx
    with pytest.raises(BusinessRuleViolationError):
        await service.upload_document(
            workspace_id=WORKSPACE_ID, title="Empty", source_type=RagSourceType.ENTERPRISE_DOC,
            actor_id=ACTOR_ID,
        )


async def test_upload_oversized_file_raises(service_ctx):
    service, *_ = service_ctx
    with pytest.raises(BusinessRuleViolationError):
        await service.upload_document(
            workspace_id=WORKSPACE_ID, title="Too Big", source_type=RagSourceType.ENTERPRISE_DOC,
            actor_id=ACTOR_ID, file_name="big.txt", content=b"x" * 2000,
        )


async def test_upload_new_version_supersedes_the_previous_one(service_ctx):
    service, documents, _storage, _audit = service_ctx
    first, _ = await service.upload_document(
        workspace_id=WORKSPACE_ID, title="PDPL", source_type=RagSourceType.REGULATION,
        actor_id=ACTOR_ID, raw_text="Version 1 text",
    )

    second, _ = await service.upload_document(
        workspace_id=WORKSPACE_ID, title="PDPL", source_type=RagSourceType.REGULATION,
        actor_id=ACTOR_ID, raw_text="Version 2 text", supersedes_document_id=first.id,
    )

    assert second.document_version == 2
    refreshed_first = documents.raw_get(first.id)
    assert refreshed_first.status == RagDocumentStatus.SUPERSEDED


async def test_upload_new_version_for_unknown_document_raises(service_ctx):
    service, *_ = service_ctx
    with pytest.raises(EntityNotFoundError):
        await service.upload_document(
            workspace_id=WORKSPACE_ID, title="PDPL", source_type=RagSourceType.REGULATION,
            actor_id=ACTOR_ID, raw_text="text", supersedes_document_id=uuid.uuid4(),
        )


async def test_upload_new_version_from_another_workspace_raises(service_ctx):
    service, documents, _storage, _audit = service_ctx
    first, _ = await service.upload_document(
        workspace_id=WORKSPACE_ID, title="PDPL", source_type=RagSourceType.REGULATION,
        actor_id=ACTOR_ID, raw_text="Version 1",
    )

    with pytest.raises(EntityNotFoundError):
        await service.upload_document(
            workspace_id=uuid.uuid4(), title="PDPL", source_type=RagSourceType.REGULATION,
            actor_id=ACTOR_ID, raw_text="Version 2", supersedes_document_id=first.id,
        )


async def test_delete_document_soft_deletes(service_ctx):
    service, documents, _storage, audit = service_ctx
    document, _ = await service.upload_document(
        workspace_id=WORKSPACE_ID, title="Doc", source_type=RagSourceType.ENTERPRISE_DOC,
        actor_id=ACTOR_ID, raw_text="text",
    )

    await service.delete_document(WORKSPACE_ID, document.id, ACTOR_ID)

    assert documents.raw_get(document.id).status == RagDocumentStatus.DELETED
    assert "RAG_DOCUMENT_DELETED" in audit.actions()


async def test_get_document_from_another_workspace_raises(service_ctx):
    service, *_ = service_ctx
    document, _ = await service.upload_document(
        workspace_id=WORKSPACE_ID, title="Doc", source_type=RagSourceType.ENTERPRISE_DOC,
        actor_id=ACTOR_ID, raw_text="text",
    )
    with pytest.raises(EntityNotFoundError):
        await service.get_document(uuid.uuid4(), document.id)


async def test_global_corpus_document_readable_from_any_workspace(service_ctx):
    service, *_ = service_ctx
    document, _ = await service.upload_document(
        workspace_id=None, title="GDPR", source_type=RagSourceType.REGULATION,
        actor_id=ACTOR_ID, raw_text="GDPR text",
    )
    fetched = await service.get_document(WORKSPACE_ID, document.id)
    assert fetched.id == document.id
