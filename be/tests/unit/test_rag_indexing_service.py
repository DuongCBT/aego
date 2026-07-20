import uuid

import pytest

from application.services.rag_indexing_service import RagIndexingService
from domain.entities.rag import RagDocument
from domain.exceptions.errors import AIProviderTransientError, BusinessRuleViolationError, EntityNotFoundError
from domain.value_objects.rag import RagIndexingStatus, RagSourceType
from tests.fakes import (
    FailingEmbeddingProvider,
    FakeAuditLogRepository,
    FakeEmbeddingProvider,
    FakeFileStorage,
    FakeRagChunkRepository,
    FakeRagDocumentRepository,
    FakeTextExtractor,
)

WORKSPACE_ID = uuid.uuid4()
ACTOR_ID = uuid.uuid4()


def _make_document(**overrides) -> RagDocument:
    document = RagDocument.create(
        WORKSPACE_ID, "PDPL Article 18", RagSourceType.REGULATION, created_by=ACTOR_ID,
    )
    for key, value in overrides.items():
        setattr(document, key, value)
    return document


@pytest.fixture
def service_ctx():
    documents = FakeRagDocumentRepository()
    chunks = FakeRagChunkRepository(documents)
    embedder = FakeEmbeddingProvider()
    storage = FakeFileStorage()
    extractor = FakeTextExtractor()
    audit = FakeAuditLogRepository()
    service = RagIndexingService(
        documents, chunks, embedder, storage, extractor, audit,
        chunk_size_tokens=50, overlap_ratio=0.1,
    )
    return service, documents, chunks, embedder, storage, audit


async def test_index_document_creates_chunks_with_embeddings(service_ctx):
    service, documents, chunks, embedder, _storage, audit = service_ctx
    document = _make_document()
    await documents.add(document)

    await service.index_document(document.id, "Personal data must be classified carefully.", ACTOR_ID)

    refreshed = documents.raw_get(document.id)
    assert refreshed.indexing_status == RagIndexingStatus.COMPLETED
    assert refreshed.indexing_error is None
    stored_chunks = await chunks.list_by_document(document.id)
    assert len(stored_chunks) == 1
    assert stored_chunks[0].embedding is not None
    assert stored_chunks[0].embedding_model == embedder.model_name
    assert stored_chunks[0].embedding_version == 1
    assert "RAG_DOCUMENT_INDEXED" in audit.actions()


async def test_index_document_with_no_extractable_text_fails_gracefully(service_ctx):
    service, documents, chunks, _embedder, _storage, _audit = service_ctx
    document = _make_document()
    await documents.add(document)

    await service.index_document(document.id, "   ", ACTOR_ID)

    refreshed = documents.raw_get(document.id)
    assert refreshed.indexing_status == RagIndexingStatus.FAILED
    assert refreshed.indexing_error == "No extractable text content"
    assert await chunks.list_by_document(document.id) == []


async def test_index_document_embedding_failure_marks_document_failed(service_ctx):
    documents = FakeRagDocumentRepository()
    chunk_repo = FakeRagChunkRepository(documents)
    failing_embedder = FailingEmbeddingProvider(lambda: AIProviderTransientError("rate limited"))
    service = RagIndexingService(
        documents, chunk_repo, failing_embedder, FakeFileStorage(), FakeTextExtractor(),
        FakeAuditLogRepository(), chunk_size_tokens=50, overlap_ratio=0.1,
    )
    document = _make_document()
    await documents.add(document)

    await service.index_document(document.id, "Some real content to embed.", ACTOR_ID)

    refreshed = documents.raw_get(document.id)
    assert refreshed.indexing_status == RagIndexingStatus.FAILED
    assert "rate limited" in refreshed.indexing_error


async def test_index_document_for_deleted_document_is_a_noop(service_ctx):
    service, _documents, chunks, _embedder, _storage, audit = service_ctx
    await service.index_document(uuid.uuid4(), "text", ACTOR_ID)
    assert audit.actions() == []


async def test_reindex_bumps_embedding_version_and_replaces_chunks(service_ctx):
    service, documents, chunks, _embedder, storage, _audit = service_ctx
    document = _make_document()
    await documents.add(document)
    stored = await storage.save(workspace_id=str(WORKSPACE_ID), file_name="doc.txt", content=b"Original text content.")
    document.original_storage_path = stored.storage_path
    document.original_file_name = "doc.txt"
    await documents.update(document)

    await service.index_document(document.id, "Original text content.", ACTOR_ID)
    first_chunks = await chunks.list_by_document(document.id)
    assert first_chunks[0].embedding_version == 1

    refreshed = await service.reindex_document(WORKSPACE_ID, document.id, ACTOR_ID)

    assert refreshed.indexing_status == RagIndexingStatus.COMPLETED
    second_chunks = await chunks.list_by_document(document.id)
    assert len(second_chunks) == 1
    assert second_chunks[0].embedding_version == 2


async def test_reindex_without_stored_file_raises(service_ctx):
    service, documents, _chunks, _embedder, _storage, _audit = service_ctx
    document = _make_document()
    await documents.add(document)

    with pytest.raises(BusinessRuleViolationError):
        await service.reindex_document(WORKSPACE_ID, document.id, ACTOR_ID)


async def test_reindex_unknown_document_raises(service_ctx):
    service, *_ = service_ctx
    with pytest.raises(EntityNotFoundError):
        await service.reindex_document(WORKSPACE_ID, uuid.uuid4(), ACTOR_ID)


async def test_reindex_from_another_workspace_raises(service_ctx):
    service, documents, _chunks, _embedder, storage, _audit = service_ctx
    document = _make_document()
    await documents.add(document)
    stored = await storage.save(workspace_id=str(WORKSPACE_ID), file_name="doc.txt", content=b"text")
    document.original_storage_path = stored.storage_path
    await documents.update(document)

    with pytest.raises(EntityNotFoundError):
        await service.reindex_document(uuid.uuid4(), document.id, ACTOR_ID)
