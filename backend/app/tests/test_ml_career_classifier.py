import pytest

from app.agents.base import AgentContext
from app.agents.career_agent import CareerAgent
from app.ml.career_classifier.dataset import generate_dataset
from app.ml.career_classifier.predictor import predict
from app.ml.career_classifier.train import train_and_evaluate


# --- Dataset ---

def test_dataset_generation_is_deterministic():
    X1, y1 = generate_dataset(samples_per_class=10, seed=42)
    X2, y2 = generate_dataset(samples_per_class=10, seed=42)
    assert X1 == X2
    assert y1 == y2


def test_dataset_generation_produces_all_labels():
    X, y = generate_dataset(samples_per_class=5, seed=1)
    assert set(y) == {"AI/ML Engineer", "Full-Stack Developer", "Data Analyst", "Product Manager"}
    assert len(X) == len(y) == 20


# --- Training (pure, no DB) ---

def test_train_and_evaluate_produces_real_cv_metrics():
    result = train_and_evaluate(samples_per_class=15, n_folds=3, seed=1)
    metrics = result["metrics"]
    assert 0.0 <= metrics["cv_accuracy_mean"] <= 1.0
    assert len(metrics["cv_accuracy_per_fold"]) == 3
    assert result["training_samples"] == 60
    assert len(result["feature_names"]) > 0


def test_trained_model_predicts_reasonable_class_for_unambiguous_input():
    """Sanity check on the model itself, independent of the registry/DB
    layer: an input drawn straight from one class's keyword pool should
    predict that class."""
    result = train_and_evaluate(samples_per_class=20, seed=1)
    model, vectorizer = result["model"], result["vectorizer"]

    from app.ml.career_classifier.train import _vectorize

    X, _ = _vectorize([["react", "javascript", "html", "css", "frontend"]], vectorizer)
    prediction = model.predict(X)[0]
    assert prediction == "Full-Stack Developer"


# --- Predictor (real DB + registry) ---

@pytest.mark.asyncio
async def test_predictor_returns_explainable_prediction(db_session, trained_model):
    result = await predict(["react", "javascript", "css"], db_session, log_prediction=False)
    assert result.predicted_label in {"AI/ML Engineer", "Full-Stack Developer", "Data Analyst", "Product Manager"}
    assert 0.0 <= result.confidence <= 1.0
    assert len(result.feature_importance) > 0
    assert abs(sum(result.all_class_probabilities.values()) - 1.0) < 0.01


@pytest.mark.asyncio
async def test_predictor_logs_prediction_when_requested(db_session, trained_model):
    from sqlalchemy import select

    from app.models.ml import PredictionLog

    result = await predict(["python", "pytorch", "deep learning"], db_session, log_prediction=True)

    rows = await db_session.execute(
        select(PredictionLog).where(PredictionLog.predicted_label == result.predicted_label).order_by(
            PredictionLog.created_at.desc()
        )
    )
    logged = rows.scalars().first()
    assert logged is not None
    assert logged.model_version == result.model_version


# --- Agent integration ---

@pytest.mark.asyncio
async def test_career_agent_uses_ml_model_when_db_available(db_session, trained_model):
    ctx = AgentContext(
        user_message="What career should I pursue?",
        student_profile={"interests": ["python", "machine learning", "tensorflow"]},
    )
    ctx.db = db_session

    result = await CareerAgent().handle(ctx)
    assert "trained model" in result.reply.lower()
    assert result.feature_importance is not None
    assert len(result.feature_importance) > 0


@pytest.mark.asyncio
async def test_career_agent_falls_back_to_heuristic_without_db():
    """Backward compatibility: no db session (Phase 1/2 calling convention)
    must still work, using the original keyword-overlap heuristic."""
    ctx = AgentContext(
        user_message="I love python and machine learning, what career should I pursue?",
        student_profile={"interests": ["python", "machine learning"]},
    )
    result = await CareerAgent().handle(ctx)  # ctx.db is None by default
    assert result.feature_importance is None
    assert "heuristic" in result.reasoning.lower()
