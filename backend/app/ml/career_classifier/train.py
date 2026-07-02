"""
Trains the Career Affinity Classifier and registers it.

Pipeline: keyword lists -> CountVectorizer (multi-hot over a learned
vocabulary) -> multinomial LogisticRegression. Logistic regression chosen
deliberately over a more "impressive" model (e.g. gradient boosting): its
coefficients are directly interpretable per-feature, which is what the
explainability requirement (feature importance per prediction) needs —
a black-box-but-higher-accuracy model would need a SHAP layer bolted on to
get the same transparency this gets for free from the model's own structure.

Run as: python -m app.ml.career_classifier.train
"""
import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_score

from app.db.session import AsyncSessionLocal
from app.ml.career_classifier.dataset import generate_dataset
from app.models.ml import ModelEvaluation

MODEL_NAME = "career_affinity_classifier"
MODELS_DIR = Path(__file__).resolve().parents[3] / "models"


def _vectorize(X: list[list[str]], vectorizer: CountVectorizer | None = None):
    """Keyword lists -> space-joined strings -> CountVectorizer's multi-hot
    matrix. Fits a new vectorizer if none is passed (training); reuses an
    existing one otherwise (inference must use the exact training vocabulary)."""
    joined = [" ".join(k.replace(" ", "_") for k in sample) for sample in X]
    if vectorizer is None:
        vectorizer = CountVectorizer(binary=True)
        matrix = vectorizer.fit_transform(joined)
    else:
        matrix = vectorizer.transform(joined)
    return matrix, vectorizer


def train_and_evaluate(samples_per_class: int = 30, n_folds: int = 5, seed: int = 42) -> dict:
    X_raw, y = generate_dataset(samples_per_class=samples_per_class, seed=seed)
    X, vectorizer = _vectorize(X_raw)

    model = LogisticRegression(max_iter=1000)

    # Real cross-validation, not a single train/test split — reports the
    # actual variance across folds, which a single split would hide.
    skf = StratifiedKFold(n_splits=n_folds, shuffle=True, random_state=seed)
    cv_accuracy = cross_val_score(model, X, y, cv=skf, scoring="accuracy")
    cv_f1 = cross_val_score(model, X, y, cv=skf, scoring="f1_macro")

    # Final fit on the full dataset for the deployed model (standard practice:
    # CV estimates generalization, the shipped model uses all available data).
    model.fit(X, y)
    train_predictions = model.predict(X)
    report = classification_report(y, train_predictions, output_dict=True)

    metrics = {
        "cv_accuracy_mean": round(float(np.mean(cv_accuracy)), 4),
        "cv_accuracy_std": round(float(np.std(cv_accuracy)), 4),
        "cv_accuracy_per_fold": [round(float(s), 4) for s in cv_accuracy],
        "cv_f1_macro_mean": round(float(np.mean(cv_f1)), 4),
        "cv_f1_macro_std": round(float(np.std(cv_f1)), 4),
        "train_accuracy": round(float(accuracy_score(y, train_predictions)), 4),
        "train_f1_macro": round(float(f1_score(y, train_predictions, average="macro")), 4),
        "classification_report": report,
    }

    return {
        "model": model,
        "vectorizer": vectorizer,
        "metrics": metrics,
        "feature_names": vectorizer.get_feature_names_out().tolist(),
        "training_samples": len(X_raw),
    }


async def train_and_register(samples_per_class: int = 30, n_folds: int = 5, seed: int = 42) -> ModelEvaluation:
    result = train_and_evaluate(samples_per_class, n_folds, seed)

    MODELS_DIR.mkdir(exist_ok=True)
    version = f"v_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')}"
    artifact_path = MODELS_DIR / f"{MODEL_NAME}_{version}.joblib"
    joblib.dump({"model": result["model"], "vectorizer": result["vectorizer"]}, artifact_path)

    async with AsyncSessionLocal() as db:
        from sqlalchemy import update

        # Deactivate any previously active version of this model — only one
        # active version per model_name at a time, the one the predictor loads.
        await db.execute(
            update(ModelEvaluation)
            .where(ModelEvaluation.model_name == MODEL_NAME, ModelEvaluation.is_active.is_(True))
            .values(is_active=False)
        )

        evaluation = ModelEvaluation(
            model_name=MODEL_NAME,
            version=version,
            artifact_path=str(artifact_path),
            metrics=result["metrics"],
            feature_names=result["feature_names"],
            training_samples=result["training_samples"],
            is_active=True,
        )
        db.add(evaluation)
        await db.commit()
        await db.refresh(evaluation)

    return evaluation


if __name__ == "__main__":
    evaluation = asyncio.run(train_and_register())
    print(f"Trained and registered {MODEL_NAME} {evaluation.version}")
    print(f"  CV accuracy: {evaluation.metrics['cv_accuracy_mean']} (+/- {evaluation.metrics['cv_accuracy_std']})")
    print(f"  CV F1 (macro): {evaluation.metrics['cv_f1_macro_mean']} (+/- {evaluation.metrics['cv_f1_macro_std']})")
    print(f"  Training samples: {evaluation.training_samples}")
    print(f"  Artifact: {evaluation.artifact_path}")
    if evaluation.metrics["cv_accuracy_mean"] >= 0.99:
        print(
            "  NOTE: near-perfect CV accuracy reflects this synthetic dataset's "
            "deliberately class-specific keyword pools (see dataset.py), which "
            "makes the classes nearly linearly separable by design. This "
            "validates the training/registry/inference pipeline works "
            "correctly — it is NOT a claim about real-world predictive "
            "accuracy, which depends on real, noisier student data the "
            "architecture is ready to ingest once available."
        )
