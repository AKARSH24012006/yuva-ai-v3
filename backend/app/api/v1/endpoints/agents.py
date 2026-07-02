import uuid

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base import AgentContext
from app.agents.orchestrator import run_agent
from app.agents.pipeline import run_career_planning_pipeline
from app.api.deps import get_current_user
from app.core.prompt_safety import detect_prompt_injection
from app.core.rate_limiter import RateLimitExceeded, check_rate_limit
from app.db.session import get_db
from app.models.agent_session import AgentMessage, AgentSession
from app.models.profile import StudentProfile
from app.models.security import AuditLog
from app.models.user import User
from app.schemas.profile import (
    AgentChatRequest,
    AgentChatResponse,
    PipelineChatRequest,
    PipelineChatResponse,
    PipelineStageOut,
)

router = APIRouter(prefix="/agents", tags=["agents"])


@router.post("/chat", response_model=AgentChatResponse)
async def chat(
    payload: AgentChatRequest,
    request: Request,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AgentChatResponse:
    # 30 agent calls per user per minute — generous for real conversation,
    # blocks scripted hammering of (potentially LLM-cost-incurring) endpoints.
    try:
        check_rate_limit(f"agent_chat:{user.id}", max_requests=30, window_seconds=60)
    except RateLimitExceeded as e:
        raise HTTPException(
            status_code=429, detail="Too many requests, slow down", headers={"Retry-After": str(e.retry_after_seconds)}
        )

    injection_matches = detect_prompt_injection(payload.message)
    if injection_matches:
        db.add(
            AuditLog(
                user_id=user.id,
                event_type="prompt_injection_flagged",
                ip_address=request.client.host if request.client else None,
                detail={"matched_patterns": injection_matches},
            )
        )
        await db.commit()
        raise HTTPException(
            status_code=400,
            detail="Your message couldn't be processed — it contains patterns associated with "
            "prompt manipulation. Please rephrase your question.",
        )

    # Resolve or create the session — this is what gives agents long-term memory.
    if payload.session_id:
        result = await db.execute(select(AgentSession).where(AgentSession.id == payload.session_id))
        session = result.scalar_one()
    else:
        session = AgentSession(user_id=user.id, active_agent=payload.agent)
        db.add(session)
        await db.flush()

    history_result = await db.execute(
        select(AgentMessage).where(AgentMessage.session_id == session.id).order_by(AgentMessage.created_at)
    )
    history = [{"role": m.role, "content": m.content} for m in history_result.scalars().all()]

    profile_result = await db.execute(select(StudentProfile).where(StudentProfile.user_id == user.id))
    profile = profile_result.scalar_one()

    ctx = AgentContext(
        user_message=payload.message,
        student_profile={
            "interests": profile.interests,
            "target_domains": profile.target_domains,
            "cgpa": profile.cgpa,
        },
        conversation_history=history,
    )

    result = await run_agent(payload.agent, ctx, db=db, session_id=session.id, user_id=user.id)

    db.add(AgentMessage(session_id=session.id, role="user", content=payload.message))
    db.add(
        AgentMessage(
            session_id=session.id,
            role="agent",
            agent_name=payload.agent,
            content=result.reply,
            meta={
                "confidence": result.confidence,
                "reasoning": result.reasoning,
                "sources": [s.title for s in result.sources],
            },
        )
    )
    await db.commit()

    return AgentChatResponse(
        session_id=session.id,
        agent=payload.agent,
        reply=result.reply,
        confidence=result.confidence,
        sources=[
            {"title": s.title, "category": s.category, "source_url": s.source_url, "relevance": s.relevance}
            for s in result.sources
        ],
    )


@router.post("/pipeline", response_model=PipelineChatResponse)
async def pipeline_chat(
    payload: PipelineChatRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PipelineChatResponse:
    """Multi-agent collaboration: career_agent -> skill_gap_agent ->
    resume_agent -> verifier, with structured handoffs between stages (see
    app/agents/pipeline.py). Distinct from /agents/chat, which runs exactly
    one agent per call."""
    profile_result = await db.execute(select(StudentProfile).where(StudentProfile.user_id == user.id))
    profile = profile_result.scalar_one()

    result = await run_career_planning_pipeline(
        user_message=payload.message,
        student_profile={
            "interests": profile.interests,
            "target_domains": profile.target_domains,
            "cgpa": profile.cgpa,
        },
    )

    return PipelineChatResponse(
        final_reply=result.final_reply,
        final_confidence=result.final_confidence,
        conflicts_detected=result.conflicts_detected,
        stages=[
            PipelineStageOut(
                agent=s.agent,
                reply=s.reply,
                confidence=s.confidence,
                sources=[
                    {"title": src.title, "category": src.category, "relevance": src.relevance}
                    for src in s.sources
                ],
            )
            for s in result.stages
        ],
    )
