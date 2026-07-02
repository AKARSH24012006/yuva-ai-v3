"""
Metadata for RAG knowledge sources. The actual vectors live in Chroma
(app/ml/rag/vector_store.py) — Postgres is not asked to do similarity search.
This table exists so retrieved chunks can be traced back to a real,
citable source (title, url, category) for the explainability requirement:
"sources used" and "retrieved documents" need something to point at.
"""
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    # Matches the id used as the Chroma document id, so a retrieval result
    # can be joined back here for display/citation.
    chroma_id: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(255))
    category: Mapped[str] = mapped_column(String(100))  # e.g. "scholarship", "skill_roadmap"
    source_url: Mapped[str | None] = mapped_column(String(500))
    content: Mapped[str] = mapped_column(Text)
    # --- Phase 3: versioning, for incremental reindexing ---
    # SHA-256 of `content`. The ingestion job compares this against the
    # stored hash to decide whether a document needs re-embedding at all —
    # avoids re-embedding unchanged documents on every ingest run.
    content_hash: Mapped[str] = mapped_column(String(64), index=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
