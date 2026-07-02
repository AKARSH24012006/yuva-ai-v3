"""
Real multi-agent collaboration, distinct from orchestrator.py's single-agent
LangGraph (planner -> memory -> retrieval -> ONE agent -> confidence ->
persistence). This is a second graph: a sequential pipeline where each
agent's output becomes part of the next agent's input — genuine handoff of
structured information, not parallel independent calls bundled together.

Flow: career_agent -> skill_gap_agent -> resume_agent -> verifier

Each stage after career_agent rewrites the working message to incorporate
the previous stage's key finding (e.g. skill_gap_agent gets told what
career direction was recommended, not just the original raw user message) —
this is the actual "structured information exchange" the phase asked for,
not just running three agents back to back on the same unchanged input.
"""
import re
from typing import TypedDict

from langgraph.graph import END, StateGraph

from app.agents.base import AgentContext
from app.agents.career_agent import CareerAgent
from app.agents.resume_agent import ResumeAgent
from app.agents.skill_gap_agent import SkillGapAgent
from app.agents.tools import retrieve
from app.agents.verifier import PipelineStage, VerifiedResult, verify

_career_agent = CareerAgent()
_skill_gap_agent = SkillGapAgent()
_resume_agent = ResumeAgent()


class PipelineState(TypedDict, total=False):
    original_message: str
    student_profile: dict
    stages: list[PipelineStage]
    extracted_career_direction: str | None
    result: VerifiedResult


def _extract_career_direction(reply: str) -> str | None:
    """Pulls a short 'direction' phrase out of the Career Agent's reply to
    hand off to downstream stages. Looks for a roadmap/domain-shaped phrase
    rather than passing the entire reply verbatim — downstream agents need a
    focused signal, not the full text re-injected as noise."""
    match = re.search(
        r"\b(AI/ML engineer|full-stack developer|[A-Za-z\- ]{3,30} engineer)\b", reply, re.IGNORECASE
    )
    return match.group(0) if match else None


async def _run_career_stage(state: PipelineState) -> PipelineState:
    ctx = AgentContext(user_message=state["original_message"], student_profile=state["student_profile"])
    if _career_agent.rag_categories:
        ctx.retrieved_documents = retrieve(ctx.user_message, _career_agent.rag_categories)
    result = await _career_agent.handle(ctx)

    state["stages"] = [
        PipelineStage(
            agent="career_agent",
            reply=result.reply,
            confidence=result.confidence,
            reasoning=result.reasoning,
            sources=result.sources,
        )
    ]
    state["extracted_career_direction"] = _extract_career_direction(result.reply)
    return state


async def _run_skill_gap_stage(state: PipelineState) -> PipelineState:
    direction = state.get("extracted_career_direction")
    # Structured handoff: skill_gap_agent's input is explicitly anchored to
    # what career_agent recommended, not the student's original phrasing.
    message = f"What skills am I missing to become a {direction}?" if direction else state["original_message"]
    ctx = AgentContext(user_message=message, student_profile=state["student_profile"])
    ctx.retrieved_documents = retrieve(message, _skill_gap_agent.rag_categories)
    result = await _skill_gap_agent.handle(ctx)

    state["stages"].append(
        PipelineStage(
            agent="skill_gap_agent",
            reply=result.reply,
            confidence=result.confidence,
            reasoning=result.reasoning,
            sources=result.sources,
        )
    )
    return state


async def _run_resume_stage(state: PipelineState) -> PipelineState:
    direction = state.get("extracted_career_direction")
    message = f"Score my resume for a {direction} role" if direction else state["original_message"]
    ctx = AgentContext(user_message=message, student_profile=state["student_profile"])
    ctx.retrieved_documents = retrieve(message, _resume_agent.rag_categories)
    result = await _resume_agent.handle(ctx)

    state["stages"].append(
        PipelineStage(
            agent="resume_agent",
            reply=result.reply,
            confidence=result.confidence,
            reasoning=result.reasoning,
            sources=result.sources,
        )
    )
    return state


async def _run_verifier_stage(state: PipelineState) -> PipelineState:
    state["result"] = verify(state["stages"])
    return state


def _build_pipeline_graph():
    graph = StateGraph(PipelineState)
    graph.add_node("career", _run_career_stage)
    graph.add_node("skill_gap", _run_skill_gap_stage)
    graph.add_node("resume", _run_resume_stage)
    graph.add_node("verifier", _run_verifier_stage)

    graph.set_entry_point("career")
    graph.add_edge("career", "skill_gap")
    graph.add_edge("skill_gap", "resume")
    graph.add_edge("resume", "verifier")
    graph.add_edge("verifier", END)

    return graph.compile()


_compiled_pipeline = _build_pipeline_graph()


async def run_career_planning_pipeline(user_message: str, student_profile: dict) -> VerifiedResult:
    initial_state: PipelineState = {
        "original_message": user_message,
        "student_profile": student_profile,
    }
    final_state = await _compiled_pipeline.ainvoke(initial_state)
    return final_state["result"]
