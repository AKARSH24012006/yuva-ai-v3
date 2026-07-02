"""
Lightweight model registry. Not MLflow — this is the minimum real metadata
needed to answer "which model version produced this prediction, and how
good was it when trained": a versioned row per training run, with the
artifact path and metrics, that ML-backed agents can reference when
explaining a prediction. Swapping to MLflow later means writing to both
places for a transition period, not a redesign.
"""
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class ModelEvaluation(Base):
    __tablename__ = "model_evaluations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    model_name: Mapped[str] = mapped_column(String(100), index=True)  # e.g. "career_affinity_classifier"
    version: Mapped[str] = mapped_column(String(50))  # e.g. "v1_20260630"
    artifact_path: Mapped[str] = mapped_column(String(500))
    metrics: Mapped[dict] = mapped_column(JSONB)  # accuracy, f1, per-fold scores, confusion matrix
    feature_names: Mapped[list[str]] = mapped_column(JSONB)
    training_samples: Mapped[int] = mapped_column()
    is_active: Mapped[bool] = mapped_column(default=False)  # which version agents currently load
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PredictionLog(Base):
    """One row per ML-backed prediction actually served to a user — the
    explainability requirement ('every prediction must provide confidence,
    feature importance, evidence') needs something durable to point at,
    distinct from the conversational AgentMessage."""
    __tablename__ = "prediction_logs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    model_name: Mapped[str] = mapped_column(String(100), index=True)
    model_version: Mapped[str] = mapped_column(String(50))
    predicted_label: Mapped[str] = mapped_column(String(255))
    confidence: Mapped[float] = mapped_column(Float)
    feature_importance: Mapped[dict] = mapped_column(JSONB)  # {"python": 0.42, "design": -0.1, ...}
    input_features: Mapped[dict] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
