"""
Shared pytest fixtures.

The `dispose_engine_per_test` fixture exists to fix a real bug, not paper
over a flaky test: SQLAlchemy's async engine holds a pool of asyncpg
connections bound to the event loop they were created on. pytest-asyncio
0.24 only supports session-scoped *fixture* loops via ini config
(asyncio_default_fixture_loop_scope) — each *test function* still gets its
own fresh event loop by default, with no ini option in this version to
change that. That mismatch meant a connection opened during test A's loop
would still be sitting in the pool when test B (a different loop) tried to
reuse or close it, surfacing as "RuntimeError: ... attached to a different
loop" on whichever test happened to trigger pool eviction.

Disposing the engine's pool after every test forces a fresh connection to
be opened in whatever loop the next test runs in, removing the cross-loop
reuse entirely. This costs a new asyncpg connection per test (cheap on
local Postgres) in exchange for correctness.
"""
import pytest

from app.db.session import AsyncSessionLocal, engine


@pytest.fixture(autouse=True)
async def dispose_engine_per_test():
    yield
    await engine.dispose()


@pytest.fixture
async def db_session():
    """A real AsyncSession against the test Postgres instance, for tests
    that need direct DB access (e.g. tools that take a session). Tests
    using this fixture write real rows that persist after the test — same
    convention already used by the integration tests in test_orchestrator.py
    and test_pipeline.py, which write AgentSession/AgentMessage rows without
    explicit cleanup."""
    async with AsyncSessionLocal() as session:
        yield session


@pytest.fixture
async def trained_model(db_session):
    """Ensures an active career_affinity_classifier is registered before a
    test runs. Trains one (cheap — ~120 synthetic samples, sub-second) only
    if no active model already exists, so repeated test runs don't
    re-train unnecessarily."""
    from sqlalchemy import select

    from app.models.ml import ModelEvaluation

    existing = await db_session.execute(
        select(ModelEvaluation).where(
            ModelEvaluation.model_name == "career_affinity_classifier",
            ModelEvaluation.is_active.is_(True),
        )
    )
    if existing.scalar_one_or_none() is None:
        from app.ml.career_classifier.train import train_and_register

        await train_and_register(samples_per_class=20, n_folds=3)
