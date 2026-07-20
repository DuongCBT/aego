import uuid

import pytest

from application.services.chat_service import ChatService
from application.services.rag_indexing_service import RagIndexingService
from application.services.rag_retrieval_service import RagRetrievalService
from domain.entities.rag import RagDocument
from domain.services.prompt_templates import PromptTemplateRegistry
from domain.value_objects.rag import RagSourceType
from tests.fakes import (
    FakeAIConversationRepository,
    FakeAuditLogRepository,
    FakeEmbeddingProvider,
    FakeFileStorage,
    FakeModelProvider,
    FakeRagChunkRepository,
    FakeRagDocumentRepository,
    FakeTextExtractor,
)

WORKSPACE_ID = uuid.uuid4()
USER_ID = uuid.uuid4()


@pytest.fixture
async def rag_wired_service():
    conversations = FakeAIConversationRepository()
    model = FakeModelProvider()
    audit = FakeAuditLogRepository()

    documents = FakeRagDocumentRepository()
    chunks = FakeRagChunkRepository(documents)
    embedder = FakeEmbeddingProvider()
    indexing = RagIndexingService(
        documents, chunks, embedder, FakeFileStorage(), FakeTextExtractor(), audit,
        chunk_size_tokens=50, overlap_ratio=0.1,
    )
    document = RagDocument.create(
        WORKSPACE_ID, "PDPL Article 18", RagSourceType.REGULATION, created_by=USER_ID,
    )
    await documents.add(document)
    await indexing.index_document(document.id, "Personal data must be classified before transfer.", USER_ID)

    retrieval = RagRetrievalService(chunks, embedder, audit, default_top_k=3, vector_weight=0.7, keyword_weight=0.3)
    service = ChatService(
        conversations, model, PromptTemplateRegistry(), audit, rag_retrieval_service=retrieval,
    )
    return service, conversations, model, document


async def test_chat_without_rag_service_behaves_exactly_as_before():
    """Constructing without the new parameter (positional/keyword omitted)
    must remain the pre-RAG default: no knowledge snippets, no citations."""
    conversations = FakeAIConversationRepository()
    model = FakeModelProvider()
    service = ChatService(conversations, model, PromptTemplateRegistry(), FakeAuditLogRepository())

    conversation = await service.start_conversation(WORKSPACE_ID, USER_ID, "Chat")
    model.queue_response("plain answer")
    reply = await service.send_message(WORKSPACE_ID, USER_ID, conversation.id, "any question", USER_ID)

    assert reply.citations == []
    assert "Relevant knowledge" not in model.requests[0].system_prompt


async def test_chat_with_rag_includes_retrieved_knowledge_in_prompt(rag_wired_service):
    service, _conversations, model, document = rag_wired_service
    conversation = await service.start_conversation(WORKSPACE_ID, USER_ID, "PDPL question")

    model.queue_response("Based on the regulation, data must be classified.")
    await service.send_message(
        WORKSPACE_ID, USER_ID, conversation.id, "What does PDPL say about classification?", USER_ID
    )

    sent_prompt = model.requests[0].system_prompt
    assert "PDPL Article 18" in sent_prompt
    assert "Personal data must be classified" in sent_prompt


async def test_chat_with_rag_attaches_citations_to_the_assistant_reply(rag_wired_service):
    service, _conversations, model, document = rag_wired_service
    conversation = await service.start_conversation(WORKSPACE_ID, USER_ID, "PDPL question")

    model.queue_response("Based on the regulation, data must be classified.")
    reply = await service.send_message(
        WORKSPACE_ID, USER_ID, conversation.id, "What does PDPL say about classification?", USER_ID
    )

    assert len(reply.citations) == 1
    assert reply.citations[0]["title"] == "PDPL Article 18"
    assert reply.citations[0]["documentId"] == str(document.id)
