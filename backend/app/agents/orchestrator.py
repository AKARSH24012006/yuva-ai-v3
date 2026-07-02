"""
LangGraph orchestrator: planner -> agent selection -> retrieval (tool call)
-> memory load -> agent execution (response generation) -> confidence
evaluation -> persistence.

Design choices worth noting:

- The graph holds a *reference* to the request's AsyncSession rather than
  using LangGraph's own checkpointing/persistence layer. Conversation state
  itself already lives in Postgres (AgentSession/AgentMessage from Phase 1) —
  adding a second, competing persistence mechanism inside the graph would
  mean two sources of truth for the same data. The graph's "Persistence"
  node here writes the *execution log* (AgentLog: node path, latency,
  retrieved doc ids) which is genuinely new data, not a duplicate of what
  the endpoint already saves.

- The planner is rule-based, not an LLM call. With one explicit agent param
  already coming from the frontend (`payload.agent`), routing is mostly
  about validating/falling back, not free-form classification — paying for
  an LLM call here would add latency and cost for no real decision quality
  gain at this agent count. This is the seam to swap in LLM-based planning
  once there are enough agents that implicit routing (no agent specified)
  is the common case.

- `run_agent()` keeps its Phase 1 signature-compatible call shape
  (`agent_name`, `ctx`) with new parameters added as optional keyword
  arguments with defaults — `app/api/v1/endpoints/agents.py` from Phase 1
  still works unmodified; the new memory/logging features only activate if
  the optional `db`/`session_id` are passed in.
"""
import time
import uuid
from typing import Optional, TypedDict

from langgraph.graph import END, StateGraph
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base import AgentContext, AgentResult, BaseAgent
from app.agents.career_agent import CareerAgent
from app.agents.resume_agent import ResumeAgent
from app.agents.skill_gap_agent import SkillGapAgent
from app.agents.tools import retrieve
from app.models.memory import AgentLog, UserPreference

AGENT_REGISTRY: dict[str, BaseAgent] = {
    "career_agent": CareerAgent(),
    "resume_agent": ResumeAgent(),
    "skill_gap_agent": SkillGapAgent(),
    # Phase 2b additions, same contract — register here, nothing else changes:
    # "interview_agent": InterviewAgent(),
    # "scholarship_agent": ScholarshipAgent(),
    # "internship_finder_agent": InternshipFinderAgent(),
    # ...
}

DEFAULT_AGENT = "career_agent"


class GraphState(TypedDict, total=False):
    # Input
    requested_agent: str
    ctx: AgentContext
    user_id: Optional[uuid.UUID]
    session_id: Optional[uuid.UUID]
    db: Optional[AsyncSession]
    # Working state
    selected_agent: str
    planner_reasoning: str
    node_path: list[str]
    started_at: float
    # Output
    result: AgentResult


async def planner_node(state: GraphState) -> GraphState:
    """Validates the requested agent against the registry; falls back to the
    default agent (with a logged reason) rather than failing the request."""
    requested = state["requested_agent"]
    if requested in AGENT_REGISTRY:
        state["selected_agent"] = requested
        state["planner_reasoning"] = f"Routed directly to requested agent '{requested}'."
    else:
        state["selected_agent"] = DEFAULT_AGENT
        state["planner_reasoning"] = (
            f"Requested agent '{requested}' is not registered; "
            f"falling back to '{DEFAULT_AGENT}'."
        )
    state["node_path"] = ["planner"]
    return state


async def memory_node(state: GraphState) -> GraphState:
    """Loads durable user preferences (Phase 2 memory layer) into the agent
    context. Conversation history is already loaded by the endpoint before
    the graph runs; this node is specifically for the cross-session
    UserPreference signal that Phase 1 didn't have."""
    state["node_path"].append("memory")
    db = state.get("db")
    user_id = state.get("user_id")

    if db is None or user_id is None:
        return state  # graph still works without a DB session (e.g. unit tests)

    result = await db.execute(select(UserPreference).where(UserPreference.user_id == user_id))
    prefs = {row.key: row.value for row in result.scalars().all()}
    state["ctx"].user_preferences = prefs
    return state


