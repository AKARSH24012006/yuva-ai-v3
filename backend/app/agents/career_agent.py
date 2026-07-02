"""
Career Agent: the entry point of the multi-agent graph for most sessions.
Reasoning chain: profile signals -> candidate career paths -> confidence
scoring -> natural-language explanation.

Fallback chain (each step degrades gracefully to the next, same philosophy
as the LLM client and embedding provider throughout this codebase):
1. LLM, if configured.
2. ML model (career_affinity_classifier), if a db session is available and
   a model is registered — Phase 1's docstring on the old heuristic said
   "This is the path the ML scoring service replaces with a trained model,"
   and this is that replacement.
3. Keyword-overlap heuristic, if neither LLM nor ML/db is available — keeps
   the system fully demoable with zero dependencies, same as Phase 1/2.
"""
from app.agents.base import AgentContext, AgentResult, BaseAgent
from app.services.llm_client import llm_client

SYSTEM_PROMPT = """You are the Career Agent inside YUVA AI, a career guidance \
platform for Indian students. Given a student's profile and message, recommend \
1-2 concrete career directions. Always state your confidence (0-100%) and the \
specific profile signals that led to the recommendation. Be concrete, not generic."""


class CareerAgent(BaseAgent):
    name = "career_agent"

    async def handle(self, ctx: AgentContext) -> AgentResult:
        llm_reply = await llm_client.complete(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=self._build_prompt(ctx),
        )
        if llm_reply is not None:
            return AgentResult(
                reply=llm_reply,
                confidence=0.75,
                reasoning="Generated via LLM reasoning over profile + message.",
            )

        ml_result = await self._try_ml_prediction(ctx)
        if ml_result is not None:
            return ml_result

        return self._heuristic_fallback(ctx)

    def _build_prompt(self, ctx: AgentContext) -> str:
        interests = ctx.student_profile.get("interests") or []
        domains = ctx.student_profile.get("target_domains") or []
        return (
            f"Student interests: {interests}\n"
            f"Target domains: {domains}\n"
            f"Student message: {ctx.user_message}"
        )

    async def _try_ml_prediction(self, ctx: AgentContext) -> AgentResult | None:
        """Returns None (not an AgentResult) on any failure — no db session,
        no model registered yet, or a prediction error — so the caller falls
        through to the keyword heuristic rather than the request failing."""
        interests = ctx.student_profile.get("interests") or []
        if ctx.db is None or not interests:
            return None

        try:
            from app.ml.career_classifier.predictor import predict

            prediction = await predict(interests, ctx.db)
        except Exception:
            return None  # model not yet trained, or a transient failure — fall through

        top_alternatives = sorted(
            prediction.all_class_probabilities.items(), key=lambda kv: kv[1], reverse=True
        )[1:3]
        alt_text = ", ".join(f"{label} ({prob:.0%})" for label, prob in top_alternatives)

        reply = (
            f"Based on a trained model over your stated interests, the strongest match is "
            f"**{prediction.predicted_label}** ({prediction.confidence:.0%} confidence). "
            f"Other plausible directions: {alt_text}."
        )

        return AgentResult(
            reply=reply,
            confidence=prediction.confidence,
            reasoning=(
                f"ML prediction via {prediction.model_version} "
                f"(career_affinity_classifier, logistic regression over interest keywords)."
            ),
            feature_importance=prediction.feature_importance,
        )

    def _heuristic_fallback(self, ctx: AgentContext) -> AgentResult:
        """No LLM and no ML model available — simple, explainable keyword
        overlap so the system still produces a real (if shallow) answer.
        This is the original Phase 1 fallback, kept as the final safety net."""
        interests = {i.lower() for i in (ctx.student_profile.get("interests") or [])}
        message_lower = ctx.user_message.lower()
        matched = [i for i in interests if i in message_lower]

        if matched:
            reply = (
                f"Based on your stated interest in {', '.join(matched)}, "
                f"I'd suggest exploring roles that combine that with your target domains. "
                f"(Heuristic mode — connect an LLM provider for deeper reasoning.)"
            )
            confidence = 0.4
        else:
            reply = (
                "I don't have enough signal in your profile yet — add a few interests "
                "and a target domain in your profile and ask again."
            )
            confidence = 0.1

        return AgentResult(
            reply=reply,
            confidence=confidence,
            reasoning=f"Heuristic keyword overlap: matched={matched or 'none'}",
        )
