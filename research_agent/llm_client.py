from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential


@dataclass(frozen=True)
class LLMConfig:
    base_url: str
    model: str
    api_key: str


class OpenRouterLLMClient:
    """
    Minimal OpenRouter-compatible chat client.
    """
    def __init__(self, config: LLMConfig):
        self.config = config

    @staticmethod
    def from_env() -> "OpenRouterLLMClient":
        api_key = os.getenv("OPENROUTER_API_KEY") or os.getenv("OPENROUTER_KEY")
        if not api_key:
            raise RuntimeError("Missing OPENROUTER_API_KEY env var")

        base_url = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
        model = os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")

        return OpenRouterLLMClient(
            LLMConfig(base_url=base_url, model=model, api_key=api_key)
        )

    @retry(stop=stop_after_attempt(4), wait=wait_exponential(multiplier=0.5, max=8))
    async def chat(self, *, system: str, user: str, temperature: float = 0.2) -> str:
        headers = {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json",
        }
        payload: dict[str, Any] = {
            "model": self.config.model,
            "temperature": temperature,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }

        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(f"{self.config.base_url}/chat/completions", headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()

        return data["choices"][0]["message"]["content"]
