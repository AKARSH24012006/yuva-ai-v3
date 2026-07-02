"""
Skill database tool — queries the `skills` table (Phase 1's normalized
skill catalog, previously only joined via StudentSkill, never queried
directly by anything). Real DB I/O, real timeout/retry behavior to verify.
"""
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.profile import Skill
from app.tools.base import BaseTool


class SkillLookupInput(BaseModel):
    name_contains: str = Field(min_length=1, max_length=100)
    category: str | None = None


class SkillMatch(BaseModel):
    name: str
    category: str | None


class SkillLookupOutput(BaseModel):
    matches: list[SkillMatch]


class SkillDatabaseTool(BaseTool[SkillLookupInput, SkillLookupOutput]):
    name = "skill_database_lookup"
    timeout_seconds = 3.0

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def run(self, input_data: SkillLookupInput) -> SkillLookupOutput:
        query = select(Skill).where(Skill.name.ilike(f"%{input_data.name_contains}%"))
        if input_data.category:
            query = query.where(Skill.category == input_data.category)

        result = await self.db.execute(query.limit(20))
        skills = result.scalars().all()
        return SkillLookupOutput(matches=[SkillMatch(name=s.name, category=s.category) for s in skills])
