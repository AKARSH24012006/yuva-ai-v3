"""
Scholarship search tool — queries the RAG knowledge base's 'scholarship'
category. This is the same retrieval underneath as agents already use, but
exposed as a typed tool with an explicit schema, because "search for
scholarships" is the kind of operation a planner or a different agent might
want to call directly without going through a full agent turn.
"""
from pydantic import BaseModel, Field

from app.ml.rag.hybrid_search import hybrid_search
from app.tools.base import BaseTool


class ScholarshipSearchInput(BaseModel):
    query: str = Field(min_length=1, max_length=500)
    max_results: int = Field(default=3, ge=1, le=10)


class ScholarshipMatch(BaseModel):
    title: str
    summary: str
    source_url: str | None
    relevance: float


class ScholarshipSearchOutput(BaseModel):
    matches: list[ScholarshipMatch]


class ScholarshipSearchTool(BaseTool[ScholarshipSearchInput, ScholarshipSearchOutput]):
    name = "scholarship_search"
    timeout_seconds = 3.0

    async def run(self, input_data: ScholarshipSearchInput) -> ScholarshipSearchOutput:
        results = hybrid_search(input_data.query, category="scholarship", n_results=input_data.max_results)
        return ScholarshipSearchOutput(
            matches=[
                ScholarshipMatch(
                    title=r.metadata["title"],
                    summary=r.document[:300],
                    source_url=r.metadata.get("source_url") or None,
                    relevance=r.rerank_score if r.rerank_score is not None else r.combined_score,
                )
                for r in results
            ]
        )
