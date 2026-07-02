"""
Single LLM access point. Agents never import OpenAI/Anthropic SDKs directly —
they call `llm_client.complete(...)`. This is what makes DEFAULT_LLM_PROVIDER
swappable via one env var, and what lets the whole system run with zero keys
configured (falls back to None, callers handle it with heuristics).

Hardened version: reads settings fresh on every call (not cached at
construction time), wraps the actual provider API call in try/except so a
failure degrades to the heuristic fallback rather than crashing the
request, and logs every decision point (skipped/called/succeeded/failed)
so "is it actually calling the LLM" is answerable from logs instead of
guesswork.
"""
import structlog

from app.core.config import settings

logger = structlog.get_logger("yuva.llm_client")


class LLMClient:
    @property
    def provider(self) -> str:
        # Read fresh from `settings` on every access rather than caching in
        # __init__ — this module's `llm_client` singleton is constructed
        # once at import time, and caching the provider there risks reading
        # a stale value in any scenario where settings are constructed or
        # reloaded after this module first imports (e.g. certain test
        # fixtures, reload setups). Reading fresh removes that whole class
        # of "I set the env var but it's not picking up" confusion.
        return settings.DEFAULT_LLM_PROVIDER

    @property
    def is_configured(self) -> bool:
        if self.provider == "openai":
            return bool(settings.OPENAI_API_KEY)
        if self.provider == "anthropic":
            return bool(settings.ANTHROPIC_API_KEY)
        return False

    async def complete(self, system_prompt: str, user_prompt: str, temperature: float = 0.3) -> str | None:
        """Returns None if no provider is configured, OR if the configured
        provider's API call fails for any reason (auth error, network
        issue, missing SDK package, rate limit, etc.) — callers MUST handle
        this by falling back to a heuristic/rule-based response. A failure
        is logged, never silently swallowed, but also never raised: an LLM
        outage should degrade the answer quality for one request, not
        crash it."""
        provider = self.provider

        if not self.is_configured:
            logger.info(
                "llm_client.skipped",
                reason="not_configured",
                provider=provider,
                has_openai_key=bool(settings.OPENAI_API_KEY),
                has_anthropic_key=bool(settings.ANTHROPIC_API_KEY),
            )
            return None

        try:
            if provider == "openai":
                return await self._complete_openai(system_prompt, user_prompt, temperature)
            if provider == "anthropic":
                return await self._complete_anthropic(system_prompt, user_prompt, temperature)
        except Exception as exc:  # noqa: BLE001 — any provider failure must degrade, never crash the request
            logger.warning(
                "llm_client.call_failed",
                provider=provider,
                error_type=type(exc).__name__,
                error=str(exc),
            )
            return None

        logger.info("llm_client.skipped", reason="unrecognized_provider", provider=provider)
        return None

    async def _complete_openai(self, system_prompt: str, user_prompt: str, temperature: float) -> str:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            temperature=temperature,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        logger.info("llm_client.call_succeeded", provider="openai", model="gpt-4o-mini")
        return response.choices[0].message.content

    async def _complete_anthropic(self, system_prompt: str, user_prompt: str, temperature: float) -> str:
        from anthropic import AsyncAnthropic

        client = AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
        response = await client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1000,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        logger.info("llm_client.call_succeeded", provider="anthropic", model="claude-sonnet-4-6")
        return response.content[0].text


llm_client = LLMClient()
