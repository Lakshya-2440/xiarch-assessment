from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime
from typing import Iterable
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup

from research_agent.models import SourceCandidate, SourceDocument


@dataclass
class Gatherer:
    parallelism: int = 4

    async def fetch_all(self, *, selected_sources: list[SourceCandidate], query: str) -> list[SourceDocument]:
        sem = asyncio.Semaphore(self.parallelism)
        async with httpx.AsyncClient(timeout=30, headers={"User-Agent": "Mozilla/5.0"}) as client:
            tasks = [self._fetch_one(sem, client, src) for src in selected_sources]
            docs = await asyncio.gather(*tasks, return_exceptions=True)

        result: list[SourceDocument] = []
        for d in docs:
            if isinstance(d, Exception) or d is None:
                continue
            result.append(d)
        return result

    async def _fetch_one(self, sem: asyncio.Semaphore, client: httpx.AsyncClient, src: SourceCandidate) -> SourceDocument | None:
        if not src.url:
            return None

        async with sem:
            resp = await client.get(src.url, follow_redirects=True)
            resp.raise_for_status()
            html = resp.text

        soup = BeautifulSoup(html, "lxml")
        title = (soup.title.get_text(strip=True) if soup.title else None)

        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()

        text = soup.get_text(separator="\n", strip=True)
        # Rough cap to keep the LLM context manageable
        text = "\n".join(text.splitlines()[: 4000])

        parsed = urlparse(src.url)
        if not parsed.scheme or not parsed.netloc:
            # Not a real URL; ignore
            return None

        return SourceDocument(
            source_id=src.id,
            url=src.url,
            fetched_at=datetime.utcnow(),
            title=title,
            text=text,
        )
