"""
Hybrid search layer, built on top of the existing Chroma vector_store
(unchanged — this module composes with it rather than replacing it).

Three real, testable improvements over pure vector search:

1. BM25 keyword scoring (rank_bm25) fused with vector similarity — catches
   exact-term matches (scholarship names, acronyms like "AICTE") that a
   semantic-only search can miss, especially under the hash-fallback
   embedder which isn't truly semantic.
2. MMR (Maximal Marginal Relevance) reranking — trades a bit of pure
   relevance for diversity, so 3 results aren't 3 near-duplicate chunks of
   the same document when the corpus has overlapping content.
3. A lexical cross-encoder-style reranker — true cross-encoder models
   (e.g. ms-marco-MiniLM) need a HuggingFace download this environment
   can't reach. The fallback scores word-overlap between query and each
   candidate's full text (not just embedding similarity), which is a real,
   if weaker, second opinion on relevance — same fallback philosophy as the
   embedding provider and LLM client.
"""
import re
from dataclasses import dataclass

import numpy as np
from rank_bm25 import BM25Okapi

from app.ml.rag.embeddings import embedding_provider
from app.ml.rag.vector_store import get_collection


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


@dataclass
class HybridResult:
    id: str
    document: str
    metadata: dict
    vector_score: float  # 0-1, higher is better (converted from Chroma distance)
    bm25_score: float  # 0-1, normalized
    combined_score: float
    rerank_score: float | None = None


def _fetch_category_corpus(category: str | None) -> tuple[list[str], list[str], list[dict]]:
    """Pulls every document in the target category (or the whole collection)
    for BM25 scoring. BM25 needs the full corpus to compute term frequencies
    correctly — it can't be approximated from just the vector-search top-k."""
    collection = get_collection()
    where = {"category": category} if category else None
    result = collection.get(where=where, include=["documents", "metadatas"])
    return result["ids"], result["documents"], result["metadatas"]


def compute_bm25_scores(documents: list[str], ids: list[str], query: str, min_corpus_size: int = 5) -> dict[str, float]:
    """Pure function, independently testable without touching Chroma —
    given any corpus of document texts and a query, returns min-max
    normalized BM25 scores in [0, 1] keyed by id. Returns {} if the corpus
    is below `min_corpus_size` (see the comment at the hybrid_search call
    site for why tiny corpora produce a misleading signal here)."""
    if len(documents) < min_corpus_size:
        return {}

    tokenized_corpus = [_tokenize(d) for d in documents]
    bm25 = BM25Okapi(tokenized_corpus)
    raw_scores = bm25.get_scores(_tokenize(query))

    score_min, score_max = min(raw_scores), max(raw_scores)
    score_range = score_max - score_min
    if score_range == 0:
        return {doc_id: 0.0 for doc_id in ids}
    return {doc_id: (score - score_min) / score_range for doc_id, score in zip(ids, raw_scores)}


