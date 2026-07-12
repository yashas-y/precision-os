"""LLM provider abstraction.

Three interchangeable providers behind one interface:

- AnthropicProvider  — Claude (preferred; strongest at grounded medical text)
- OpenAIProvider     — GPT fallback
- MockProvider       — deterministic, key-free

Architecture principle: **agents compute facts deterministically from patient
data; the LLM only turns facts into prose.** That keeps the system honest —
with no API key the mock provider simply returns the structured facts, and
with a key the answers become conversational, but the underlying claims and
citations are identical.
"""
from __future__ import annotations

import asyncio
import logging
from functools import lru_cache

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class LLMProvider:
    name = "base"

    async def complete(self, system: str, prompt: str, max_tokens: int = 1200) -> str:
        raise NotImplementedError


class AnthropicProvider(LLMProvider):
    name = "anthropic"

    def __init__(self, api_key: str, model: str) -> None:
        from anthropic import AsyncAnthropic

        self._client = AsyncAnthropic(api_key=api_key)
        self._model = model

    async def complete(self, system: str, prompt: str, max_tokens: int = 1200) -> str:
        response = await self._client.messages.create(
            model=self._model,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": prompt}],
        )
        return "".join(block.text for block in response.content if block.type == "text")


class OpenAIProvider(LLMProvider):
    """Works with OpenAI itself or ANY OpenAI-compatible endpoint —
    Ollama (free, local), Groq, OpenRouter, Gemini's compat API, vLLM."""

    name = "openai-compatible"

    def __init__(self, api_key: str, model: str, base_url: str | None = None) -> None:
        from openai import AsyncOpenAI

        self._client = AsyncOpenAI(api_key=api_key or "not-needed", base_url=base_url or None)
        self._model = model

    async def complete(self, system: str, prompt: str, max_tokens: int = 1200) -> str:
        response = await self._client.chat.completions.create(
            model=self._model,
            max_tokens=max_tokens,
            messages=[{"role": "system", "content": system},
                      {"role": "user", "content": prompt}],
        )
        return response.choices[0].message.content or ""


class MockProvider(LLMProvider):
    """Key-free provider: passes through the structured evidence unchanged.

    The orchestrator builds prompts whose final section is a pre-composed
    evidence summary; the mock provider returns exactly that section, so the
    product remains fully demoable (and testable) offline.
    """

    name = "mock"
    _MARKER = "=== EVIDENCE SUMMARY ==="

    async def complete(self, system: str, prompt: str, max_tokens: int = 1200) -> str:
        await asyncio.sleep(0)  # keep the interface honest
        if self._MARKER in prompt:
            return prompt.split(self._MARKER, 1)[1].strip()
        return ("I've reviewed the available records. Configure an ANTHROPIC_API_KEY "
                "to enable conversational synthesis; structured findings are shown below.")


@lru_cache
def get_llm() -> LLMProvider:
    settings = get_settings()
    if settings.anthropic_api_key:
        logger.info("LLM provider: Anthropic (%s)", settings.anthropic_model)
        return AnthropicProvider(settings.anthropic_api_key, settings.anthropic_model)
    if settings.openai_api_key or settings.openai_base_url:
        logger.info("LLM provider: OpenAI-compatible (%s @ %s)",
                    settings.openai_model, settings.openai_base_url or "api.openai.com")
        return OpenAIProvider(settings.openai_api_key, settings.openai_model,
                              settings.openai_base_url)
    logger.warning("No AI provider configured — using deterministic mock provider")
    return MockProvider()
