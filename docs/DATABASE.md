# YUVA AI — Database Design

## Entity-Relationship Diagram (Phase 2)

```mermaid
erDiagram
    USERS ||--o| STUDENT_PROFILES : has
    USERS ||--o{ AGENT_SESSIONS : starts
    USERS ||--o{ USER_PREFERENCES : has
    STUDENT_PROFILES ||--o{ STUDENT_SKILLS : has
    STUDENT_PROFILES ||--o{ CAREER_RECOMMENDATIONS : receives
    SKILLS ||--o{ STUDENT_SKILLS : "referenced by"
    CAREER_PATHS ||--o{ CAREER_RECOMMENDATIONS : "recommended as"
    AGENT_SESSIONS ||--o{ AGENT_MESSAGES : contains
    AGENT_SESSIONS ||--o{ AGENT_LOGS : produces
    AGENT_SESSIONS ||--o| CONVERSATION_SUMMARIES : summarized_by

    USERS {
        uuid id PK
        string email UK
        string hashed_password
        string full_name
        enum role
        bool is_active
        datetime created_at
    }

    STUDENT_PROFILES {
        uuid id PK
        uuid user_id FK
        string education_level
        string institution
        float cgpa
        string[] interests
        string[] target_domains
        jsonb extra_attributes
        jsonb profile_embedding
    }

    SKILLS {
        uuid id PK
        string name UK
        string category
    }

    STUDENT_SKILLS {
        uuid id PK
        uuid profile_id FK
        uuid skill_id FK
        int proficiency
    }

    CAREER_PATHS {
        uuid id PK
        string title UK
        text description
        string[] required_skills
        float avg_salary_inr
        string growth_outlook
        jsonb path_embedding
    }

    CAREER_RECOMMENDATIONS {
        uuid id PK
        uuid profile_id FK
        uuid career_path_id FK
        float confidence_score
        text reasoning
        string generated_by_agent
        datetime created_at
    }

    AGENT_SESSIONS {
        uuid id PK
        uuid user_id FK
        string title
        string active_agent
        datetime created_at
    }

    AGENT_MESSAGES {
        uuid id PK
        uuid session_id FK
        string role
        string agent_name
        text content
        jsonb meta
        datetime created_at
    }

    CONVERSATION_SUMMARIES {
        uuid id PK
        uuid session_id FK
        text summary_text
        jsonb key_facts
        int turns_covered
        datetime updated_at
    }

    USER_PREFERENCES {
        uuid id PK
        uuid user_id FK
        string key
        string value
        float confidence
        string inferred_by_agent
        datetime updated_at
    }

    AGENT_LOGS {
        uuid id PK
        uuid session_id FK
        string agent_name
        jsonb node_path
        jsonb retrieved_doc_ids
        int latency_ms
        float confidence
        text error
        datetime created_at
    }

    KNOWLEDGE_DOCUMENTS {
        uuid id PK
        string chroma_id UK
        string title
        string category
        string source_url
        text content
        datetime created_at
    }
```

`KNOWLEDGE_DOCUMENTS` has no FK to the conversational tables — it's joined
logically (`agent_logs.retrieved_doc_ids` / `agent_messages.meta.sources`
store titles, matched against `knowledge_documents.title` for display) rather
than via a hard foreign key, since the vectors themselves live in Chroma, not
Postgres.

## Phase 3 additions

Three more tables, plus two new columns on `knowledge_documents`:

```mermaid
erDiagram
    MODEL_EVALUATIONS ||--o{ PREDICTION_LOGS : "versions referenced by"
    USERS ||--o{ AUDIT_LOGS : "generates"

    MODEL_EVALUATIONS {
        uuid id PK
        string model_name
        string version
        string artifact_path
        jsonb metrics
        jsonb feature_names
        int training_samples
        bool is_active
        datetime created_at
    }

    PREDICTION_LOGS {
        uuid id PK
        string model_name
        string model_version
        string predicted_label
        float confidence
        jsonb feature_importance
        jsonb input_features
        datetime created_at
    }

    AUDIT_LOGS {
        uuid id PK
        uuid user_id FK
        string event_type
        string ip_address
        jsonb detail
        datetime created_at
    }
```