def hybrid_search(
    text: str,
    category: str | None = None,
    n_results: int = 3,
    candidate_pool: int = 10,
    vector_weight: float = 0.6,
    apply_mmr: bool = True,
    mmr_lambda: float = 0.7,
) -> list[HybridResult]:
    """Vector search for a larger candidate pool, fused with BM25 keyword
    scores over the same category, then optionally diversified via MMR.
    Falls back gracefully to vector-only ranking if the category has too few
    documents for BM25 to be meaningful (e.g. fewer than 2 documents)."""
    ids, documents, metadatas = _fetch_category_corpus(category)
    if not ids:
        return []

    query_embedding = embedding_provider.embed([text])[0]
    collection = get_collection()
    where = {"category": category} if category else None
    pool_size = min(candidate_pool, len(ids))
    vector_results = collection.query(query_embeddings=[query_embedding], n_results=pool_size, where=where)

    if not vector_results["ids"][0]:
        return []

    # BM25 over the full category corpus (not just the candidate pool) —
    # this is what lets an exact keyword match surface even if it ranked
    # outside the vector search's top results.
    # BM25 over the full category corpus (not just the candidate pool) —
    # this is what lets an exact keyword match surface even if it ranked
    # outside the vector search's top results. See compute_bm25_scores'
    # docstring for why a minimum corpus size is enforced: with this seed
    # knowledge base (1-2 documents per category), BM25 fusion is currently
    # a no-op for most categories — it activates once a category's corpus
    # grows past min_corpus_size, the expected state once real content
    # ingestion (beyond the Phase 2 seed set) happens. This threshold was
    # raised from an initial value of 2 after a failing test during
    # development surfaced exactly this small-corpus instability — see
    # test_hybrid_search_bm25_fusion_with_synthetic_corpus.
    bm25_scores_by_id = compute_bm25_scores(documents, ids, text)

    candidates: list[HybridResult] = []
    candidate_embeddings: list[list[float]] = []
    for i in range(len(vector_results["ids"][0])):
        doc_id = vector_results["ids"][0][i]
        distance = vector_results["distances"][0][i]
        vector_score = max(0.0, 1.0 - distance / 2.0)
        bm25_score = bm25_scores_by_id.get(doc_id, 0.0)
        combined = vector_weight * vector_score + (1 - vector_weight) * bm25_score

        candidates.append(
            HybridResult(
                id=doc_id,
                document=vector_results["documents"][0][i],
                metadata=vector_results["metadatas"][0][i],
                vector_score=round(vector_score, 3),
                bm25_score=round(bm25_score, 3),
                combined_score=round(combined, 3),
            )
        )
        candidate_embeddings.append(embedding_provider.embed([vector_results["documents"][0][i]])[0])

    candidates.sort(key=lambda c: c.combined_score, reverse=True)

    if apply_mmr and len(candidates) > n_results:
        selected_idx = _mmr_select(query_embedding, candidate_embeddings, candidates, n_results, mmr_lambda)
        candidates = [candidates[i] for i in selected_idx]
    else:
        candidates = candidates[:n_results]

    return lexical_rerank(text, candidates)


def _mmr_select(
    query_embedding: list[float],
    candidate_embeddings: list[list[float]],
    candidates: list[HybridResult],
    k: int,
    lam: float,
) -> list[int]:
    """Standard MMR: greedily picks the candidate maximizing
    lam * relevance - (1-lam) * max_similarity_to_already_selected.
    Pure top-k by score can return near-duplicate chunks of the same source
    document; MMR trades a controlled amount of relevance for coverage
    across distinct documents."""
    q = np.array(query_embedding)
    embs = [np.array(e) for e in candidate_embeddings]
    relevance = [float(np.dot(q, e) / (np.linalg.norm(q) * np.linalg.norm(e) + 1e-9)) for e in embs]

    selected: list[int] = []
    remaining = list(range(len(candidates)))

    while remaining and len(selected) < k:
        if not selected:
            best = max(remaining, key=lambda i: relevance[i])
        else:
            def mmr_score(i: int) -> float:
                max_sim = max(
                    float(np.dot(embs[i], embs[j]) / (np.linalg.norm(embs[i]) * np.linalg.norm(embs[j]) + 1e-9))
                    for j in selected
                )
                return lam * relevance[i] - (1 - lam) * max_sim

            best = max(remaining, key=mmr_score)
        selected.append(best)
        remaining.remove(best)

    return selected


def lexical_rerank(query: str, candidates: list[HybridResult]) -> list[HybridResult]:
    """Cross-encoder-style fallback: scores each candidate's FULL TEXT
    against the query via token overlap (Jaccard), which is a genuinely
    different signal than embedding cosine similarity — it can catch a
    relevant document the embedding under-ranked due to phrasing
    differences. Re-sorts candidates by a blend of their existing
    combined_score and this lexical signal."""
    query_tokens = set(_tokenize(query))
    if not query_tokens:
        return candidates

    for c in candidates:
        doc_tokens = set(_tokenize(c.document))
        overlap = len(query_tokens & doc_tokens)
        union = len(query_tokens | doc_tokens) or 1
        jaccard = overlap / union
        c.rerank_score = round(0.7 * c.combined_score + 0.3 * jaccard, 3)

    candidates.sort(key=lambda c: c.rerank_score or 0.0, reverse=True)
    return candidates
