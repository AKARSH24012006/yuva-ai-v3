"""
Regression tests for two real bugs found in app/services/llm_client.py:

1. The `openai`/`anthropic` SDK packages were imported but never declared
   in requirements.txt — a clean install would crash the moment either
   provider's code path actually executed.
2. The actual provider API call had no error handling — any failure
   (auth, network, rate limit) would crash the whole request with a 500
   instead of gracefully degrading to the heuristic fallback.

Test note: app/services/llm_client.py does `from app.core.config import
settings`, which binds the name `settings` directly into llm_client's own
module namespace at import time. Patching `app.core.config.settings`
(reassigning the attribute on that module) does NOT affect llm_client's
already-bound local name — these tests patch `app.services.llm_client.settings`
directly instead, which is what `LLMClient` actually reads.
"""
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.core.config import Settings


@pytest.mark.asyncio
async def test_is_configured_true_when_openai_provider_and_key_set():
    import app.services.llm_client as llm_client_module

    test_settings = Settings(DEFAULT_LLM_PROVIDER="openai", OPENAI_API_KEY="sk-test-key")
    with patch.object(llm_client_module, "settings", test_settings):
        client = llm_client_module.LLMClient()
        assert client.provider == "openai"
        assert client.is_configured is True


@pytest.mark.asyncio
async def test_is_configured_false_when_provider_is_none():
    import app.services.llm_client as llm_client_module

    test_settings = Settings(DEFAULT_LLM_PROVIDER="none")
    with patch.object(llm_client_module, "settings", test_settings):
        client = llm_client_module.LLMClient()
        assert client.is_configured is False


@pytest.mark.asyncio
async def test_is_configured_false_when_openai_selected_but_no_key():
    import app.services.llm_client as llm_client_module

    test_settings = Settings(DEFAULT_LLM_PROVIDER="openai", OPENAI_API_KEY=None)
    with patch.object(llm_client_module, "settings", test_settings):
        client = llm_client_module.LLMClient()
        assert client.is_configured is False


@pytest.mark.asyncio
async def test_complete_returns_none_when_not_configured():
    import app.services.llm_client as llm_client_module

    test_settings = Settings(DEFAULT_LLM_PROVIDER="none")
    with patch.object(llm_client_module, "settings", test_settings):
        client = llm_client_module.LLMClient()
        result = await client.complete("system", "user")
        assert result is None


@pytest.mark.asyncio
async def test_complete_succeeds_with_mocked_openai_response():
    """Proves the success path end-to-end: a real (mocked) OpenAI response
    is correctly parsed and returned as plain text."""
    import app.services.llm_client as llm_client_module

    test_settings = Settings(DEFAULT_LLM_PROVIDER="openai", OPENAI_API_KEY="sk-test-key")

    fake_response = MagicMock()
    fake_response.choices = [MagicMock()]
    fake_response.choices[0].message.content = "AI/ML Engineer is a strong match for your profile."

    with patch.object(llm_client_module, "settings", test_settings):
        client = llm_client_module.LLMClient()
        with patch("openai.AsyncOpenAI") as MockClient:
            MockClient.return_value.chat.completions.create = AsyncMock(return_value=fake_response)
            result = await client.complete("system prompt", "user prompt")

    assert result == "AI/ML Engineer is a strong match for your profile."


@pytest.mark.asyncio
async def test_complete_degrades_to_none_on_provider_failure_not_raise():
    """The exact regression this fix addresses: a failed API call (auth
    error, network error, anything) must return None, never raise — so
    callers (agents) fall through to their heuristic fallback instead of
    the request crashing with a 500."""
    import app.services.llm_client as llm_client_module

    test_settings = Settings(DEFAULT_LLM_PROVIDER="openai", OPENAI_API_KEY="sk-test-key")

    with patch.object(llm_client_module, "settings", test_settings):
        client = llm_client_module.LLMClient()
        with patch("openai.AsyncOpenAI") as MockClient:
            MockClient.return_value.chat.completions.create = AsyncMock(
                side_effect=RuntimeError("simulated API failure")
            )
            result = await client.complete("system prompt", "user prompt")  # must not raise

    assert result is None


@pytest.mark.asyncio
async def test_complete_degrades_to_none_on_missing_sdk_package():
    """If the SDK package were ever missing again (the original bug),
    complete() must still degrade gracefully rather than crash with an
    unhandled ImportError."""
    import app.services.llm_client as llm_client_module

    test_settings = Settings(DEFAULT_LLM_PROVIDER="openai", OPENAI_API_KEY="sk-test-key")

    with patch.object(llm_client_module, "settings", test_settings):
        client = llm_client_module.LLMClient()
        with patch.object(client, "_complete_openai", side_effect=ImportError("no module named 'openai'")):
            result = await client.complete("system prompt", "user prompt")

    assert result is None


@pytest.mark.asyncio
async def test_career_agent_uses_llm_path_when_configured_and_mocked():
    """End-to-end: CareerAgent.handle() actually uses the LLM-generated
    reply (not the heuristic) when the provider is configured and the
    underlying API call succeeds."""
    import app.services.llm_client as llm_client_module
    from app.agents.base import AgentContext
    from app.agents.career_agent import CareerAgent

    test_settings = Settings(DEFAULT_LLM_PROVIDER="openai", OPENAI_API_KEY="sk-test-key")

    fake_response = MagicMock()
    fake_response.choices = [MagicMock()]
    fake_response.choices[0].message.content = "Pursue AI/ML Engineering given your stated interests."

    with patch.object(llm_client_module, "settings", test_settings):
        fresh_client = llm_client_module.LLMClient()
        with patch("app.agents.career_agent.llm_client", fresh_client):
            with patch("openai.AsyncOpenAI") as MockClient:
                MockClient.return_value.chat.completions.create = AsyncMock(return_value=fake_response)

                ctx = AgentContext(
                    user_message="What career should I pursue?",
                    student_profile={"interests": ["python", "machine learning"]},
                )
                result = await CareerAgent().handle(ctx)

    assert result.reply == "Pursue AI/ML Engineering given your stated interests."
    assert result.confidence == 0.75
    assert "LLM reasoning" in result.reasoning
    assert "heuristic" not in result.reasoning.lower()


@pytest.mark.asyncio
async def test_career_agent_falls_back_to_heuristic_when_llm_fails():
    """End-to-end of requirement #6: if the configured LLM provider's call
    fails, CareerAgent must still return a usable (heuristic) answer, not
    propagate the failure."""
    import app.services.llm_client as llm_client_module
    from app.agents.base import AgentContext
    from app.agents.career_agent import CareerAgent

    test_settings = Settings(DEFAULT_LLM_PROVIDER="openai", OPENAI_API_KEY="sk-test-key")

    with patch.object(llm_client_module, "settings", test_settings):
        fresh_client = llm_client_module.LLMClient()
        with patch("app.agents.career_agent.llm_client", fresh_client):
            with patch("openai.AsyncOpenAI") as MockClient:
                MockClient.return_value.chat.completions.create = AsyncMock(
                    side_effect=RuntimeError("simulated outage")
                )

                ctx = AgentContext(
                    user_message="I love python and machine learning, what career should I pursue?",
                    student_profile={"interests": ["python", "machine learning"]},
                )
                result = await CareerAgent().handle(ctx)  # must not raise

    assert result.reply  # got a real answer despite the LLM outage
    assert "heuristic" in result.reasoning.lower()
