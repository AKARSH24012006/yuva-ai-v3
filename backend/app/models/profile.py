import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class StudentProfile(Base):
    __tablename__ = "student_profiles"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True
    )
    education_level: Mapped[str | None] = mapped_column(String(100))
    institution: Mapped[str | None] = mapped_column(String(255))
    cgpa: Mapped[float | None] = mapped_column(Float)
    interests: Mapped[list[str] | None] = mapped_column(ARRAY(String))
    target_domains: Mapped[list[str] | None] = mapped_column(ARRAY(String))
    bio: Mapped[str | None] = mapped_column(Text)
    # Free-form structured data (quiz answers, personality signals, etc.)
    extra_attributes: Mapped[dict | None] = mapped_column(JSONB)
    # Embedding vector for semantic profile matching, stored as JSON list of floats.
    # Kept here for portability; production deploys this same vector into Chroma/FAISS.
    profile_embedding: Mapped[list[float] | None] = mapped_column(JSONB)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    user: Mapped["User"] = relationship(back_populates="profile")  # noqa: F821
    skills: Mapped[list["StudentSkill"]] = relationship(
        back_populates="profile", cascade="all, delete-orphan"
    )
    recommendations: Mapped[list["CareerRecommendation"]] = relationship(
        back_populates="profile", cascade="all, delete-orphan"
    )


class Skill(Base):
    __tablename__ = "skills"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(150), unique=True, index=True)
    category: Mapped[str | None] = mapped_column(String(100))  # e.g. "programming", "soft-skill"


class StudentSkill(Base):
    """Association table: a student's proficiency in a given skill."""
    __tablename__ = "student_skills"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    profile_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("student_profiles.id", ondelete="CASCADE")
    )
    skill_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("skills.id"))
    proficiency: Mapped[int] = mapped_column(Integer, default=1)  # 1-5 scale

    profile: Mapped["StudentProfile"] = relationship(back_populates="skills")
    skill: Mapped["Skill"] = relationship()


class CareerPath(Base):
    __tablename__ = "career_paths"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(255), unique=True)
    description: Mapped[str | None] = mapped_column(Text)
    required_skills: Mapped[list[str] | None] = mapped_column(ARRAY(String))
    avg_salary_inr: Mapped[float | None] = mapped_column(Float)
    growth_outlook: Mapped[str | None] = mapped_column(String(50))  # e.g. "high", "medium", "low"
    path_embedding: Mapped[list[float] | None] = mapped_column(JSONB)


class CareerRecommendation(Base):
    """Stores one agent-generated recommendation, with full explainability metadata."""
    __tablename__ = "career_recommendations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    profile_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("student_profiles.id", ondelete="CASCADE")
    )
    career_path_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("career_paths.id"))
    confidence_score: Mapped[float] = mapped_column(Float)  # 0.0 - 1.0
    reasoning: Mapped[str | None] = mapped_column(Text)  # human-readable explanation chain
    generated_by_agent: Mapped[str] = mapped_column(String(100))  # e.g. "career_agent_v1"
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    profile: Mapped["StudentProfile"] = relationship(back_populates="recommendations")
    career_path: Mapped["CareerPath"] = relationship()
