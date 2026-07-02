"""
Resume Agent: scores a student's stated experience/skills against a target
role and gives concrete, gap-specific feedback. Grounds advice in retrieved
skill-roadmap and industry-trend documents rather than generic LLM platitudes
— this is the agent the "Resume Scoring" requirement maps to.
"""
from app.agents.base import AgentContext, AgentResult, BaseAgent
from app.services.llm_client import llm_client

SYSTEM_PROMPT = """You are the Resume Agent inside YUVA AI. Given a student's \
profile, message, and retrieved reference material on skill roadmaps and \
industry trends, evaluate how well their stated skills/experience match a \
target role. Give a concrete score out of 100, name 2-3 specific gaps, and \
cite the reference material where relevant. Avoid generic advice like \
'add more keywords' — be specific to this student's profile."""


class ResumeAgent(BaseAgent):
    name = "resume_agent"
    rag_categories = ["skill_roadmap", "industry_trend"]

    async def handle(self, ctx: AgentContext) -> AgentResult:
        llm_reply = await llm_client.complete(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=self._build_prompt(ctx),
        )
        if llm_reply is not None:
            return AgentResult(
                reply=llm_reply,
                confidence=0.7,
                reasoning="Generated via LLM reasoning over profile, message, and retrieved roadmap docs.",
                sources=ctx.retrieved_documents,
            )
        return await self._heuristic_fallback(ctx)

    def _build_prompt(self, ctx: AgentContext) -> str:
        skills = ctx.student_profile.get("interests") or []
        docs = "\n".join(f"- {d.title}: {d.content[:200]}" for d in ctx.retrieved_documents)
        return (
            f"Student stated skills/interests: {skills}\n"
            f"Reference material:\n{docs or '(none retrieved)'}\n"
            f"Student message: {ctx.user_message}"
        )

    async def _heuristic_fallback(self, ctx: AgentContext) -> AgentResult:
        """No LLM configured — score based on overlap between stated skills and
        the required_skills mentioned in whatever was retrieved, which keeps
        the score explainable rather than a black-box number."""
        stated = {s.lower() for s in (ctx.student_profile.get("interests") or [])}
        retrieved_text = " ".join(d.content.lower() for d in ctx.retrieved_documents)
        matched = [s for s in stated if s in retrieved_text]

        score = min(100, 20 + len(matched) * 25) if stated else 10
        reply_lines = [f"Heuristic resume alignment score: {score}/100."]
        if matched:
            reply_lines.append(f"Matched skills against retrieved roadmaps: {', '.join(matched)}.")
        if ctx.retrieved_documents:
            top = ctx.retrieved_documents[0]
            reply_lines.append(f"Most relevant reference: '{top.title}'.")

        # Phase 3: real tool call, not just RAG. Uses the typed
        # salary_statistics tool (timeout/retry-wrapped) to look up actual
        # avg_salary_inr for the matched roadmap's role, when a DB session
        # is available — gracefully omitted otherwise (unit tests, the
        # pipeline's per-stage contexts that don't always wire a session).
        if ctx.db is not None and ctx.retrieved_documents:
            salary_note = await self._lookup_salary(ctx)
            if salary_note:
                reply_lines.append(salary_note)

        reply_lines.append("(Heuristic mode — connect an LLM provider for detailed gap analysis.)")

        return AgentResult(
            reply=" ".join(reply_lines),
            confidence=0.35 if matched else 0.15,
            reasoning=f"Heuristic skill-overlap scoring against {len(ctx.retrieved_documents)} retrieved docs.",
            sources=ctx.retrieved_documents,
        )

    async def _lookup_salary(self, ctx: AgentContext) -> str | None:
        from app.tools.salary_statistics import SalaryStatsInput, SalaryStatsTool

        # Derive a rough role title from the top retrieved roadmap's title,
        # e.g. "Skill Roadmap: AI/ML Engineer" -> "AI/ML Engineer".
        top_title = ctx.retrieved_documents[0].title
        role_guess = top_title.split(":")[-1].strip() if ":" in top_title else top_title

        tool = SalaryStatsTool(ctx.db)
        result = await tool.execute(SalaryStatsInput(career_title_contains=role_guess))
        if not result.success or result.data is None or not result.data.found:
            return None

        return (
            f"Reference salary data for '{result.data.career_title}': "
            f"~₹{result.data.avg_salary_inr:,.0f}/year, growth outlook: {result.data.growth_outlook}."
        )
