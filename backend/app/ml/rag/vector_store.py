"""
Thin wrapper around Chroma so agents/services never import chromadb
directly — one place to swap persistence backend (Chroma -> FAISS, or a
managed vector DB) without touching agent code.
"""
import chromadb

from app.core.config import settings
from app.ml.rag.embeddings import embedding_provider

_client = None
_collection = None

COLLECTION_NAME = "yuva_knowledge_base"


def get_collection():
    global _client, _collection
    if _collection is None:
        _client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)
        _collection = _client.get_or_create_collection(name=COLLECTION_NAME)
    return _collection


def upsert_documents(ids: list[str], texts: list[str], metadatas: list[dict]) -> None:
    collection = get_collection()
    embeddings = embedding_provider.embed(texts)
    collection.upsert(ids=ids, embeddings=embeddings, documents=texts, metadatas=metadatas)


def query(text: str, n_results: int = 3, category: str | None = None) -> list[dict]:
    """Returns a list of {id, document, metadata, distance} sorted by relevance."""
    collection = get_collection()
    embedding = embedding_provider.embed([text])[0]

    where = {"category": category} if category else None
    results = collection.query(query_embeddings=[embedding], n_results=n_results, where=where)

    if not results["ids"][0]:
        return []

    return [
        {
            "id": results["ids"][0][i],
            "document": results["documents"][0][i],
            "metadata": results["metadatas"][0][i],
            "distance": results["distances"][0][i],
        }
        for i in range(len(results["ids"][0]))
    ]
