"""
Tests for the Phase 2 LangGraph orchestrator and new agents — heuristic
paths only (no LLM key needed in CI), same convention as Phase 1's
test_career_agent.py. RAG retrieval IS exercised here since Chroma + the
hash-fallback embedder are fully local/offline.
"""
import pytest

from app.agents.base import AgentContext
from app.agents.orchestrator import AGENT_REGISTRY, run_agent
from app.ml.rag.ingest import ingest


@pytest.fixture(autouse=True)
async def seeded_knowledge_base():
    """Ensures the RAG knowledge base is populated before these tests run.
    Idempotent — safe to call even if Phase 2's ingest already ran."""
    await ingest()


@pytest.mark.asyncio
async def test_resume_agent_retrieves_and_cites_sources():
    ctx = AgentContext(
        user_message="Score my resume for an AI engineer role",
        student_profile={"interests": ["python"]},
    )
    result = await run_agent("resume_agent", ctx)

    assert result.reply
    assert 0.0 <= result.confidence <= 1.0
    assert len(result.sources) > 0
    assert any("Roadmap" in s.title for s in result.sources)


@pytest.mark.asyncio
async def test_skill_gap_agent_diffs_against_roadmap():
    ctx = AgentContext(
        user_message="What am I missing to become a full-stack developer?",
        student_profile={"interests": ["html", "css"]},
    )
    result = await run_agent("skill_gap_agent", ctx)

    assert result.reply
    assert len(result.sources) > 0


@pytest.mark.asyncio
async def test_career_agent_unaffected_by_graph_rewrite():
    """Phase 1 regression guard: Career Agent has no rag_categories, so the
    retrieval node must be a true no-op for it — same heuristic behavior as
    before the LangGraph orchestrator existed."""
    ctx = AgentContext(
        user_message="I love python and machine learning, what career should I pursue?",
        student_profile={"interests": ["python", "machine learning"]},
    )
    result = await run_agent("career_agent", ctx)

    assert result.sources == []
    assert "python" in result.reply.lower() or "machine learning" in result.reply.lower()


@pytest.mark.asyncio
async def test_resume_agent_works_without_db_session():
    """Backward compatibility: AgentContext.db defaults to None (e.g. unit
    tests, pipeline per-stage contexts) — the agent must not crash, just
    skip the salary-enrichment tool call."""
    from app.agents.resume_agent import ResumeAgent

    ctx = AgentContext(user_message="Score my resume for AI engineer", student_profile={"interests": ["python"]})
    result = await ResumeAgent().handle(ctx)  # ctx.db is None by default
    assert result.reply
    assert "Reference salary data" not in result.reply


@pytest.mark.asyncio
async def test_resume_agent_enriches_with_real_salary_tool_call(db_session):
    """The actual Phase 3 integration: when a db session is available, the
    heuristic fallback calls the salary_statistics tool for real and
    surfaces genuine persisted data in the reply — not a canned string."""
    import uuid as uuid_module

    from sqlalchemy import select

    from app.agents.resume_agent import ResumeAgent
    from app.agents.tools import retrieve
    from app.models.profile import CareerPath

    unique_title = f"TestSalaryCareer_{uuid_module.uuid4().hex[:8]}"
    db_session.add(CareerPath(title=unique_title, avg_salary_inr=850000, growth_outlook="medium"))
    await db_session.commit()

    ctx = AgentContext(user_message=f"Score my resume for {unique_title}", student_profile={"interests": []})
    # Manually set retrieved_documents with a title matching the seeded career,
    # bypassing live RAG content (which won't mention this synthetic title).
    from app.agents.base import RetrievedDocument

    ctx.retrieved_documents = [
        RetrievedDocument(title=f"Skill Roadmap: {unique_title}", content="", category="skill_roadmap",
                           source_url=None, relevance=1.0)
    ]
    ctx.db = db_session

    result = await ResumeAgent().handle(ctx)
    assert "Reference salary data" in result.reply
    assert "850,000" in result.reply or "850000" in result.reply.replace(",", "")


def test_all_registered_agents_have_unique_names():
    names = [agent.name for agent in AGENT_REGISTRY.values()]
    assert len(names) == len(set(names))


@pytest.mark.asyncio
async def test_planner_falls_back_for_unregistered_agent():
    ctx = AgentContext(user_message="hello", student_profile={})
    result = await run_agent("not_a_real_agent", ctx)
    assert result.reply  # falls back to career_agent rather than raising
