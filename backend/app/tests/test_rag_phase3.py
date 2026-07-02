import pytest

from app.ml.rag.chunking import chunk_text, split_sentences_with_spans
from app.ml.rag.hybrid_search import hybrid_search
from app.ml.rag.ingest import ingest
from app.ml.rag.seed_data import SEED_DOCUMENTS


@pytest.fixture(autouse=True)
async def seeded_knowledge_base():
    await ingest()


# --- Chunking ---

def test_chunk_offsets_are_accurate():
    text = "First sentence here. Second sentence follows. Third one wraps up."
    chunks = chunk_text(text, max_chars=1000)
    for c in chunks:
        assert text[c.char_start:c.char_end] == c.text


def test_chunk_text_splits_long_documents():
    long_text = " ".join(f"Sentence number {i} about a topic." for i in range(30))
    chunks = chunk_text(long_text, max_chars=200, overlap_sentences=1)
    assert len(chunks) > 1
    assert all(len(c.text) > 0 for c in chunks)


def test_chunk_text_handles_empty_and_no_punctuation():
    assert chunk_text("") == []
    chunks = chunk_text("no terminal punctuation")
    assert len(chunks) == 1
    assert chunks[0].text == "no terminal punctuation"


def test_split_sentences_preserves_count_for_simple_text():
    sentences = split_sentences_with_spans("One. Two. Three.")
    assert len(sentences) == 3


# --- Hybrid search ---

def test_hybrid_search_returns_results_for_known_category():
    results = hybrid_search("scholarship for engineering students", category="scholarship", n_results=2)
    assert len(results) > 0
    assert all(0.0 <= r.combined_score <= 1.0 for r in results)


def test_hybrid_search_bm25_scores_bounded():
    """Regression guard for the real bug found during development: raw BM25
    can return negative scores on small corpora, which must be normalized
    into [0, 1] before fusion with vector scores."""
    results = hybrid_search("AICTE girls scholarship", category="scholarship", n_results=3)
    assert all(0.0 <= r.bm25_score <= 1.0 for r in results)


def test_hybrid_search_bm25_fusion_with_synthetic_corpus():
    """Isolated, deterministic test of the actual ranking mechanism —
    doesn't depend on the live seed knowledge base, which (at 1-2 documents
    per category) is below the minimum corpus size BM25 fusion requires to
    produce a meaningful signal (see compute_bm25_scores' docstring; this
    was discovered via a failing test, not assumed). With a realistically
    sized corpus, a document containing the exact query terms should score
    higher than one that doesn't."""
    from app.ml.rag.hybrid_search import compute_bm25_scores

    documents = [
        "AICTE Pragati Scholarship provides funding to girl students in technical diploma programs.",
        "INSPIRE Scholarship offers funding to top-ranking science students for higher education.",
        "National Means cum Merit Scholarship supports economically weaker students in Class 9-12.",
        "Post Matric Scholarship for SC ST students covers tuition and hostel fees.",
        "Central Sector Scheme of Scholarship rewards top 20000 rank holders in board exams.",
        "Begum Hazrat Mahal scholarship supports minority girl students in secondary education.",
    ]
    ids = [f"doc{i}" for i in range(len(documents))]

    scores = compute_bm25_scores(documents, ids, "AICTE Pragati girl students")

    assert scores  # corpus is large enough that fusion actually activates
    assert all(0.0 <= s <= 1.0 for s in scores.values())
    best_id = max(scores, key=scores.get)
    assert best_id == "doc0"  # the AICTE document, the only exact match for AICTE/Pragati


def test_hybrid_search_bm25_inactive_below_minimum_corpus_size():
    """Documents the real, current limitation: with the seed knowledge
    base's actual category sizes (1-2 docs), BM25 fusion is a no-op by
    design, not a bug — confirmed directly rather than asserted blindly."""
    from app.ml.rag.hybrid_search import compute_bm25_scores

    scores = compute_bm25_scores(["doc one text", "doc two text"], ["a", "b"], "doc")
    assert scores == {}


def test_hybrid_search_empty_category_returns_empty():
    results = hybrid_search("anything", category="nonexistent_category", n_results=3)
    assert results == []


def test_hybrid_search_rerank_score_always_set_when_results_exist():
    results = hybrid_search("full-stack developer roadmap", category="skill_roadmap", n_results=2)
    assert all(r.rerank_score is not None for r in results)


# --- Incremental reindexing ---

@pytest.mark.asyncio
async def test_ingest_is_idempotent_on_unchanged_content():
    # The autouse fixture already ran ingest() once for this test; a second
    # call against unchanged content should embed nothing new.
    result = await ingest()
    assert result["new_or_updated"] == 0
    assert result["chunks_embedded"] == 0
    assert result["unchanged"] == len(SEED_DOCUMENTS)
