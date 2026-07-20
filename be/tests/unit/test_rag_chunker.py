import pytest

from domain.services.rag_chunker import chunk_text, estimate_tokens


def test_estimate_tokens_counts_words():
    assert estimate_tokens("the quick brown fox") == 4
    assert estimate_tokens("") == 0


def test_empty_text_produces_no_chunks():
    assert chunk_text("") == []
    assert chunk_text("   \n\n  ") == []


def test_short_text_produces_a_single_chunk():
    chunks = chunk_text("Article 18 requires personal data classification.", chunk_size_tokens=800)
    assert len(chunks) == 1
    assert chunks[0].index == 0
    assert "Article 18" in chunks[0].content


def test_long_text_is_split_into_multiple_chunks_with_overlap():
    paragraph = " ".join(f"word{i}" for i in range(50))
    text = "\n\n".join([paragraph] * 20)  # 1000 words total

    chunks = chunk_text(text, chunk_size_tokens=100, overlap_ratio=0.2)

    assert len(chunks) > 1
    for chunk in chunks:
        assert chunk.token_count <= 100
    # overlap: the last 20% of one chunk's words reappear at the head of the next
    overlap_tokens = int(100 * 0.2)
    first_tail = chunks[0].content.split()[-overlap_tokens:]
    second_head = chunks[1].content.split()[:overlap_tokens]
    assert first_tail == second_head


def test_paragraphs_are_kept_together_when_they_fit():
    short_paragraph_a = "Alpha clause about consent management."
    short_paragraph_b = "Beta clause about data retention."
    text = f"{short_paragraph_a}\n\n{short_paragraph_b}"

    chunks = chunk_text(text, chunk_size_tokens=800, overlap_ratio=0.1)

    assert len(chunks) == 1
    assert short_paragraph_a in chunks[0].content
    assert short_paragraph_b in chunks[0].content


def test_oversized_paragraph_is_hard_split():
    huge_paragraph = " ".join(f"clause{i}" for i in range(300))

    chunks = chunk_text(huge_paragraph, chunk_size_tokens=100, overlap_ratio=0.0)

    assert len(chunks) == 3
    assert all(c.token_count <= 100 for c in chunks)


def test_invalid_overlap_ratio_raises():
    with pytest.raises(ValueError):
        chunk_text("some text", overlap_ratio=1.0)
    with pytest.raises(ValueError):
        chunk_text("some text", overlap_ratio=-0.1)


def test_invalid_chunk_size_raises():
    with pytest.raises(ValueError):
        chunk_text("some text", chunk_size_tokens=0)
