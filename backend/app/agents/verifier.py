"""
Verifier: not a BaseAgent (its job is structurally different — it doesn't
handle a single user turn, it reviews a *sequence* of AgentResults from a
pipeline run and produces a synthesized final answer). Two real checks, not
a rubber stamp:

1. Consistency: does the Skill Gap Analyzer's roadmap reference actually
   match the Career Agent's recommended direction? If the career agent
   leaned "full-stack developer" but skill gap analysis pulled an AI/ML
   roadmap, that's a real pipeline inconsistency worth surfacing, not
   silently averaging over.
2. Confidence aggregation: the final confidence is not just an average of
   per-stage confidences — a pipeline is only as trustworthy as its weakest
   informative stage, so a low-confidence stage pulls the final score down
   more than a high-confidence stage pulls it up, and a detected
   inconsistency caps it further regardless of individual stage confidences.
"""
from dataclasses import dataclass, field

from app.agents.base import RetrievedDocument

# Crude but real keyword->domain mapping used for the consistency check. Not
# ML — this is an explicit, auditable rule, which is the right tool for "does
# stage A's direction match stage B's direction," a binary-ish question that
# doesn't need a model.
_DOMAIN_KEYWORDS = {
    "ai_ml": {"ai", "ml", "machine learning", "artificial intelligence", "data science"},
    "fullstack": {"full-stack", "fullstack", "web developer", "frontend", "backend", "react", "node"},
}


@dataclass
class PipelineStage:
    agent: str
    reply: str
    confidence: float
    reasoning: str
    sources: list[RetrievedDocument] = field(default_factory=list)


@dataclass
class VerifiedResult:
    final_reply: str
    final_confidence: float
    conflicts_detected: list[str]
    stages: list[PipelineStage]


def _detect_domain(text: str) -> str | None:
    text_lower = text.lower()
    for domain, keywords in _DOMAIN_KEYWORDS.items():
        if any(kw in text_lower for kw in keywords):
            return domain
    return None


def verify(stages: list[PipelineStage]) -> VerifiedResult:
    conflicts: list[str] = []

    career_stage = next((s for s in stages if s.agent == "career_agent"), None)
    skillgap_stage = next((s for s in stages if s.agent == "skill_gap_agent"), None)

    if career_stage and skillgap_stage:
        career_domain = _detect_domain(career_stage.reply)
        skillgap_domain = _detect_domain(skillgap_stage.reply)
        if career_domain and skillgap_domain and career_domain != skillgap_domain:
            conflicts.append(
                f"Career Agent's direction ('{career_domain}') doesn't match the "
                f"Skill Gap Analyzer's roadmap ('{skillgap_domain}') — the skill gap "
                f"analysis may be using a different target domain than what was "
                f"actually recommended."
            )

    confidences = [s.confidence for s in stages if s.confidence is not None]
    if confidences:
        # Weighted toward the minimum: a pipeline's trustworthiness is
        # bottlenecked by its weakest stage, not its average.
        base_confidence = 0.5 * min(confidences) + 0.5 * (sum(confidences) / len(confidences))
    else:
        base_confidence = 0.0

    if conflicts:
        base_confidence = min(base_confidence, 0.4)

    final_reply_parts = [f"[{s.agent}] {s.reply}" for s in stages]
    if conflicts:
        final_reply_parts.append("\n⚠ Verifier flagged: " + " ".join(conflicts))
    final_reply = "\n\n".join(final_reply_parts)

    return VerifiedResult(
        final_reply=final_reply,
        final_confidence=round(base_confidence, 3),
        conflicts_detected=conflicts,
        stages=stages,
    )
