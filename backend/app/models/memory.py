"""
Long-term memory models. These are deliberately separate from AgentSession/
AgentMessage (Phase 1's raw turn-by-turn log) because they serve a different
purpose: raw messages answer "what was said," these answer "what should the
agent remember going forward." Keeping them apart means the conversation log
can grow unbounded without bloating the data every agent reads on each turn.
"""
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class ConversationSummary(Base):
    """A periodically-generated rollup of a session, so the graph's memory
    node can load one row instead of replaying the full message history into
    every prompt. Regenerated (not appended) every N turns."""
    __tablename__ = "conversation_summaries"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agent_sessions.id", ondelete="CASCADE"), unique=True
    )
    summary_text: Mapped[str] = mapped_column(Text)
    key_facts: Mapped[dict | None] = mapped_column(JSONB)  # e.g. {"stated_interests": [...]}
    turns_covered: Mapped[int] = mapped_column(default=0)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class UserPreference(Base):
    """Durable, cross-session signal about a user — distinct from the
    StudentProfile (which the user edits directly) because this is inferred
    by agents over time (e.g. 'prefers concise answers', 'risk-averse career
    choices'). One row per (user, key) so it's directly queryable, not a blob."""
    __tablename__ = "user_preferences"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"))
    key: Mapped[str] = mapped_column(String(100))  # e.g. "communication_style", "risk_tolerance"
    value: Mapped[str] = mapped_column(String(255))
    confidence: Mapped[float] = mapped_column(Float, default=0.5)
    inferred_by_agent: Mapped[str | None] = mapped_column(String(100))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class AgentLog(Base):
    """Structured execution log for every graph run — separate from
    AgentMessage (which is the conversational content) because this captures
    *how* the answer was produced: which node path was taken, latency, tool
    calls, retrieved doc ids. This is what the Analytics Dashboard (Phase 2b)
    and any debugging session reads."""
    __tablename__ = "agent_logs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agent_sessions.id", ondelete="CASCADE")
    )
    agent_name: Mapped[str] = mapped_column(String(100))
    node_path: Mapped[list[str] | None] = mapped_column(JSONB)  # e.g. ["planner","career_agent","responder"]
    retrieved_doc_ids: Mapped[list[str] | None] = mapped_column(JSONB)
    latency_ms: Mapped[int | None] = mapped_column()
    confidence: Mapped[float | None] = mapped_column(Float)
    error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
