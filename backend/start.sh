#!/bin/bash
# Railway startup script.
# Railway runs a single container — this script handles the migration step
# that docker-compose.yml delegates to a separate `migrate` service.
#
# Runs migrations first, exits non-zero on failure (which blocks the
# deploy and shows an error in the Railway dashboard rather than starting
# an API against a stale/broken schema).
set -e

echo "Running database migrations..."
alembic upgrade head

echo "Seeding RAG knowledge base (skips unchanged documents)..."
python -m app.ml.rag.ingest

echo "Starting API..."
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
