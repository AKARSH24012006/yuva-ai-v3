"""
Tool-calling framework. A "tool" here is a typed, validated, retryable unit
of work an agent can invoke that isn't itself an LLM call — DB lookups,
RAG queries reframed as structured lookups, computed statistics. Every tool:

- Declares Pydantic input/output schemas (validation is automatic via
  Pydantic, not hand-rolled per tool).
- Runs through `execute()`, which enforces a timeout and retries transient
  failures with backoff — individual tools never implement their own
  retry/timeout loop.
- Returns a `ToolResult` that distinguishes success/failure explicitly
  rather than raising for expected failure modes (e.g. "no results found"
  is success with empty data, not an exception).
"""
import asyncio
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Generic, TypeVar

from pydantic import BaseModel

logger = logging.getLogger("yuva.tools")

InputSchema = TypeVar("InputSchema", bound=BaseModel)
OutputSchema = TypeVar("OutputSchema", bound=BaseModel)


@dataclass
class ToolResult(Generic[OutputSchema]):
    success: bool
    data: OutputSchema | None
    error: str | None = None
    attempts: int = 1


class BaseTool(ABC, Generic[InputSchema, OutputSchema]):
    name: str
    timeout_seconds: float = 5.0
    max_retries: int = 2
    retry_backoff_seconds: float = 0.5

    @abstractmethod
    async def run(self, input_data: InputSchema) -> OutputSchema:
        """The actual tool logic. Raise on failure — execute() handles
        catching, retrying, and converting to a ToolResult."""
        raise NotImplementedError

    async def execute(self, input_data: InputSchema) -> ToolResult[OutputSchema]:
        last_error: str | None = None

        for attempt in range(1, self.max_retries + 2):  # +1 for the initial try
            try:
                result = await asyncio.wait_for(self.run(input_data), timeout=self.timeout_seconds)
                return ToolResult(success=True, data=result, attempts=attempt)
            except asyncio.TimeoutError:
                last_error = f"Tool '{self.name}' timed out after {self.timeout_seconds}s"
                logger.warning(last_error, extra={"tool": self.name, "attempt": attempt})
            except Exception as e:  # noqa: BLE001 — tools must never crash the agent calling them
                last_error = f"Tool '{self.name}' failed: {e}"
                logger.warning(last_error, extra={"tool": self.name, "attempt": attempt})

            if attempt <= self.max_retries:
                await asyncio.sleep(self.retry_backoff_seconds * attempt)  # linear backoff

        return ToolResult(success=False, data=None, error=last_error, attempts=self.max_retries + 1)
