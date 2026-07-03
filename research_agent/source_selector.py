from __future__ import annotations

import json
from dataclasses import dataclass
import re
from typing import Any

from research_agent.llm_client import OpenRouterLLMClient
from research_agent.models import SourceCandidate


def _slugify_wikipedia_title(query: str) -> str:
    # Very lightweight: convert to something wikipedia might accept.
    # (Agent can refine via LLM when needed.)
    q = re.sub(r"\s+", " ", query.strip())
    return q.replace(" ", "_")


@dataclass
class SourceSelector:
    llm: OpenRouterLLMClient

    async def select_sources(self, *, query: str, max_sources: int) -> list[SourceCandidate]:
        # Baseline candidates that work without any third-party search APIs.
        wikipedia_title = _slugify_wikipedia_title(query)
        candidates: list[SourceCandidate] = [
            SourceCandidate(
                id="wikipedia_primary",
                type="wikipedia",
                description="Wikipedia overview page (best-effort title match).",
                url=f"https://en.wikipedia.org/wiki/{wikipedia_title}",
            )
        ]

        # If no LLM is configured, return baseline only.
        if self.llm is None:
            return candidates[:max_sources]

        # Optional LLM-guided expansion (best-effort).
        # The goal is to "autonomously select" additional sources when possible.
        system = (
            f"You are an autonomous research agent. "
            f"Given a user query, propose up to {max_sources} source URLs to fetch. "
            "Prefer authoritative documentation and overview pages. "
            "Respond ONLY with valid JSON in this schema:\n"
            "{\n"
            '  "sources": [\n'
            "    {\n"
            '      "id": string,\n'
            '      "type": "url" | "wikipedia" | "github_docs" | "general_web",\n'
            '      "description": string,\n'
            '      "url": string\n'
            "    }\n"
            "  ]\n"
            "}\n"
            "Do not include duplicates; keep urls absolute."
        )

        user = (
            f"User query: {query}\n\n"
            "If you are uncertain, return an empty 'sources' list."
        )

        try:
            content = await self.llm.chat(system=system, user=user, temperature=0.2)
            data = json.loads(content)
            for i, s in enumerate(data.get("sources", [])[: max_sources - len(candidates)]):
                stype = s.get("type")
                url = s.get("url")
                sid = s.get("id") or f"llm_{i}"
                desc = s.get("description") or "LLM-selected source"
                if not stype or not url:
                    continue
                if stype not in ("url", "wikipedia", "github_docs", "general_web"):
                    continue

                # Convert github_docs/general_web to plain url for fetching.
                candidates.append(
                    SourceCandidate(
                        id=sid,
                        type=stype,  # fetcher treats all as url-like except wikipedia
                        description=desc,
                        url=url,
                    )
                )
        except Exception:
            # Fail open with baseline Wikipedia.
            pass

        # Enforce max and uniqueness by URL.
        uniq: dict[str, SourceCandidate] = {}
        for c in candidates:
            if not c.url:
                continue
            uniq[c.url] = c
        result = list(uniq.values())[:max_sources]
        return result
