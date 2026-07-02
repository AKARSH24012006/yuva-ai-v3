import asyncio
import uuid

import pytest
from pydantic import BaseModel

from app.tools.base import BaseTool
from app.tools.salary_statistics import SalaryStatsInput, SalaryStatsTool
from app.tools.scholarship_search import ScholarshipSearchInput, ScholarshipSearchTool
from app.tools.skill_database import SkillDatabaseTool, SkillLookupInput
from app.ml.rag.ingest import ingest
from app.models.profile import CareerPath, Skill


class _DummyIn(BaseModel):
    x: int


class _DummyOut(BaseModel):
    y: int


@pytest.fixture(autouse=True)
async def seeded_knowledge_base():
    await ingest()


# --- Framework mechanics ---

@pytest.mark.asyncio
async def test_tool_succeeds_on_first_try():
    class AlwaysSucceeds(BaseTool[_DummyIn, _DummyOut]):
        name = "always_succeeds"

        async def run(self, input_data: _DummyIn) -> _DummyOut:
            return _DummyOut(y=input_data.x + 1)

    result = await AlwaysSucceeds().execute(_DummyIn(x=1))
    assert result.success is True
    assert result.data.y == 2
    assert result.attempts == 1


@pytest.mark.asyncio
async def test_tool_times_out_and_reports_failure():
    class AlwaysTimesOut(BaseTool[_DummyIn, _DummyOut]):
        name = "always_times_out"
        timeout_seconds = 0.1
        max_retries = 1
        retry_backoff_seconds = 0.05

        async def run(self, input_data: _DummyIn) -> _DummyOut:
            await asyncio.sleep(5)
            return _DummyOut(y=input_data.x)

    result = await AlwaysTimesOut().execute(_DummyIn(x=1))
    assert result.success is False
    assert result.data is None
    assert "timed out" in result.error
    assert result.attempts == 2  # initial + 1 retry


@pytest.mark.asyncio
async def test_tool_retries_transient_failure_then_succeeds():
    class FailsOnceThenSucceeds(BaseTool[_DummyIn, _DummyOut]):
        name = "fails_once"
        max_retries = 2
        retry_backoff_seconds = 0.01
        calls = 0

        async def run(self, input_data: _DummyIn) -> _DummyOut:
            self.calls += 1
            if self.calls == 1:
                raise ValueError("transient")
            return _DummyOut(y=input_data.x)

    result = await FailsOnceThenSucceeds().execute(_DummyIn(x=7))
    assert result.success is True
    assert result.data.y == 7
    assert result.attempts == 2


@pytest.mark.asyncio
async def test_tool_input_validation_rejects_bad_input():
    with pytest.raises(Exception):  # Pydantic ValidationError
        ScholarshipSearchInput(query="")  # min_length=1 violated


# --- Real tools ---

@pytest.mark.asyncio
async def test_scholarship_search_tool_returns_real_matches():
    result = await ScholarshipSearchTool().execute(ScholarshipSearchInput(query="scholarship for students"))
    assert result.success is True
    assert len(result.data.matches) > 0


@pytest.mark.asyncio
async def test_skill_database_tool_finds_seeded_skill(db_session):
    unique_name = f"TestPythonSkill_{uuid.uuid4().hex[:8]}"
    db_session.add(Skill(name=unique_name, category="programming"))
    await db_session.commit()

    result = await SkillDatabaseTool(db_session).execute(SkillLookupInput(name_contains=unique_name))
    assert result.success is True
    assert any(m.name == unique_name for m in result.data.matches)


@pytest.mark.asyncio
async def test_salary_stats_tool_not_found_is_still_success(db_session):
    result = await SalaryStatsTool(db_session).execute(
        SalaryStatsInput(career_title_contains="Definitely Not A Real Career XYZ")
    )
    assert result.success is True  # not-found is a valid result, not a tool failure
    assert result.data.found is False


@pytest.mark.asyncio
async def test_salary_stats_tool_finds_seeded_career(db_session):
    unique_title = f"TestUniqueCareerTitle_{uuid.uuid4().hex[:8]}"
    db_session.add(CareerPath(title=unique_title, avg_salary_inr=999000, growth_outlook="high"))
    await db_session.commit()

    result = await SalaryStatsTool(db_session).execute(SalaryStatsInput(career_title_contains=unique_title))
    assert result.data.found is True
    assert result.data.avg_salary_inr == 999000
