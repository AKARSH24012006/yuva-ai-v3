"""
The retrieval "tool" agents use indirectly via AgentContext.retrieved_documents.
Phase 3: now backed by hybrid_search (vector + BM25 + MMR + lexical rerank)
instead of pure vector search — same output contract (list[RetrievedDocument]),
so no agent code needed to change.
"""
from app.agents.base import RetrievedDocument
from app.ml.rag.hybrid_search import hybrid_search


def retrieve(text: str, categories: list[str], n_results: int = 3) -> list[RetrievedDocument]:
    """Queries each requested category separately (rather than one OR query)
    so a single agent pulling from e.g. both 'scholarship' and
    'government_scheme' gets balanced coverage instead of one category
    crowding out the other. Each category's results go through the full
    hybrid_search pipeline (vector + BM25 fusion, MMR diversity, lexical
    rerank) before being merged and truncated to n_results."""
    if not categories:
        return []

    per_category = max(1, n_results // len(categories))
    docs: list[RetrievedDocument] = []

    for category in categories:
        hits = hybrid_search(text, category=category, n_results=per_category)
        for hit in hits:
            docs.append(
                RetrievedDocument(
                    title=hit.metadata["title"],
                    content=hit.document,
                    category=hit.metadata["category"],
                    source_url=hit.metadata.get("source_url") or None,
                    # rerank_score is the final, best-available relevance signal
                    # (vector + keyword + lexical rerank combined), falling back
                    # to combined_score in the unlikely case rerank didn't run.
                    relevance=hit.rerank_score if hit.rerank_score is not None else hit.combined_score,
                )
            )

    docs.sort(key=lambda d: d.relevance, reverse=True)
    return docs[:n_results]
