import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from domain.repositories.rag_chunk_repository import RetrievedChunk
from domain.services.rag_citation import Citation
from domain.value_objects.rag import RagDocumentStatus, RagIndexingStatus, RagSourceType


class RagDocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    workspace_id: uuid.UUID | None
    title: str
    source_type: RagSourceType
    framework_id: uuid.UUID | None
    language: str
    document_version: int
    status: RagDocumentStatus
    tags: list[str]
    indexing_status: RagIndexingStatus
    indexing_error: str | None
    supersedes_document_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime


class RagDocumentListResponse(BaseModel):
    items: list[RagDocumentResponse]
    page: int
    size: int
    total_elements: int
    total_pages: int


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    framework_id: uuid.UUID | None = Field(default=None, alias="frameworkId")
    tags: list[str] | None = None
    top_k: int | None = Field(default=None, alias="topK", ge=1, le=50)

    model_config = ConfigDict(populate_by_name=True)


class CitationResponse(BaseModel):
    document_id: str
    title: str
    source_type: RagSourceType
    chunk_index: int
    excerpt: str

    @classmethod
    def from_citation(cls, citation: Citation) -> "CitationResponse":
        return cls(
            document_id=citation.document_id, title=citation.title,
            source_type=citation.source_type, chunk_index=citation.chunk_index,
            excerpt=citation.excerpt,
        )


class SearchResultItemResponse(BaseModel):
    chunk_id: uuid.UUID
    document_id: uuid.UUID
    document_title: str
    source_type: RagSourceType
    chunk_index: int
    content: str
    vector_score: float
    keyword_score: float
    hybrid_score: float

    @classmethod
    def from_chunk(cls, chunk: RetrievedChunk) -> "SearchResultItemResponse":
        return cls(
            chunk_id=chunk.chunk_id, document_id=chunk.document_id,
            document_title=chunk.document_title, source_type=chunk.source_type,
            chunk_index=chunk.chunk_index, content=chunk.content,
            vector_score=chunk.vector_score, keyword_score=chunk.keyword_score,
            hybrid_score=chunk.hybrid_score,
        )


class SearchResponse(BaseModel):
    results: list[SearchResultItemResponse]
    citations: list[CitationResponse]
    knowledge_snippets: list[str]


class UploadDocumentResponse(BaseModel):
    document: RagDocumentResponse
    indexing_scheduled: bool


class ReindexResponse(BaseModel):
    document: RagDocumentResponse