`knowledge_documents` gained `content_hash` (SHA-256 of `content`, indexed)
and `version` (incremented on content change) — these are what make
ingestion incremental: a document whose hash hasn't changed since the last
run is skipped entirely, never re-embedded.

**Why a registry table instead of just files on disk.** `model_evaluations`
answers "which model version is currently live, and what were its real
cross-validation metrics when trained" without needing to parse filenames
or maintain a separate metadata file alongside each `.joblib` artifact.
Exactly one row per `model_name` has `is_active = true` at a time — that's
the version `predictor.py` loads, and retraining flips this flag
atomically rather than the predictor needing to know "latest by date" is
the same thing as "currently deployed."

**Why prediction_logs is separate from agent_messages.** `agent_messages`
is conversational content (what was said in a chat turn).
`prediction_logs` is one row per actual ML inference — model version,
confidence, and the *exact* feature importance that produced it — which a
conversational log isn't structured to hold efficiently or query
("show me every low-confidence AI/ML Engineer prediction this week" is a
`prediction_logs` query, not an `agent_messages` text search).

**Why audit_logs is separate from agent_logs.** `agent_logs` (Phase 2) is
execution tracing for the multi-agent graph — useful for debugging *agent*
behavior. `audit_logs` is specifically auth/security events (login
success/failure, rate-limit hits, prompt-injection flags) — what a security
review or incident investigation needs, indexed by `event_type` and
`user_id` for that purpose, not mixed in with general execution telemetry.

## Design notes

**Normalization.** Skills are modeled as their own table with a `student_skills`
join table (proficiency 1-5) rather than a string array on the profile, so skill
names stay canonical and queryable (e.g. "which students know React?" is an
indexed join, not a JSON scan).

**Indexes.** `users.email` is unique+indexed (login lookups). `skills.name` and
`knowledge_documents.chroma_id` are unique+indexed. Every foreign key gets an
implicit btree index from Postgres; `agent_messages.session_id` and
`agent_logs.session_id` are the two hottest FK lookups in the app and benefit
most.

**Embeddings.** `profile_embedding` and `path_embedding` are stored as JSONB for
portability and easy inspection in this skeleton. The Phase 2 RAG pipeline
moves document vectors into Chroma (`app/ml/rag/vector_store.py`) and keeps
only a provenance row (`knowledge_documents`) in Postgres — Postgres is not a
vector database and shouldn't be asked to do cosine-similarity search at
scale. The same pattern is the intended path for `profile_embedding` /
`path_embedding` once student-profile semantic matching is built (Phase 3).

**Memory is split into two tables on purpose.** `agent_messages` is the raw,
unbounded conversational log. `conversation_summaries` is a single
periodically-regenerated row per session — the graph's `memory` node is meant
to read this instead of replaying the full message history into every prompt
once sessions get long. `user_preferences` is separate again: durable,
*cross-session* signal inferred by agents over time (one row per
user+key, not a blob), distinct from both the raw log and the
student-edited `student_profiles`.

**Explainability by design.** `career_recommendations.reasoning`,
`agent_messages.meta` (confidence + reasoning + sources per turn), and the
new `agent_logs` table (full node path, retrieved doc ids, latency) together
give the Explainability/Analytics Dashboards real data to render without any
new backend work when that phase starts.

**Caching strategy.** Redis sits in front of two read-heavy, slow-changing
queries: `career_paths` listings (TTL ~1hr, invalidated on admin edit) and a
student's resolved skill graph (TTL ~10min, invalidated on profile update).
Agent conversation state itself is NOT cached — it's the source of truth and
lives in Postgres so memory survives restarts.

**Migration strategy.** Alembic, one migration per schema change, autogenerated
from `Base.metadata` then hand-reviewed (autogenerate misses some Postgres-only
constructs like partial indexes). Both migrations in this repo
(`68542ab5481d_initial_schema`, `69e87b8b1a60_add_memory_and_knowledge_tables`)
have been verified end-to-end against a real running Postgres instance —
autogenerated, applied, and re-applied from a freshly dropped database — not
just checked against SQLAlchemy metadata. `alembic upgrade head` runs as a
one-shot container in `docker-compose.yml` before the API container starts.
