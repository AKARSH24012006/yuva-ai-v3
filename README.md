# YUVA AI — Multi-Agent Career Guidance Platform

[![CI](https://github.com/AKARSH24012006/yuva-ai-v3/actions/workflows/ci.yml/badge.svg)](.github/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)]()
[![TypeScript](https://img.shields.io/badge/TypeScript-5.5-blue.svg)]()

YUVA AI is a multi-agent AI platform that gives Indian students explainable,
evidence-based career guidance — not a generic chatbot wrapper. Every
recommendation carries a confidence score and a reasoning chain, persisted to
the database, and rendered honestly in the UI.

This is **V3**: a ground-up redesign of an earlier Flask prototype into a
production-shaped system — FastAPI + async Postgres backend, a registry of
independently-testable agents, React/TypeScript frontend, and an
infrastructure layer (Docker Compose, Alembic, CI) that's real, not aspirational.

## Status: Phase 3 of 5 — Multi-Agent Collaboration, Tools, ML, Security & Monitoring

Phase 2 added LangGraph orchestration, RAG, and memory. Phase 3 adds genuine
multi-agent *collaboration* (not just more agents), a typed tool-calling
framework, a real trained-and-versioned ML model with exact explainability,
and the security/monitoring layer a production system needs — every piece
verified against real Postgres, Redis, and ChromaDB running locally, not
mocked.

| | |
|---|---|
| Backend | FastAPI, async SQLAlchemy, JWT auth + RBAC, 16-table schema, 3 Alembic migrations (all verified against live Postgres, including a real NOT-NULL-on-existing-rows migration bug found and fixed) |
| Multi-agent pipeline | `career_agent → skill_gap_agent → resume_agent → verifier`, structured handoffs, real conflict detection between stages, weakest-stage-weighted confidence — `/agents/pipeline` |
| Tool-calling | Typed Pydantic I/O, timeout + retry with backoff, 3 real tools (scholarship search, skill DB lookup, salary stats) — `app/tools/` |
| RAG upgrades | Sentence chunking with accurate offsets, BM25+vector hybrid search, MMR diversity reranking, lexical cross-encoder-style fallback, content-hash incremental reindexing |
| ML pipeline | Career Affinity Classifier — logistic regression, real 5-fold cross-validation, versioned model registry, exact (not approximated) per-prediction feature importance — `app/ml/career_classifier/` |
| Security | Redis-backed rate limiting (fails open), prompt-injection heuristic filter, security headers middleware, audit logging — all tested against real Redis |
| Monitoring | `/metrics` (Prometheus format), `/health/ready` (real Postgres/Redis/Chroma pings), structured JSON logging |
| Infra | Multi-stage, non-root Dockerfiles for both backend and frontend; CI now runs a real Redis service container alongside Postgres |

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the full system design
including the multi-agent pipeline sequence diagram, and
[`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) for what's actually been verified
about running this in production.

## Quickstart

```bash
git clone <repo-url> && cd yuva-ai-v3
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
docker compose up --build

# One-time setup, in a separate terminal:
docker compose exec api python -m app.ml.rag.ingest               # seed RAG knowledge base
docker compose exec api python -m app.ml.career_classifier.train  # train the ML model
```

- API: http://localhost:8000/api/docs (interactive Swagger UI)
- Frontend: http://localhost:5173
- Metrics: http://localhost:8000/metrics
- Deep health: http://localhost:8000/api/v1/health/ready

No LLM API key is required to run this — every agent falls back to a
transparent heuristic (or the trained ML model, for Career Agent) when
`DEFAULT_LLM_PROVIDER=none` (the default), and RAG retrieval works fully
offline via the hash-fallback embedder when `EMBEDDING_PROVIDER=hash_fallback`
(also the default). Set `OPENAI_API_KEY`/`ANTHROPIC_API_KEY` +
`DEFAULT_LLM_PROVIDER`, and `EMBEDDING_PROVIDER=sentence_transformers` or
`openai` (both require network access this sandbox doesn't have, so neither
has been exercised by this repo's test suite) to enable the
production-quality paths.

### Running without Docker

```bash
# Backend
cd backend
pip install -r requirements.txt
cp .env.example .env   # then edit POSTGRES_HOST/REDIS_HOST=localhost if running locally
alembic upgrade head
python -m app.ml.rag.ingest
python -m app.ml.career_classifier.train
uvicorn app.main:app --reload

# Frontend (separate terminal)
cd frontend
npm install
npm run dev
```

(You'll need a local Postgres + Redis, or point `POSTGRES_HOST`/`REDIS_HOST`
in `.env` at running instances.)

## Try it

```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"student@example.com","password":"testpass123","full_name":"Test Student"}'

curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"student@example.com","password":"testpass123"}'
# → copy the access_token into Authorization: Bearer <token> for the next calls

curl -X PATCH http://localhost:8000/api/v1/profile/me \
  -H "Authorization: Bearer <token>" -H "Content-Type: application/json" \
  -d '{"interests":["python","machine learning","statistics"],"target_domains":["AI"]}'

# Single agent (now ML-backed once you've trained the model):
curl -X POST http://localhost:8000/api/v1/agents/chat \
  -H "Authorization: Bearer <token>" -H "Content-Type: application/json" \
  -d '{"message":"What career should I pursue?","agent":"career_agent"}'

# Multi-agent collaboration pipeline — career -> skill gap -> resume -> verifier:
curl -X POST http://localhost:8000/api/v1/agents/pipeline \
  -H "Authorization: Bearer <token>" -H "Content-Type: application/json" \
  -d '{"message":"Help me plan my career path"}'
```

## Testing

```bash
cd backend && alembic upgrade head && pytest -v   # 62/62 passing, real Postgres + Redis + Chroma required
cd frontend && npx tsc -b                          # strict type-check, 0 errors
cd frontend && npx vite build                      # production build
```

All of these are wired into `.github/workflows/ci.yml`, which spins up real
Postgres **and Redis** service containers and runs migrations before tests
on every PR.

## Documentation

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — system design, the multi-agent pipeline sequence diagram, why it's shaped this way
- [`docs/DATABASE.md`](docs/DATABASE.md) — ER diagram, normalization, indexing, caching strategy
- [`docs/FOLDER_STRUCTURE.md`](docs/FOLDER_STRUCTURE.md) — what every directory is responsible for
- [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) — production architecture, what's verified vs. not, honestly
- [`docs/PYTHON_313_WINDOWS_COMPATIBILITY.md`](docs/PYTHON_313_WINDOWS_COMPATIBILITY.md) — every dependency checked against Python 3.13/Windows wheel availability, with methodology

## Known issues / honest caveats

- `npm audit` flags moderate/high advisories in Vite/esbuild's dev server (not
  the production build) — tracked, not yet upgraded to Vite 8 pending a
  compatibility pass.
- RAG retrieval uses a deterministic hash-based embedding by default, not a
  real semantic model — this sandbox doesn't have network access to
  HuggingFace's model hub or OpenAI's embeddings API. The pipeline
  (chunking → ingestion → hybrid search → MMR → reranking → citation) is
  fully verified end-to-end with this fallback; only embedding quality
  itself is a placeholder. Set `EMBEDDING_PROVIDER=sentence_transformers`
  or `openai` in an environment with the relevant network access to switch
  — zero code changes required.
- BM25 keyword fusion requires a minimum corpus size (5 documents) per
  category to produce a meaningful signal — found via a failing test during
  development (min-max normalization on 2-4 raw scores artificially
  amplifies small differences into misleading 0/1 extremes). With this
  repo's 8-document seed knowledge base, BM25 fusion is currently inactive
  for most categories; it activates once real content ingestion grows a
  category past 5 documents.
- The Career Affinity Classifier's near-perfect cross-validation accuracy
  reflects its synthetic training data's deliberately class-specific
  keyword pools, not a real-world accuracy claim — see the printed note
  after `python -m app.ml.career_classifier.train`. It validates the
  training/registry/inference pipeline, not predictive performance against
  real student outcomes.
- `ConversationSummary` has a model and migration but no generation job yet
  (nothing currently writes to it) — the orchestrator's `memory` node only
  loads `UserPreference` rows today. Flagged as Phase 4 in the architecture
  doc.
- Docker Compose has not been verified against an actual Docker daemon in
  this sandbox (none available here) — every component has instead been
  verified directly: backend app import + live route dispatch via async
  `httpx`, the full pytest suite (62 tests) against **real, locally
  installed Postgres + Redis + ChromaDB**, all 3 Alembic migrations applied
  and re-verified from a freshly dropped database (including a real
  NOT-NULL-on-existing-rows migration bug found and fixed), real ML
  training with 5-fold cross-validation, real rate-limiting/security-header
  enforcement over HTTP, and frontend `tsc -b` + `vite build` + a live
  dev-server request. Both Dockerfiles are valid multi-stage syntax;
  `docker compose up --build` is the next real check, on a machine with
  Docker available.
- `requirements.txt`'s "declared but unexercised" section
  (`sentence-transformers`, `xgboost`, `lightgbm`, `mlflow`) lists packages
  nothing in this codebase imports yet — kept separate from the verified
  section above it, which has been installed into a clean resolver pass
  (a real `langchain`/`langgraph` version conflict was found and fixed this
  way) and exercised by the full test suite.

## License

MIT — see [LICENSE](LICENSE).
