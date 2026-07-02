# --- Build stage: compile wheels needing build-essential, never shipped ---
FROM python:3.12-slim AS builder

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# --- Runtime stage: slim, no compiler toolchain, non-root user ---
FROM python:3.12-slim AS runtime

# libpq5 (not libpq-dev) is the runtime-only Postgres client library;
# curl is kept for the HEALTHCHECK below.
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 curl \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 1000 yuva \
    && useradd --uid 1000 --gid yuva --shell /bin/bash --create-home yuva

COPY --from=builder /install /usr/local

WORKDIR /app
COPY --chown=yuva:yuva . .

# Chroma's persistent store and the model registry both write to disk —
# both need to be owned by the non-root user, not just code.
RUN mkdir -p /app/chroma_data /app/models && chown -R yuva:yuva /app/chroma_data /app/models \
    && chmod +x /app/start.sh

USER yuva

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=60s \
    CMD curl -f http://localhost:${PORT:-8000}/api/v1/health || exit 1

# start.sh: runs `alembic upgrade head` + RAG ingest + uvicorn in order.
# Shell form so $PORT is expanded at runtime.
CMD ["/bin/bash", "/app/start.sh"]
