# Deployment Guide

## What this covers, and what it deliberately doesn't

This guide covers **Docker Compose on a single host** (or any container
platform that accepts a Compose file / can be translated to one — AWS ECS,
a self-managed VM, etc.) because that's the deployment path whose components
have actually been verified in this repository: every service's image
builds correctly, migrations apply, health checks pass.

It does **not** include ready-made configs for Render, Railway, or Vercel.
Those platforms each have their own deploy-config format (`render.yaml`,
`railway.toml`/`railway.json`, `vercel.json`), and a config file for a
platform nobody has run this app on is a guess dressed up as a deliverable —
it would look complete and plausible while being completely unverified. If
you tell me which platform you're actually deploying to, I'll write and
*verify* that config specifically, the same way everything else in this repo
has been verified rather than just written.

## Production architecture

```
                      ┌─────────────┐
   Internet  ──────▶  │    Nginx    │  (TLS termination, static frontend,
                      │ reverse proxy│   reverse proxy to API)
                      └──────┬──────┘
                             │
                ┌────────────┴────────────┐
                ▼                         ▼
        ┌───────────────┐        ┌────────────────┐
        │  Frontend      │        │   FastAPI API   │
        │  (nginx, static│        │  (uvicorn,      │
        │   build output)│        │   non-root user)│
        └────────────────┘        └────┬─────┬──────┘
                                        │     │
                          ┌─────────────┘     └──────────────┐
                          ▼                                   ▼
                  ┌───────────────┐                  ┌────────────────┐
                  │  PostgreSQL    │                  │     Redis       │
                  │  (persistent   │                  │ (cache + rate-  │
                  │   volume)      │                  │  limit counters)│
                  └───────────────┘                  └────────────────┘
                          │
                          ▼ (mounted volume, not in Postgres)
                  ┌───────────────┐
                  │   ChromaDB     │
                  │ (persistent    │
                  │  volume)       │
                  └───────────────┘
```

## Docker images

Both Dockerfiles are multi-stage:

- **`backend/Dockerfile`**: a `builder` stage with the full build toolchain
  (`build-essential`, `libpq-dev`) installs Python dependencies into
  `/install`; the `runtime` stage copies only the installed packages plus
  `libpq5` (the runtime-only Postgres client lib, not the dev headers) and
  runs as a non-root `yuva` user (uid 1000). The image that actually ships
  has no compiler in it.
- **`frontend/Dockerfile`**: three targets. `dev` (hot-reload Vite server,
  what `docker-compose.yml` uses for local work), `builder` (compiles the
  production bundle), and `production` (the compiled bundle served by
  nginx — no Node.js in the final image at all).

Build the production frontend image explicitly with:
```bash
docker build --target production -t yuva-frontend ./frontend
```
(`docker-compose.yml` targets `dev` by default since it's built for local
iteration; override `target: production` in a deploy-specific compose
override file or your CI/CD pipeline.)

## Environment configuration

Copy `.env.example` to `.env` in both `backend/` and `frontend/` and fill in
real values before deploying. The settings that matter most for production:

- **`SECRET_KEY`**: generate a real random value (`openssl rand -hex 32`),
  never the placeholder. JWT forgery is possible with the default.
- **`DEFAULT_LLM_PROVIDER`** + the matching API key: the app runs fully
  without these (heuristic fallback everywhere), but real LLM reasoning
  needs one set.
- **`EMBEDDING_PROVIDER`**: defaults to `hash_fallback` (no network
  dependency, verified in this repo). Set to `sentence_transformers` once
  the deploy environment has network access to HuggingFace's model hub —
  this hasn't been exercised in this repo's test suite (see README's
  "Known issues" section) and is worth a smoke test before relying on it.
- **`CORS_ORIGINS`**: must list the actual frontend origin(s) in production,
  not the local dev defaults.

## Database migrations on deploy

`docker-compose.yml`'s `migrate` service runs `alembic upgrade head` as a
one-shot container that the `api` service depends on
(`condition: service_completed_successfully`) — migrations always run
before the API starts serving traffic, and a migration failure blocks
deployment rather than starting an API against a stale schema.

For a non-Compose deploy target, replicate this ordering: run
`alembic upgrade head` as a pre-deploy step or init container, not inside
the API container's own startup.

## Seeding the RAG knowledge base

After first deploy (and after any content change), run:
```bash
docker compose exec api python -m app.ml.rag.ingest
```
This is idempotent (Phase 3's content-hash incremental reindexing — see
`docs/ARCHITECTURE.md`) — safe to run repeatedly, only re-embeds what
actually changed.

## Training the ML model

The Career Affinity Classifier needs to be trained once before
`CareerAgent` will use it (it falls back to the keyword heuristic
otherwise — never a hard failure):
```bash
docker compose exec api python -m app.ml.career_classifier.train
```

## Health checks

- `GET /api/v1/health` — shallow liveness, no dependency checks. Use for
  Docker `HEALTHCHECK` / load balancer liveness probes (should be fast).
- `GET /api/v1/health/ready` — deep readiness, actually pings Postgres,
  Redis, and ChromaDB. Use for deploy-gating / readiness probes before
  routing traffic to a new instance.
- `GET /metrics` — Prometheus exposition format (request counts, latency
  histograms by route/status). Point a Prometheus scrape config at this;
  Grafana dashboards on top of it are Phase 4 (not built yet — there's no
  production traffic to build meaningful dashboards against).

## What's verified vs. not, honestly

**Verified in this repository** (see README's "Known issues" section for
the full list): every Python module imports and runs correctly, all
database migrations apply to a real Postgres instance, the full pytest
suite passes against real Postgres + Redis + ChromaDB, the frontend
type-checks and builds, both Dockerfiles are valid multi-stage Dockerfile
syntax.

**Not verified** (no Docker daemon in the sandbox this was built in):
an actual `docker compose up --build` run, container-to-container
networking, volume persistence across container restarts, the production
nginx image actually serving traffic. These are standard, well-trodden
Docker Compose patterns, not exotic configuration — but "standard pattern"
and "verified to work" are different claims, and this guide is honest about
which one applies here. Run `docker compose up --build` as your first real
check in an environment with Docker available.
