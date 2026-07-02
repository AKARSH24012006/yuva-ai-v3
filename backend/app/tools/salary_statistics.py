"""
Salary statistics tool — queries the `career_paths` table
(`avg_salary_inr`, `growth_outlook`, populated only as placeholder NULLs so
far in this dataset; the tool's job is the contract and the real DB query,
not the dataset itself — seeding real salary data is content work, tracked
separately from the architecture).
"""
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.profile import CareerPath
from app.tools.base import BaseTool


class SalaryStatsInput(BaseModel):
    career_title_contains: str = Field(min_length=1, max_length=200)


class SalaryStatsOutput(BaseModel):
    found: bool
    career_title: str | None = None
    avg_salary_inr: float | None = None
    growth_outlook: str | None = None


class SalaryStatsTool(BaseTool[SalaryStatsInput, SalaryStatsOutput]):
    name = "salary_statistics"
    timeout_seconds = 3.0

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def run(self, input_data: SalaryStatsInput) -> SalaryStatsOutput:
        result = await self.db.execute(
            select(CareerPath).where(CareerPath.title.ilike(f"%{input_data.career_title_contains}%")).limit(1)
        )
        path = result.scalar_one_or_none()
        if path is None:
            return SalaryStatsOutput(found=False)

        return SalaryStatsOutput(
            found=True,
            career_title=path.title,
            avg_salary_inr=path.avg_salary_inr,
            growth_outlook=path.growth_outlook,
        )
