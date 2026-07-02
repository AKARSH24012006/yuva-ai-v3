"""
Base contract for all agents (Career, Resume, Interview, Scholarship, ...).

Design intent: each agent is a small, independently testable unit with a
single responsibility. The orchestrator (LangGraph) routes between them.
Adding agent #15 means writing one new class here and registering it in
`orchestrator.py` — nothing else changes.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class RetrievedDocument:
    """One RAG hit, shaped for direct citation in a UI."""
    title: str
    content: str
    category: str
    source_url: str | None
    relevance: float  # 1.0 = most relevant, derived from vector distance


@dataclass
class AgentContext:
    """Everything an agent needs to reason about a single turn."""
    user_message: str
    student_profile: dict
    conversation_history: list[dict] = field(default_factory=list)
    # Populated by the orchestrator's retrieval node before the agent runs.
    # Existing agents that don't use RAG simply ignore this field.
    retrieved_documents: list[RetrievedDocument] = field(default_factory=list)
    # Durable cross-session signals (app/models/memory.py UserPreference rows),
    # loaded by the orchestrator's memory node.
    user_preferences: dict = field(default_factory=dict)
    # Phase 3: the request's DB session, set by the orchestrator when
    # available, so agents can use DB-backed tools (app/tools/). None in
    # contexts without a live request (e.g. the pipeline's per-stage
    # contexts, unit tests) — agents using this MUST handle None gracefully,
    # same fallback discipline as the LLM client and embedding provider.
    db: object | None = None


@dataclass
class AgentResult:
    reply: str
    confidence: float  # 0.0-1.0, surfaced to the explainability dashboard
    reasoning: str  # human-readable chain, stored alongside the recommendation
    next_agent: str | None = None  # set when this agent hands off to another
    # Which retrieved documents actually grounded this answer — subset of
    # ctx.retrieved_documents, or empty if the agent didn't use RAG.
    sources: list[RetrievedDocument] = field(default_factory=list)
    # Phase 3: real per-feature contribution from an ML model's coefficients,
    # when the agent's answer was ML-backed (e.g. CareerAgent's affinity
    # classifier). None for agents/paths that don't use an ML model.
    feature_importance: dict[str, float] | None = None


class BaseAgent(ABC):
    name: str = "base_agent"
    # RAG categories this agent should pull context from (app/ml/rag/seed_data.py
    # categories). Empty means "no retrieval for this agent" — e.g. a pure
    # profile-reasoning agent that doesn't need external knowledge.
    rag_categories: list[str] = []

    @abstractmethod
    async def handle(self, ctx: AgentContext) -> AgentResult:
        """Produce a response for this turn. Must not raise on missing LLM
        credentials — fall back to the deterministic/heuristic path instead,
        so the system is always demoable without secrets configured."""
        raise NotImplementedError
