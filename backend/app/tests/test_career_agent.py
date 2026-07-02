"""
Unit tests for the Career Agent's heuristic fallback path (no LLM key needed —
this is what runs in CI). LLM-path testing belongs in an integration suite
gated behind a real API key, added in Phase 2.
"""
import pytest

from app.agents.base import AgentContext
from app.agents.career_agent import CareerAgent


@pytest.mark.asyncio
async def test_heuristic_fallback_matches_interest_keyword():
    agent = CareerAgent()
    ctx = AgentContext(
        user_message="I really enjoy python and machine learning, any advice?",
        student_profile={"interests": ["python", "machine learning"], "target_domains": ["AI"]},
    )

    result = await agent.handle(ctx)

    assert "python" in result.reply.lower() or "machine learning" in result.reply.lower()
    assert 0.0 < result.confidence < 1.0
    assert "heuristic" in result.reasoning.lower()


@pytest.mark.asyncio
async def test_heuristic_fallback_handles_empty_profile():
    agent = CareerAgent()
    ctx = AgentContext(user_message="What should I do with my life?", student_profile={})

    result = await agent.handle(ctx)

    assert result.confidence < 0.5
    assert result.reply  # never returns an empty string


@pytest.mark.asyncio
async def test_orchestrator_falls_back_to_career_agent_for_unknown_name():
    from app.agents.orchestrator import run_agent

    ctx = AgentContext(user_message="hello", student_profile={"interests": ["design"]})
    result = await run_agent("nonexistent_agent", ctx)

    assert result.reply
