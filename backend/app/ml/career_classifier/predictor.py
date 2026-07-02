"""
Loads the currently active model from the registry (ModelEvaluation table)
and produces predictions with real, computed feature importance — not a
fixed/fake explanation. For logistic regression, a feature's contribution to
the predicted class's log-odds is exactly `coefficient * feature_value`,
which for a binary (present/absent) multi-hot feature is just the
coefficient itself when present. This is mathematically exact, not an
approximation like SHAP needs to be for non-linear models — another reason
logistic regression was the right choice here, not just the simple one.
"""
import joblib
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ml import ModelEvaluation, PredictionLog

_MODEL_NAME = "career_affinity_classifier"
_cached_artifact: dict | None = None
_cached_version: str | None = None


class CareerPrediction(BaseModel):
    predicted_label: str
    confidence: float
    feature_importance: dict[str, float]  # only features present in the input, signed contribution
    model_version: str
    all_class_probabilities: dict[str, float]


async def _load_active_model(db: AsyncSession) -> tuple[dict, str]:
    global _cached_artifact, _cached_version

    result = await db.execute(
        select(ModelEvaluation).where(
            ModelEvaluation.model_name == _MODEL_NAME, ModelEvaluation.is_active.is_(True)
        )
    )
    evaluation = result.scalar_one_or_none()
    if evaluation is None:
        raise RuntimeError(
            f"No active '{_MODEL_NAME}' model registered. Run "
            f"`python -m app.ml.career_classifier.train` first."
        )

    if _cached_version != evaluation.version:
        _cached_artifact = joblib.load(evaluation.artifact_path)
        _cached_version = evaluation.version

    return _cached_artifact, evaluation.version


async def predict(keywords: list[str], db: AsyncSession, log_prediction: bool = True) -> CareerPrediction:
    artifact, version = await _load_active_model(db)
    model = artifact["model"]
    vectorizer = artifact["vectorizer"]

    joined = " ".join(k.lower().replace(" ", "_") for k in keywords)
    X = vectorizer.transform([joined])

    probabilities = model.predict_proba(X)[0]
    classes = model.classes_
    predicted_idx = probabilities.argmax()
    predicted_label = classes[predicted_idx]
    confidence = float(probabilities[predicted_idx])

    # Real feature importance: which present features pushed toward the
    # predicted class, and by how much (the model's actual coefficients for
    # that class, restricted to features present in this input).
    feature_names = vectorizer.get_feature_names_out()
    present_indices = X.nonzero()[1]
    class_coefficients = model.coef_[predicted_idx] if len(classes) > 2 else model.coef_[0]

    feature_importance = {feature_names[i]: round(float(class_coefficients[i]), 4) for i in present_indices}
    # Sort by absolute contribution, descending — most explanatory first.
    feature_importance = dict(sorted(feature_importance.items(), key=lambda kv: abs(kv[1]), reverse=True))

    if log_prediction:
        db.add(
            PredictionLog(
                model_name=_MODEL_NAME,
                model_version=version,
                predicted_label=predicted_label,
                confidence=confidence,
                feature_importance=feature_importance,
                input_features={"keywords": keywords},
            )
        )
        await db.commit()

    return CareerPrediction(
        predicted_label=predicted_label,
        confidence=round(confidence, 4),
        feature_importance=feature_importance,
        model_version=version,
        all_class_probabilities={c: round(float(p), 4) for c, p in zip(classes, probabilities)},
    )
