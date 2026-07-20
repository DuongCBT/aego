import uuid

import pytest

from application.services.rag_indexing_service import RagIndexingService
from application.services.rag_retrieval_service import RagRetrievalService
from domain.entities.rag import RagDocument
from domain.value_objects.rag import RagSourceType
from tests.fakes import (
    FakeAuditLogRepository,
    FakeEmbeddingProvider,
    FakeFileStorage,
    FakeRagChunkRepository,
    FakeRagDocumentRepository,
    FakeTextExtractor,
)

WORKSPACE_ID = uuid.uuid4()
OTHER_WORKSPACE_ID = uuid.uuid4()
ACTOR_ID = uuid.uuid4()


@pytest.fixture
async def indexed_corpus():
    """Two documents, each indexed with one chunk, so retrieval tests exercise
    real chunking + embedding + hybrid_search end to end through the fakes."""
    documents = FakeRagDocumentRepository()
    chunks = FakeRagChunkRepository(documents)
    embedder = FakeEmbeddingProvider()
    audit = FakeAuditLogRepository()
    indexing = RagIndexingService(
        documents, chunks, embedder, FakeFileStorage(), FakeTextExtractor(), audit,
        chunk_size_tokens=50, overlap_ratio=0.1,
    )

    pdpl_framework_id = uuid.uuid4()
    pdpl_doc = RagDocument.create(
        WORKSPACE_ID, "PDPL Article 18", RagSourceType.REGULATION,
        framework_id=pdpl_framework_id, created_by=ACTOR_ID,
    )
    await documents.add(pdpl_doc)
    await indexing.index_document(pdpl_doc.id, "Personal data classification is required.", ACTOR_ID)

    hr_doc = RagDocument.create(
        WORKSPACE_ID, "Internal HR Policy", RagSourceType.INTERNAL_POLICY, created_by=ACTOR_ID,
    )
    await documents.add(hr_doc)
    await indexing.index_document(hr_doc.id, "Employee onboarding checklist and benefits.", ACTOR_ID)

    other_workspace_doc = RagDocument.create(
        OTHER_WORKSPACE_ID, "Foreign Tenant Doc", RagSourceType.ENTERPRISE_DOC, created_by=ACTOR_ID,
    )
    await documents.add(other_workspace_doc)
    await indexing.index_document(other_workspace_doc.id, "Personal data classification is required.", ACTOR_ID)

    retrieval = RagRetrievalService(
        chunks, embedder, audit, default_top_k=5, vector_weight=0.7, keyword_weight=0.3,
    )
    return {
        "retrieval": retrieval, "documents": documents, "audit": audit,
        "pdpl_doc": pdpl_doc, "hr_doc": hr_doc, "pdpl_framework_id": pdpl_framework_id,
    }


async def test_search_ranks_matching_document_first(indexed_corpus):
    results, citations = await indexed_corpus["retrieval"].search(
        WORKSPACE_ID, "personal data classification", ACTOR_ID
    )

    assert results[0].document_id == indexed_corpus["pdpl_doc"].id
    assert len(citations) == len(results)
    assert citations[0].title == "PDPL Article 18"


async def test_search_never_returns_another_workspaces_documents(indexed_corpus):
    results, _citations = await indexed_corpus["retrieval"].search(
        WORKSPACE_ID, "personal data classification", ACTOR_ID
    )
    document_ids = {r.document_id for r in results}
    assert document_ids <= {indexed_corpus["pdpl_doc"].id, indexed_corpus["hr_doc"].id}


async def test_search_filters_by_framework(indexed_corpus):
    results, _citations = await indexed_corpus["retrieval"].search(
        WORKSPACE_ID, "policy", ACTOR_ID, framework_id=indexed_corpus["pdpl_framework_id"],
    )
    assert all(r.document_id == indexed_corpus["pdpl_doc"].id for r in results)


async def test_search_audits_when_actor_provided(indexed_corpus):
    await indexed_corpus["retrieval"].search(WORKSPACE_ID, "onboarding", ACTOR_ID)
    assert "RAG_SEARCH_EXECUTED" in indexed_corpus["audit"].actions()


async def test_search_skips_audit_when_actor_is_none(indexed_corpus):
    entries_before = len(indexed_corpus["audit"].actions())
    await indexed_corpus["retrieval"].search(WORKSPACE_ID, "onboarding", None)
    assert len(indexed_corpus["audit"].actions()) == entries_before


async def test_search_respects_top_k(indexed_corpus):
    results, _citations = await indexed_corpus["retrieval"].search(
        WORKSPACE_ID, "policy data employee", ACTOR_ID, top_k=1
    )
    assert len(results) == 1
