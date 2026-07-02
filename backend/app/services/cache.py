"""
Thin Redis client wrapper. Sync (not async) deliberately — the embedding
provider and vector store are called from both async agent code and sync
ingestion scripts, and Redis operations here are fast enough (sub-ms, local
network) that a sync client avoids forcing async-everywhere through a chain
of mostly-CPU-bound RAG code for no real benefit.
"""
import redis

from app.core.config import settings

redis_client = redis.Redis(
    host=settings.REDIS_HOST, port=settings.REDIS_PORT, decode_responses=True, socket_connect_timeout=2
)
