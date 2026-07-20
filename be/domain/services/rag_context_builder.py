"""Context Builder + Prompt Integration (docs/08-ai/04-rag-design.md §15-16):
turns ranked, retrieved chunks into the knowledge_snippets list that
domain/services/prompt_composer.py's PromptContext already has a slot for.
Retrieved content always precedes the user request because compose_prompt
places knowledge_snippets before the final Output Instructions layer and the
caller supplies user_request separately (docs §16 ordering)."""

from domain.repositories.rag_chunk_repository import RetrievedChunk


def build_knowledge_snippets(chunks: list[RetrievedChunk]) -> list[str]:
    """One labeled snippet per chunk so the model can attribute claims back
    to a specific document (docs §17 'Reference relevant documents') even
    before the structured Citation list is attached to the final response."""
    return [f"[{chunk.document_title} - chunk {chunk.chunk_index}]\n{chunk.content.strip()}" for chunk in chunks]