async def retrieval_node(state: GraphState) -> GraphState:
    """The 'tool call' step: pulls RAG context for whichever categories the
    selected agent declares it needs. Agents with no rag_categories (e.g.
    Career Agent, which reasons over profile data, not external documents)
    skip this with zero cost."""
    state["node_path"].append("retrieval")
    agent = AGENT_REGISTRY[state["selected_agent"]]
    if agent.rag_categories:
        docs = retrieve(state["ctx"].user_message, categories=agent.rag_categories)
        state["ctx"].retrieved_documents = docs
    return state


async def agent_node(state: GraphState) -> GraphState:
    """Response generation: delegates to the selected agent's own handle(),
    which is exactly the Phase 1 BaseAgent contract — unchanged."""
    state["node_path"].append(state["selected_agent"])
    agent = AGENT_REGISTRY[state["selected_agent"]]
    state["ctx"].db = state.get("db")  # Phase 3: let agents use DB-backed tools
    state["result"] = await agent.handle(state["ctx"])
    return state


async def confidence_node(state: GraphState) -> GraphState:
    """Confidence evaluation: not a no-op. Down-weights confidence when an
    agent claims high confidence but cited no sources despite declaring RAG
    categories — a real (if simple) check against overconfident, ungrounded
    answers, which is exactly what the explainability requirement is for."""
    state["node_path"].append("confidence_evaluation")
    agent = AGENT_REGISTRY[state["selected_agent"]]
    result = state["result"]

    if agent.rag_categories and not result.sources and result.confidence > 0.5:
        result.confidence = min(result.confidence, 0.5)
        result.reasoning += " [confidence capped: agent expected grounding but cited no sources]"

    return state


async def persistence_node(state: GraphState) -> GraphState:
    """Writes the AgentLog row — execution metadata distinct from the
    conversational AgentMessage the endpoint persists separately."""
    state["node_path"].append("persistence")
    db = state.get("db")
    session_id = state.get("session_id")

    if db is None or session_id is None:
        return state

    elapsed_ms = int((time.monotonic() - state["started_at"]) * 1000)
    db.add(
        AgentLog(
            session_id=session_id,
            agent_name=state["selected_agent"],
            node_path=state["node_path"],
            retrieved_doc_ids=[d.title for d in state["result"].sources],
            latency_ms=elapsed_ms,
            confidence=state["result"].confidence,
        )
    )
    # Intentionally not committing here — the endpoint commits once, alongside
    # the AgentMessage rows, so a single request is a single transaction.
    return state


def _build_graph():
    graph = StateGraph(GraphState)
    graph.add_node("planner", planner_node)
    graph.add_node("memory", memory_node)
    graph.add_node("retrieval", retrieval_node)
    graph.add_node("agent", agent_node)
    graph.add_node("confidence_evaluation", confidence_node)
    graph.add_node("persistence", persistence_node)

    graph.set_entry_point("planner")
    graph.add_edge("planner", "memory")
    graph.add_edge("memory", "retrieval")
    graph.add_edge("retrieval", "agent")
    graph.add_edge("agent", "confidence_evaluation")
    graph.add_edge("confidence_evaluation", "persistence")
    graph.add_edge("persistence", END)

    return graph.compile()


_compiled_graph = _build_graph()


async def run_agent(
    agent_name: str,
    ctx: AgentContext,
    db: AsyncSession | None = None,
    session_id: uuid.UUID | None = None,
    user_id: uuid.UUID | None = None,
) -> AgentResult:
    """Phase 1-compatible entry point. `db`/`session_id`/`user_id` are new,
    optional — omitting them runs the graph in a degraded-but-working mode
    (no memory load, no execution log), which is exactly what the Phase 1
    test suite still exercises."""
    initial_state: GraphState = {
        "requested_agent": agent_name,
        "ctx": ctx,
        "db": db,
        "session_id": session_id,
        "user_id": user_id,
        "started_at": time.monotonic(),
    }
    final_state = await _compiled_graph.ainvoke(initial_state)
    return final_state["result"]
