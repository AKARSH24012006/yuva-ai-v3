"""
Skill Gap Analyzer: compares a student's current skills against the
requirements of their stated target domain (using retrieved skill-roadmap
docs as ground truth) and returns the specific missing skills, ordered by
how early they appear in the roadmap (foundational gaps surfaced first).
"""
import re

from app.agents.base import AgentContext, AgentResult, BaseAgent
from app.services.llm_client import llm_client

SYSTEM_PROMPT = """You are the Skill Gap Analyzer inside YUVA AI. Compare the \
student's stated skills against the retrieved skill roadmap for their target \
domain. List the specific missing skills in the order they should be learned \
(foundational first), not just an unordered list. Be concrete and reference \
the roadmap material directly."""


class SkillGapAgent(BaseAgent):
    name = "skill_gap_agent"
    rag_categories = ["skill_roadmap"]

    async def handle(self, ctx: AgentContext) -> AgentResult:
        llm_reply = await llm_client.complete(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=self._build_prompt(ctx),
        )
        if llm_reply is not None:
            return AgentResult(
                reply=llm_reply,
                confidence=0.7,
                reasoning="Generated via LLM reasoning over profile and retrieved skill roadmap.",
                sources=ctx.retrieved_documents,
            )
        return self._heuristic_fallback(ctx)

    def _build_prompt(self, ctx: AgentContext) -> str:
        skills = ctx.student_profile.get("interests") or []
        docs = "\n".join(f"- {d.title}: {d.content}" for d in ctx.retrieved_documents)
        return f"Student's current skills: {skills}\nRoadmap reference:\n{docs}\nStudent message: {ctx.user_message}"

    def _heuristic_fallback(self, ctx: AgentContext) -> AgentResult:
        """No LLM configured — extract roadmap skill mentions via simple
        tokenization and diff against stated skills. Crude but fully
        explainable: every gap listed is traceable to roadmap text."""
        stated = {s.lower() for s in (ctx.student_profile.get("interests") or [])}

        if not ctx.retrieved_documents:
            return AgentResult(
                reply="I couldn't find a matching skill roadmap. Try mentioning a target domain "
                "like 'AI/ML engineer' or 'full-stack developer'.",
                confidence=0.1,
                reasoning="No retrieved documents to diff against.",
            )

        roadmap = ctx.retrieved_documents[0]
        # Pull comma/and-separated technical-sounding tokens out of the roadmap text.
        candidates = re.findall(r"[A-Za-z][A-Za-z0-9+.#/]{2,}", roadmap.content)
        stopwords = {
            "the", "and", "for", "than", "with", "into", "matters", "more",
            "course", "completion", "certificates", "hiring", "skill", "skills",
            "roadmap", "typical", "typically", "covers", "then", "finally",
            "strongest", "signal", "interview", "deployed", "portfolio",
            "source", "least", "store", "basics", "currently", "demand",
            "indian", "market", "building", "project", "projects",
        }
        roadmap_terms = {c.lower() for c in candidates if c.lower() not in stopwords and len(c) > 2}
        gaps = [t for t in roadmap_terms if t not in stated][:6]

        reply = (
            f"Based on '{roadmap.title}', here are likely gaps versus your stated skills: "
            f"{', '.join(gaps) if gaps else 'none detected — your stated skills already cover the roadmap basics'}. "
            "(Heuristic mode — connect an LLM provider for an ordered, prioritized gap analysis.)"
        )

        return AgentResult(
            reply=reply,
            confidence=0.3 if gaps else 0.2,
            reasoning=f"Heuristic term-diff against roadmap '{roadmap.title}'.",
            sources=ctx.retrieved_documents,
        )
