"""Chunking Strategy (docs/08-ai/04-rag-design.md §9): 500-1000 tokens per
chunk, 10-20% overlap, preserving semantic meaning and avoiding splitting
important clauses where possible.

"Tokens" here are whitespace-delimited words, not a real BPE tokenizer:
a real tokenizer (tiktoken) needs a one-time encoding-table download over
the network on first use, which this codebase avoids for anything that only
needs to be an approximate, INTERNALLY CONSISTENT sizing heuristic (the same
approximation is used everywhere a token count matters: chunk boundaries and
the stored token_count column). Swapping in a real tokenizer later only
touches this file."""

import re
from dataclasses import dataclass

_PARAGRAPH_SPLIT = re.compile(r"\n\s*\n")


@dataclass(slots=True, frozen=True)
class TextChunk:
    index: int
    content: str
    token_count: int


def estimate_tokens(text: str) -> int:
    return len(text.split())


def chunk_text(
    text: str, *, chunk_size_tokens: int = 800, overlap_ratio: float = 0.15
) -> list[TextChunk]:
    if not (0 <= overlap_ratio < 1):
        raise ValueError("overlap_ratio must be in [0, 1)")
    if chunk_size_tokens < 1:
        raise ValueError("chunk_size_tokens must be >= 1")

    paragraphs = _split_paragraphs(text)
    if not paragraphs:
        return []

    overlap_tokens = int(chunk_size_tokens * overlap_ratio)
    chunks: list[TextChunk] = []
    current_words: list[str] = []
    next_index = 0

    def flush() -> None:
        nonlocal current_words, next_index
        if not current_words:
            return
        chunks.append(
            TextChunk(index=next_index, content=" ".join(current_words), token_count=len(current_words))
        )
        next_index += 1
        current_words = current_words[-overlap_tokens:] if overlap_tokens else []

    for paragraph in paragraphs:
        words = paragraph.split()

        if len(words) > chunk_size_tokens:
            # Oversized paragraph (e.g. a long unbroken clause): hard-split
            # by word count rather than dropping the overlap-carry rule.
            for offset in range(0, len(words), chunk_size_tokens):
                piece = words[offset : offset + chunk_size_tokens]
                if current_words and len(current_words) + len(piece) > chunk_size_tokens:
                    flush()
                current_words.extend(piece)
                if len(current_words) >= chunk_size_tokens:
                    flush()
            continue

        if current_words and len(current_words) + len(words) > chunk_size_tokens:
            flush()
        current_words.extend(words)

    flush()
    return chunks


def _split_paragraphs(text: str) -> list[str]:
    paragraphs = [p.strip() for p in _PARAGRAPH_SPLIT.split(text) if p.strip()]
    if paragraphs:
        return paragraphs
    stripped = text.strip()
    return [stripped] if stripped else []
