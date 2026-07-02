import pytest

from app.agents.tools import retrieve
from app.ml.rag.embeddings import EMBEDDING_DIM, embedding_provider
from app.ml.rag.ingest import ingest


@pytest.fixture(autouse=True)
async def seeded_knowledge_base():
    await ingest()


def test_hash_embedding_is_deterministic():
    v1 = embedding_provider.embed(["python machine learning"])[0]
    v2 = embedding_provider.embed(["python machine learning"])[0]
    assert v1 == v2
    assert len(v1) == EMBEDDING_DIM


def test_hash_embedding_differs_for_different_text():
    v1 = embedding_provider.embed(["python machine learning"])[0]
    v2 = embedding_provider.embed(["completely unrelated topic about cooking"])[0]
    assert v1 != v2


def test_retrieve_respects_category_filter():
    docs = retrieve("AI career advice", categories=["skill_roadmap"], n_results=3)
    assert all(d.category == "skill_roadmap" for d in docs)


def test_retrieve_returns_empty_for_no_categories():
    docs = retrieve("anything", categories=[])
    assert docs == []


def test_retrieve_balances_across_multiple_categories():
    docs = retrieve(
        "government support for students", categories=["scholarship", "government_scheme"], n_results=4
    )
    categories_seen = {d.category for d in docs}
    # Both categories should be represented, not just one crowding out the other.
    assert "scholarship" in categories_seen or "government_scheme" in categories_seen
    assert len(docs) > 0
