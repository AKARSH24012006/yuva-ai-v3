# Folder Structure

```
yuva-ai-v3/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app instantiation, middleware, router mount
│   │   ├── core/
│   │   │   ├── config.py        # ALL env-dependent settings — nowhere else reads os.environ
│   │   │   ├── security.py      # password hashing, JWT issue/verify
│   │   │   ├── rate_limiter.py  # Redis-backed rate limiting (fails open)
│   │   │   ├── prompt_safety.py # prompt-injection heuristic detection
│   │   │   ├── security_headers.py  # security headers middleware
│   │   │   └── logging_config.py    # structlog setup (JSON in prod, console in dev)
│   │   ├── db/
│   │   │   └── session.py       # async engine, session factory, declarative Base
│   │   ├── models/               # SQLAlchemy ORM models (one concern per file)
│   │   ├── schemas/               # Pydantic request/response contracts
│   │   ├── api/
│   │   │   ├── deps.py          # get_current_user, require_role — shared FastAPI deps
│   │   │   └── v1/
│   │   │       ├── router.py    # aggregates all endpoint routers under /api/v1
│   │   │       └── endpoints/   # one file per resource (auth, profile, agents, ...)
│   │   ├── tools/
│   │   │   ├── base.py          # BaseTool: typed I/O, timeout, retry — every tool goes through this
│   │   │   ├── scholarship_search.py
│   │   │   ├── skill_database.py
│   │   │   └── salary_statistics.py
│   │   ├── agents/
│   │   │   ├── base.py          # BaseAgent contract every agent implements
│   │   │   ├── orchestrator.py  # LangGraph StateGraph: planner→memory→retrieval→agent→confidence→persistence
│   │   │   ├── pipeline.py      # second graph: multi-agent collaboration with structured handoffs
│   │   │   ├── verifier.py      # reviews/synthesizes a pipeline run's stages, detects conflicts
│   │   │   ├── tools.py         # RAG retrieval tool used by the orchestrator's retrieval node
│   │   │   ├── career_agent.py
│   │   │   ├── resume_agent.py
│   │   │   └── skill_gap_agent.py
│   │   ├── services/
│   │   │   ├── llm_client.py    # provider-agnostic LLM access point
│   │   │   └── cache.py         # Redis client (embedding cache + rate limiting)
│   │   ├── ml/
│   │   │   ├── rag/
│   │   │   │   ├── chunking.py      # sentence-boundary chunking with accurate char offsets
│   │   │   │   ├── embeddings.py    # pluggable embedding provider (sentence-transformers | openai | hash fallback), Redis-cached
│   │   │   │   ├── hybrid_search.py # vector + BM25 fusion, MMR reranking, lexical rerank
│   │   │   │   ├── vector_store.py  # Chroma wrapper — only module that imports chromadb
│   │   │   │   ├── seed_data.py     # curated knowledge base content
│   │   │   │   └── ingest.py        # content-hash incremental reindexing into Chroma + Postgres
│   │   │   └── career_classifier/
│   │   │       ├── dataset.py       # synthetic labeled training data generator
│   │   │       ├── train.py         # cross-validation, model registry, evaluation report
│   │   │       └── predictor.py     # loads active model, exact per-prediction feature importance
│   │   └── tasks/                # Phase 4: Celery task definitions
│   ├── alembic/                  # migrations; env.py wired to app settings + models
│   ├── tests/
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
│
├── frontend/
│   ├── src/
│   │   ├── pages/                # route-level components (one per dashboard/page)
│   │   ├── components/           # reusable presentational components
│   │   ├── hooks/                # custom React hooks (incl. TanStack Query hooks)
│   │   ├── lib/                  # API client, utilities
│   │   ├── store/                # client-side state
│   │   └── types/                # shared TypeScript types, mirrors backend schemas
│   ├── package.json
│   └── Dockerfile
│
├── docs/
│   ├── ARCHITECTURE.md
│   ├── DATABASE.md
│   └── FOLDER_STRUCTURE.md       # this file
│
├── .github/workflows/             # CI: lint + test on every PR
├── docker-compose.yml
└── README.md
```

## Rule of thumb for where new code goes

- **A new agent?** → `backend/app/agents/<name>_agent.py`, implement `BaseAgent`,
  register it in `orchestrator.py`. Nothing else needs to change.
- **A new DB field?** → edit the model in `backend/app/models/`, then
  `alembic revision --autogenerate -m "..."`. Never hand-edit the DB schema.
- **A new API contract?** → add a Pydantic schema in `backend/app/schemas/`
  before writing the endpoint — the schema is the contract, the endpoint just
  implements it.
- **A new dashboard?** → `frontend/src/pages/<Name>Dashboard.tsx`, compose it
  from `components/`. Data fetching goes through a hook in `hooks/`, never a
  raw `fetch` inside a component.
