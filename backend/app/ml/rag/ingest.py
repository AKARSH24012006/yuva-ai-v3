"""
Ingestion: seeds Chroma + the Postgres provenance table together, with real
incremental reindexing (Phase 3) — re-embedding is skipped for documents
whose content hasn't changed since the last run, detected via a SHA-256 of
the content compared against the stored `content_hash`. Documents are also
chunked (app/ml/rag/chunking.py) before embedding rather than embedded
whole, so longer source documents don't exceed a single embedding's
effective context.

Run as: python -m app.ml.rag.ingest
"""
import asyncio
import hashlib

from sqlalchemy import select

from app.db.session import AsyncSessionLocal
from app.ml.rag.chunking import chunk_text
from app.ml.rag.seed_data import SEED_DOCUMENTS
from app.ml.rag.vector_store import upsert_documents
from app.models.knowledge import KnowledgeDocument


def _hash(content: str) -> str:
    return hashlib.sha256(content.encode()).hexdigest()


async def ingest() -> dict:
    """Returns a summary dict: {"unchanged": N, "new_or_updated": N, "chunks_embedded": N}."""
    stats = {"unchanged": 0, "new_or_updated": 0, "chunks_embedded": 0}

    chroma_ids: list[str] = []
    texts: list[str] = []
    metadatas: list[dict] = []

    async with AsyncSessionLocal() as db:
        for doc in SEED_DOCUMENTS:
            content_hash = _hash(doc["content"])
            existing = await db.execute(
                select(KnowledgeDocument).where(KnowledgeDocument.chroma_id == doc["chroma_id"])
            )
            existing_doc = existing.scalar_one_or_none()

            if existing_doc is not None and existing_doc.content_hash == content_hash:
                stats["unchanged"] += 1
                continue  # incremental reindex: nothing changed, skip re-embedding entirely

            stats["new_or_updated"] += 1
            chunks = chunk_text(doc["content"])
            for chunk in chunks:
                chroma_ids.append(f"{doc['chroma_id']}::chunk{chunk.chunk_index}")
                texts.append(chunk.text)
                metadatas.append(
                    {
                        "title": doc["title"],
                        "category": doc["category"],
                        "source_url": doc["source_url"] or "",
                        "parent_chroma_id": doc["chroma_id"],
                        "chunk_index": chunk.chunk_index,
                    }
                )

            if existing_doc is not None:
                existing_doc.content = doc["content"]
                existing_doc.content_hash = content_hash
                existing_doc.version += 1
            else:
                db.add(
                    KnowledgeDocument(
                        chroma_id=doc["chroma_id"],
                        title=doc["title"],
                        category=doc["category"],
                        source_url=doc["source_url"],
                        content=doc["content"],
                        content_hash=content_hash,
                        version=1,
                    )
                )

        if chroma_ids:
            upsert_documents(ids=chroma_ids, texts=texts, metadatas=metadatas)
            stats["chunks_embedded"] = len(chroma_ids)

        await db.commit()

    return stats


if __name__ == "__main__":
    result = asyncio.run(ingest())
    print(
        f"Ingest complete: {result['new_or_updated']} document(s) "
        f"(new or content-changed) -> {result['chunks_embedded']} chunk(s) embedded; "
        f"{result['unchanged']} document(s) unchanged, skipped."
    )
