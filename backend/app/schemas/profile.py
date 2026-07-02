import uuid

from pydantic import BaseModel, ConfigDict, Field


class StudentProfileUpdate(BaseModel):
    education_level: str | None = None
    institution: str | None = None
    cgpa: float | None = Field(default=None, ge=0, le=10)
    interests: list[str] | None = None
    target_domains: list[str] | None = None
    bio: str | None = None


class StudentProfileOut(BaseModel):
    id: uuid.UUID
    education_level: str | None
    institution: str | None
    cgpa: float | None
    interests: list[str] | None
    target_domains: list[str] | None
    bio: str | None

    model_config = ConfigDict(from_attributes=True)


class RecommendationOut(BaseModel):
    id: uuid.UUID
    career_path_id: uuid.UUID
    confidence_score: float
    reasoning: str | None
    generated_by_agent: str

    model_config = ConfigDict(from_attributes=True)


class AgentChatRequest(BaseModel):
    session_id: uuid.UUID | None = None
    message: str = Field(min_length=1, max_length=4000)
    agent: str = "career_agent"


class AgentChatResponse(BaseModel):
    session_id: uuid.UUID
    agent: str
    reply: str
    confidence: float | None = None
    sources: list[dict] = Field(default_factory=list)


class PipelineStageOut(BaseModel):
    agent: str
    reply: str
    confidence: float
    sources: list[dict] = Field(default_factory=list)


class PipelineChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class PipelineChatResponse(BaseModel):
    final_reply: str
    final_confidence: float
    conflicts_detected: list[str]
    stages: list[PipelineStageOut]
