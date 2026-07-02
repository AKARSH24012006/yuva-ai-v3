from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.rate_limiter import RateLimitExceeded, check_rate_limit
from app.core.security import create_access_token, hash_password, verify_password
from app.db.session import get_db
from app.models.profile import StudentProfile
from app.models.security import AuditLog
from app.models.user import User
from app.schemas.auth import LoginRequest, Token, UserCreate, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


def _client_ip(request: Request) -> str:
    # Honors a trusted reverse proxy's forwarded header (Nginx sits in
    # front in this deployment); falls back to the direct connection.
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


async def _audit(db: AsyncSession, event_type: str, ip: str, user_id=None, detail: dict | None = None) -> None:
    db.add(AuditLog(user_id=user_id, event_type=event_type, ip_address=ip, detail=detail))
    await db.commit()


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register(payload: UserCreate, request: Request, db: AsyncSession = Depends(get_db)) -> User:
    ip = _client_ip(request)
    try:
        # 5 registrations per IP per hour — generous for real users, blocks
        # naive automated account-creation abuse.
        check_rate_limit(f"register:{ip}", max_requests=5, window_seconds=3600)
    except RateLimitExceeded as e:
        await _audit(db, "rate_limited", ip, detail={"endpoint": "register"})
        raise HTTPException(status_code=429, detail="Too many registration attempts", headers={"Retry-After": str(e.retry_after_seconds)})

    existing = await db.execute(select(User).where(User.email == payload.email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        email=payload.email,
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
        role=payload.role,
    )
    db.add(user)
    await db.flush()

    # Every student automatically gets an empty profile to fill in later.
    db.add(StudentProfile(user_id=user.id))
    await db.commit()
    await db.refresh(user)

    await _audit(db, "register", ip, user_id=user.id)
    return user


@router.post("/login", response_model=Token)
async def login(payload: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)) -> Token:
    ip = _client_ip(request)
    try:
        # 10 attempts per IP per 5 minutes — generous for typos/legitimate
        # retries, blocks credential-stuffing/brute-force at the IP level.
        check_rate_limit(f"login:{ip}", max_requests=10, window_seconds=300)
    except RateLimitExceeded as e:
        await _audit(db, "rate_limited", ip, detail={"endpoint": "login"})
        raise HTTPException(status_code=429, detail="Too many login attempts", headers={"Retry-After": str(e.retry_after_seconds)})

    result = await db.execute(select(User).where(User.email == payload.email))
    user = result.scalar_one_or_none()

    if not user or not verify_password(payload.password, user.hashed_password):
        await _audit(db, "login_failure", ip, user_id=user.id if user else None, detail={"email": payload.email})
        raise HTTPException(status_code=401, detail="Incorrect email or password")

    token = create_access_token(subject=user.email, role=user.role.value)
    await _audit(db, "login_success", ip, user_id=user.id)
    return Token(access_token=token)
