# Python 3.13 / Windows Compatibility

## Methodology

"Does this package work on Windows + Python 3.13" can't be answered from
training-data memory reliably — wheel availability changes weekly, and
getting this wrong silently would defeat the point of asking. Every claim
below is backed by one of two real checks:

1. **Wheel resolution**, using pip's actual resolver pointed at a different
   target platform/interpreter than the one running it:
   ```bash
   pip download -r requirements.txt --platform win_amd64 \
       --python-version 3.13 --implementation cp --abi cp313 --only-binary=:all:
   ```
   This downloads real wheel files (not a simulated/dry-run claim) and
   resolves the *full* transitive dependency tree, which is what actually
   matters — a top-level package can have a wheel while one of its
   dependencies doesn't.

2. **Source-level audit** of this codebase's full dependency tree (every
   installed package's source, not just direct dependencies) for usage of
   the 19 standard-library modules [PEP 594](https://peps.python.org/pep-0594/)
   removed in Python 3.13 (`cgi`, `crypt`, `telnetlib`, `audioop`, etc.).

This sandbox has no Docker daemon and (confirmed during this audit) no
network path to an actual Python 3.13 binary either — `uv python install
3.13`'s only download path goes through
`release-assets.githubusercontent.com`, which isn't in this environment's
allowed domain list. So nothing here was run *inside* a live Python 3.13
process. What *was* verified: real wheel files exist and resolve correctly
for win_amd64/cp313 across the entire dependency tree, and no reachable
code path in this codebase or its dependencies touches a removed stdlib
module in a way that would crash. That combination is strong evidence, not
proof from execution — flagged honestly, same as every other unverified
claim in this repo's other docs.

## A real limitation of the wheel-resolution method, found and worked around

Passing `--platform win_amd64` only changes which **wheel tags** pip will
match — it does **not** change how pip evaluates **environment markers**
(`sys_platform == "win32"`, `platform_system == "Linux"`, etc.), which
always evaluate against the *actual* running interpreter (this sandbox's
Linux). This surfaced as several false-positive resolution failures during
this audit:

- `uvloop` (a transitive dep of `uvicorn[standard]`, and again of
  `chromadb`'s own internal `uvicorn[standard]` pin): its own declared
  marker is `sys_platform != "win32"` — confirmed by inspecting uvicorn's
  wheel `METADATA` directly. On real Windows, pip evaluates this marker as
  `False` and correctly skips `uvloop` entirely (it's Unix-only by design,
  using `libuv`). On this Linux sandbox, the marker evaluates `True`,
  pip tries to find a Windows wheel for it, finds none (correctly — none
  exists), and reports a failure that would never occur on real Windows.
- `nvidia-nccl-cu12` / `nvidia-nccl-cu13` (transitive deps of `xgboost` and
  `torch` respectively): both declare `platform_system == "Linux"`,
  confirmed via metadata inspection for `xgboost`. Same false-positive
  pattern.

Every "ResolutionImpossible" hit during this audit was one of these two
markers — confirmed by stripping the affected package from the resolution
list and observing everything else (chromadb's full ~40-package tree,
langgraph's tree, scikit-learn, pandas, sentence-transformers minus torch's
CUDA extras) resolve cleanly. This was checked four independent times
across different resolution runs, each time landing on the same two
already-explained markers — not a new issue each time.

## Changes made, and why

### 1. `psycopg2-binary`: `2.9.9` → `2.9.12`

**Real, confirmed problem.** `psycopg2-binary==2.9.9` has no wheel at all
for `cp313`-anything — `pip download` against win_amd64/cp313 returned
"Could not find a version that satisfies the requirement... (from
versions: 2.9.10, 2.9.11, 2.9.12)". This is the exact kind of issue named
in the request. Bumped to `2.9.12` (latest), confirmed it has a
`cp313-win_amd64` wheel, and verified it doesn't break anything in this
codebase — **psycopg2 is actually used here**, by Alembic's sync engine
(`SYNC_DATABASE_URL` in `app/core/config.py`). Re-ran all 3 Alembic
migrations against a freshly dropped Postgres database and the full 62-test
pytest suite with the bumped version: both pass unchanged.

### 2. `mlflow`: `2.16.2` → `2.18.0`

**Real, confirmed problem — this is the `pyarrow` issue named in the
request, just one level removed.** `mlflow` isn't directly pinned to
`pyarrow`, but `mlflow==2.16.2` requires `pyarrow<18,>=4.0.0`. `pyarrow`
itself only ships `cp313` wheels starting at version `18.0.0` — so the
*range* mlflow's old pin allows has zero installable versions on Python
3.13, regardless of platform. Confirmed via metadata inspection
(`Requires-Dist: pyarrow <18,>=4.0.0` in mlflow 2.16.2's METADATA) and
confirmed `mlflow==2.18.0` relaxes this to `pyarrow<19,>=4.0.0`, which
correctly resolves to `pyarrow 18.1.0` (a real `cp313-win_amd64` wheel).
`mlflow` is in this codebase's "declared but not yet imported by any code"
section (see `requirements.txt`'s own comment), so this change has zero
functional risk to verify beyond "does it install" — already confirmed.

### Everything else: unchanged, individually verified

Every other pinned version in the file — `fastapi`, `uvicorn[standard]`,
`pydantic`, `pydantic-settings`, `sqlalchemy`, `alembic`, `asyncpg`,
`redis`, `celery`, `python-jose[cryptography]`, `passlib[bcrypt]`,
`bcrypt`, `python-multipart`, `httpx`, `email-validator`, `langgraph`,
`chromadb`, `numpy`, `scikit-learn`, `pandas`, `pytest`, `pytest-asyncio`,
`structlog`, `rank_bm25`, `joblib`, `prometheus-fastapi-instrumentator`,
`sentence-transformers`, `xgboost`, `lightgbm` — already had real
`cp313`/`win_amd64` wheels (or, for pure-Python packages, no platform
constraint at all) at their currently pinned versions. No changes needed.

### Considered and explicitly NOT changed

**`passlib[bcrypt]==1.7.4`** does `from crypt import crypt as _crypt`
inside a `try/except ImportError` block (`passlib/utils/__init__.py`).
Python 3.13 removed the `crypt` module entirely (PEP 594), so this import
will raise `ImportError` on 3.13 — but it's caught, and `passlib` falls
back to `_crypt = None`. This codebase only uses passlib's **bcrypt**
backend (`CryptContext(schemes=["bcrypt"])` in `app/core/security.py`),
which doesn't touch the `crypt` module path at all. Verified this is a
soft, harmless degradation, not a functional break — no code change
needed. Worth knowing: `passlib` has been effectively unmaintained since
its `1.7.4` release in 2020 (this is also why Phase 3 had to separately
pin `bcrypt==4.0.1` — newer bcrypt versions broke passlib's backend
detection). If this surfaces real problems on an actual Python 3.13/Windows
run, the fix would be replacing passlib's `CryptContext` with the `bcrypt`
library called directly (`app/core/security.py` only uses two functions,
`hash_password`/`verify_password` — a small, contained change) rather than
chasing further passlib compatibility patches. Not done here since nothing
currently breaks and it wasn't asked for as a structural change — flagged
as a known fragility, not fixed preemptively.

**`gunicorn`** (an unconditional `mlflow` dependency, no platform marker)
ships a pure-Python wheel that installs fine on Windows but doesn't
actually run there — it depends on `os.fork`/`fcntl`, Unix-only. This
doesn't block `pip install` (the literal ask), and `mlflow`'s WSGI server
component (which is what needs `gunicorn`) isn't something this codebase
uses — `mlflow` itself isn't imported anywhere yet. Flagged for
completeness, not fixed, since it doesn't affect this codebase's actual
functionality.

**`onnxruntime`** (a `chromadb` dependency, used for default embedding
functions chromadb doesn't even use in this codebase — see
`app/ml/rag/embeddings.py`, which never imports chromadb's built-in
embedding functions) has a `cp313-win_amd64` wheel and installs fine.
Worth knowing for anyone running this on a bare Windows machine:
`onnxruntime` has a documented runtime dependency on the Microsoft Visual
C++ Redistributable being present on the system — a Windows operational
note, not a `pip install` blocker, and not specific to this project.

## Summary

| Package | Old | New | Reason |
|---|---|---|---|
| `psycopg2-binary` | `2.9.9` | `2.9.12` | No `cp313` wheel existed at `2.9.9` on any platform |
| `mlflow` | `2.16.2` | `2.18.0` | Capped `pyarrow<18`, which has no `cp313` wheels; `2.18.0` relaxes to `<19` |

Two changes, both verified against real wheel files for win_amd64/cp313,
and both re-verified against this codebase's actual test suite (62/62
passing) where the changed package is actually used (`psycopg2-binary`,
via Alembic). `mlflow` has zero functional surface in this codebase to
verify beyond installability.
