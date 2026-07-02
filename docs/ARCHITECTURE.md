# YUVA AI V3 — Architecture

## System overview (Phase 2)

```mermaid
flowchart LR
    subgraph Client
        FE[React + TypeScript SPA]
    end

    subgraph Edge
        NGINX[Nginx reverse proxy]
    end

    subgraph Backend
        API[FastAPI app]
        ORCH[LangGraph Orchestrator]
        CAREER[Career Agent]
        RESUME[Resume Agent]
        SKILLGAP[Skill Gap Analyzer]
        OTHERS[...12 more agents - Phase 2b]
    end

    subgraph RAG
        RETRIEVE[Retrieval tool]
        CHROMA[(ChromaDB)]
        EMBED[Embedding provider]
    end

    subgraph Data
        PG[(PostgreSQL)]
        REDIS[(Redis)]
    end

    subgraph Async
        CELERY[Celery workers - Phase 3]
    end

    subgraph External
        LLM[OpenAI / Anthropic]
    end

    FE -->|HTTPS| NGINX --> API
    API --> ORCH
    ORCH --> CAREER
    ORCH --> RESUME
    ORCH --> SKILLGAP
    ORCH -.-> OTHERS
    RESUME --> RETRIEVE
    SKILLGAP --> RETRIEVE
    RETRIEVE --> CHROMA
    RETRIEVE --> EMBED
    CAREER --> LLM
    RESUME --> LLM
    API --> PG
    API --> REDIS
    API -.-> CELERY
```

## The LangGraph orchestration flow

```mermaid
sequenceDiagram
    participant U as User
    participant EP as /agents/chat endpoint
    participant G as LangGraph
    participant P as planner
    participant M as memory
    participant R as retrieval
    participant A as Agent (e.g. Resume)
    participant C as confidence_evaluation
    participant L as persistence (AgentLog)
    participant DB as Postgres
    participant V as ChromaDB

    U->>EP: POST /agents/chat {message, agent}
    EP->>DB: load/create AgentSession + history
    EP->>G: run_agent(agent, ctx, db, session_id, user_id)
    G->>P: validate requested agent
    P->>M: route to selected agent
    M->>DB: load UserPreference rows
    M->>R: pass enriched context
    R->>V: query(text, category) per agent.rag_categories
    V-->>R: ranked chunks + metadata
    R->>A: ctx.retrieved_documents populated
    A-->>C: AgentResult(reply, confidence, reasoning, sources)
    C->>C: cap confidence if claimed-but-unsourced
    C->>L: finalize result
    L->>DB: write AgentLog (node_path, latency, doc ids) — no commit yet
    G-->>EP: AgentResult
    EP->>DB: write AgentMessage x2, commit (AgentLog + messages atomic)
    EP-->>U: {reply, confidence, sources}
```

## Why this shape

**Agents are isolated, not a monolith prompt.** Each agent (`app/agents/*.py`)
implements one `BaseAgent.handle()` method and owns its own system prompt and
fallback logic. **Phase 2 replaced the Phase 1 direct-dispatch orchestrator
with a real LangGraph `StateGraph`** (`planner → memory → retrieval → agent →
confidence_evaluation → persistence`) once there were enough agents
(Career, Resume, Skill Gap) that conditional routing and shared
retrieval/memory steps were worth the machinery. The `BaseAgent` contract
itself didn't change — `run_agent(agent_name, ctx)` is still the call shape
Phase 1's tests exercise unmodified.

**LLM calls are never inline in agent code.** Every agent goes through
`app/services/llm_client.py`, which is provider-agnostic and returns `None`
when no API key is configured. This is what makes the whole system runnable
and demoable — including in CI — without secrets, and it's what makes
swapping OpenAI ↔ Anthropic a one-line env var change rather than a
find-and-replace across agent files.

**RAG follows the identical fallback pattern as the LLM client.**
`app/ml/rag/embeddings.py` uses Sentence Transformers in production but
falls back to a deterministic hashing embedding when unavailable — this is
what let the entire retrieval → citation pipeline be built and tested in an
environment with no access to HuggingFace's model hub. The hash embedding is
explicitly *not* semantically rich (documented in the module docstring); it
exists to prove the pipeline wiring, not to be a real similarity model.

**Explainability is a first-class data shape, not a UI afterthought.**
`AgentResult` carries `confidence`, `reasoning`, and now `sources` (Phase 2)
on every single turn, and all three are persisted (`agent_messages.meta`,
`career_recommendations.reasoning`, `agent_logs`). The confidence-evaluation
node actively caps confidence when an agent expected RAG grounding but cited
no sources — a real check against overconfident, ungrounded answers, not a
pass-through node.

**Memory is two distinct things, modeled separately.** `AgentMessage`
(Phase 1) is the raw conversational log — what was literally said.
`ConversationSummary` and `UserPreference` (Phase 2) are *derived,
durable* memory — what the system should remember going forward, loaded by
the graph's `memory` node on every turn without replaying the full message
history into every prompt.

**Async session per request, sync engine only for Alembic.** SQLAlchemy's
async driver (`asyncpg`) can't be used by Alembic's migration runner, so
`config.py` exposes both `DATABASE_URL` (async, app runtime) and
`SYNC_DATABASE_URL` (sync, migrations only) from the same settings object —
one source of truth, two connection strings. Both Phase 1 and Phase 2
migrations have been verified against a real running Postgres instance
(autogenerate, upgrade, and a from-scratch re-apply), not just against
SQLAlchemy metadata.

