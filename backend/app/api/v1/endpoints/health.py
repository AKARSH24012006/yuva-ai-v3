from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check() -> dict:
    """Shallow liveness check — process is up and serving requests. Used by
    Docker's HEALTHCHECK and load balancer liveness probes, which should be
    fast and not depend on downstream services."""
    return {"status": "ok", "service": "yuva-ai-backend"}


@router.get("/health/ready")
async def readiness_check() -> dict:
    """Deep readiness check — actually verifies the three real dependencies
    (Postgres, Redis, Chroma) are reachable, not just that the process
    started. Used by orchestrators (k8s readiness probes, deploy health
    gates) deciding whether to route traffic to this instance. Each check
    is independent and reports its own status — a Redis outage shouldn't
    mask whether Postgres is actually fine."""
    checks: dict[str, dict] = {}

    checks["database"] = await _check_database()
    checks["redis"] = _check_redis()
    checks["vector_store"] = _check_chroma()

    overall_ok = all(c["ok"] for c in checks.values())
    return {"status": "ok" if overall_ok else "degraded", "checks": checks}


async def _check_database() -> dict:
    try:
        from sqlalchemy import text

        from app.db.session import AsyncSessionLocal

        async with AsyncSessionLocal() as db:
            await db.execute(text("SELECT 1"))
        return {"ok": True}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": str(e)}


def _check_redis() -> dict:
    try:
        from app.services.cache import redis_client

        redis_client.ping()
        return {"ok": True}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": str(e)}


def _check_chroma() -> dict:
    try:
        from app.ml.rag.vector_store import get_collection

        collection = get_collection()
        collection.count()
        return {"ok": True}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": str(e)}
