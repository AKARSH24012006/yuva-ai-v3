from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.logging_config import configure_logging
from app.core.security_headers import SecurityHeadersMiddleware

configure_logging()

app = FastAPI(
    title=settings.APP_NAME,
    version="3.0.0",
    description="Multi-agent AI career guidance platform for Indian students.",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Exposes /metrics in Prometheus exposition format: request counts, latency
# histograms, and in-progress request gauges, broken down by handler and
# status code, with zero per-endpoint instrumentation code needed.
Instrumentator().instrument(app).expose(app, endpoint="/metrics", include_in_schema=False)

app.include_router(api_router, prefix=settings.API_V1_PREFIX)


@app.get("/")
async def root() -> dict:
    return {"app": settings.APP_NAME, "version": "3.0.0", "docs": "/api/docs"}