## Phase 3: multi-agent collaboration pipeline

Distinct from the single-agent LangGraph above. `/agents/chat` runs exactly
one agent per call; `/agents/pipeline` runs a second, sequential graph where
each stage's output becomes the next stage's input — genuine handoff, not
independent calls bundled together.

```mermaid
sequenceDiagram
    participant U as User
    participant EP as /agents/pipeline
    participant CA as career_agent
    participant SG as skill_gap_agent
    participant RA as resume_agent
    participant V as verifier

    U->>EP: POST {message}
    EP->>CA: original message
    CA-->>EP: reply, confidence, sources
    EP->>EP: extract career direction from reply
    EP->>SG: "What skills am I missing for a {direction}?"
    SG-->>EP: reply, confidence, sources
    EP->>RA: "Score my resume for a {direction} role"
    RA-->>EP: reply, confidence, sources
    EP->>V: all 3 stages
    V->>V: check domain consistency across stages
    V->>V: confidence = weakest-stage-weighted blend
    V-->>EP: final_reply, final_confidence, conflicts_detected
    EP-->>U: full breakdown + synthesis
```

The verifier isn't a rubber stamp: it checks whether the Career Agent's
recommended direction actually matches the domain the Skill Gap Analyzer's
retrieved roadmap covers (a real, if simple, rule-based consistency check),
and caps the final confidence when they disagree — and separately,
aggregates confidence by weighting toward the *weakest* stage rather than
averaging, since a pipeline's trustworthiness is bottlenecked by its
weakest link.

## Phase 3: tool-calling framework

Agents can call typed, validated, retryable tools (`app/tools/`) for
operations that aren't LLM calls — DB lookups, RAG queries reframed as
structured lookups. Every tool goes through `BaseTool.execute()`, which
enforces a timeout and retries transient failures with linear backoff
before any individual tool needs to implement that itself. `ResumeAgent`
demonstrates real usage: its heuristic fallback calls the
`salary_statistics` tool to enrich its reply with actual persisted salary
data when a DB session is available, gracefully omitting it otherwise.

## Phase 3: ML explainability

`CareerAgent`'s fallback chain now has three tiers: LLM (if configured) →
ML model (if a DB session and a registered model are available) → keyword
heuristic (final safety net, zero dependencies). The ML tier
(`app/ml/career_classifier/`) is a logistic regression over interest
keywords, chosen specifically because its coefficients are *exactly*
interpretable — a feature's contribution to a prediction is the
coefficient itself, not a SHAP approximation needed for a black-box model.
Every prediction's feature importance, confidence, and model version are
persisted (`prediction_logs`), and the model itself is versioned in a
registry (`model_evaluations`) with real cross-validation metrics from
training, not just a final accuracy number.

## What's built vs. planned

| Layer | Status | Notes |
|---|---|---|
| FastAPI app, JWT auth, RBAC | ✅ Working | Refresh tokens, OAuth — Phase 4 |
| DB schema (16 tables), Alembic | ✅ 3 migrations verified against live Postgres | — |
| LangGraph orchestrator | ✅ Working — 6-node graph, tested | LLM-based planner once routing gets ambiguous |
| Multi-agent collaboration pipeline | ✅ Working — career→skill_gap→resume→verifier with structured handoffs, conflict detection | More pipelines for other agent combinations — Phase 4 |
| Career / Resume / Skill Gap Agents | ✅ Tested end-to-end incl. RAG grounding + real ML predictions | 12 more agents, same contract — Phase 4 |
| Tool-calling framework | ✅ Working — typed I/O, timeout, retry, 3 real tools | More tools as more agents need them |
| ML pipeline (Career Affinity Classifier) | ✅ Trained, cross-validated, versioned registry, real feature-importance explainability | More models (resume scoring, dropout risk) — Phase 4 |
| Memory (UserPreference, ConversationSummary) | ✅ Preferences load-tested; summary model exists, generation job not yet wired | Phase 4 |
| RAG pipeline (hybrid search, MMR, chunking, versioning) | ✅ Working with hash-fallback embedder | Swap to Sentence Transformers / OpenAI embeddings once network access allows |
| Security (rate limiting, headers, prompt-injection filter, audit log) | ✅ All tested against real Redis/Postgres | CSP tuned to actual frontend origins once deployed |
| Monitoring (Prometheus, structured logging, deep health checks) | ✅ `/metrics` verified, `/health/ready` checks 3 real dependencies | Grafana dashboards — needs real traffic to be worth building |
| Docker Compose (multi-stage, non-root) | ✅ Dockerfile syntax verified | Not run against an actual Docker daemon (sandbox limitation) |
| React frontend | 🔲 Phase 1 skeleton only | Dashboards, citation UI — Phase 4 |
| Analytics dashboards | 🔲 Not started | `agent_logs` + `prediction_logs` already capture the data they'll need |
| CI/CD | ✅ Postgres + Redis service containers, migrations + tests gate every PR | Frontend testing — Phase 4 |

See `docs/FOLDER_STRUCTURE.md` for what every directory is responsible for,
`docs/DATABASE.md` for the full ER diagram and schema rationale, and
`docs/DEPLOYMENT.md` for what's actually been verified about running this
in production vs. what's a standard-but-unverified pattern.
