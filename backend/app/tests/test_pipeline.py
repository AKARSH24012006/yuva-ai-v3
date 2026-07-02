import pytest

from app.agents.pipeline import _extract_career_direction, run_career_planning_pipeline
from app.agents.verifier import PipelineStage, verify
from app.ml.rag.ingest import ingest


@pytest.fixture(autouse=True)
async def seeded_knowledge_base():
    await ingest()


# --- Direction extraction ---

def test_extract_career_direction_finds_role_phrase():
    assert _extract_career_direction("You should pursue AI/ML engineer roles.") == "AI/ML engineer"
    assert _extract_career_direction("Consider becoming a full-stack developer.") == "full-stack developer"


def test_extract_career_direction_returns_none_when_absent():
    assert _extract_career_direction("Here is some generic advice with no role mentioned.") is None


# --- Verifier ---

def test_verifier_detects_domain_conflict():
    stages = [
        PipelineStage(agent="career_agent", reply="Become a full-stack developer.", confidence=0.7, reasoning="r"),
        PipelineStage(
            agent="skill_gap_agent", reply="Based on the AI/ML roadmap, learn machine learning.",
            confidence=0.6, reasoning="r",
        ),
    ]
    result = verify(stages)
    assert len(result.conflicts_detected) == 1
    assert result.final_confidence <= 0.4  # conflict caps confidence regardless of stage scores


def test_verifier_no_conflict_when_domains_align():
    stages = [
        PipelineStage(agent="career_agent", reply="Become a full-stack developer.", confidence=0.7, reasoning="r"),
        PipelineStage(
            agent="skill_gap_agent", reply="Based on the full-stack roadmap, learn React.",
            confidence=0.6, reasoning="r",
        ),
    ]
    result = verify(stages)
    assert result.conflicts_detected == []


def test_verifier_confidence_bottlenecked_by_weakest_stage():
    high_then_low = verify(
        [
            PipelineStage(agent="career_agent", reply="generic", confidence=0.9, reasoning="r"),
            PipelineStage(agent="skill_gap_agent", reply="generic", confidence=0.1, reasoning="r"),
        ]
    )
    all_high = verify(
        [
            PipelineStage(agent="career_agent", reply="generic", confidence=0.9, reasoning="r"),
            PipelineStage(agent="skill_gap_agent", reply="generic", confidence=0.9, reasoning="r"),
        ]
    )
    assert high_then_low.final_confidence < all_high.final_confidence
    # The low stage should pull it down meaningfully, not be averaged away.
    assert high_then_low.final_confidence < 0.6


def test_verifier_handles_empty_stages():
    result = verify([])
    assert result.final_confidence == 0.0
    assert result.conflicts_detected == []


# --- Full pipeline integration ---

@pytest.mark.asyncio
async def test_pipeline_runs_all_four_stages():
    result = await run_career_planning_pipeline(
        user_message="I love python and machine learning, what career should I pursue?",
        student_profile={"interests": ["python", "machine learning"], "target_domains": ["AI"]},
    )
    agent_names = [s.agent for s in result.stages]
    assert agent_names == ["career_agent", "skill_gap_agent", "resume_agent"]
    assert 0.0 <= result.final_confidence <= 1.0
    assert result.final_reply


@pytest.mark.asyncio
async def test_pipeline_handles_empty_profile_gracefully():
    result = await run_career_planning_pipeline(user_message="help me plan my career", student_profile={})
    assert result.final_reply
    assert len(result.stages) == 3
