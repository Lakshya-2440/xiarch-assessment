from __future__ import annotations

import asyncio
import os
from datetime import datetime
from urllib.parse import quote

from research_agent.deduper import Deduper
from research_agent.agent_types import AgentRunResult
from research_agent.exporter import Exporter
from research_agent.extractor import Extractor
from research_agent.gatherer import Gatherer
from research_agent.llm_client import OpenRouterLLMClient
from research_agent.memory_store import JsonFileMemoryStore
from research_agent.models import ResearchSummary
from research_agent.source_selector import SourceSelector
from research_agent.synthesizer import Synthesizer


class ResearchAgent:
    def __init__(
        self,
        *,
        max_sources: int = 4,
        parallelism: int = 4,
        memory_path: str | None = None,
        output_dir: str = "reports",
    ):
        self.max_sources = max_sources
        self.parallelism = parallelism
        self.output_dir = output_dir

        self.llm = None
        try:
            self.llm = OpenRouterLLMClient.from_env()
        except RuntimeError:
            # Allow running without LLM key (fallback extraction-only summary).
            self.llm = None

        self.memory_store = (
            JsonFileMemoryStore(memory_path)
            if memory_path
            else JsonFileMemoryStore.default()
        )

        self.source_selector = SourceSelector(llm=self.llm)
        self.gatherer = Gatherer(parallelism=parallelism)
        self.extractor = Extractor()
        self.deduper = Deduper()
        self.synthesizer = Synthesizer(llm=self.llm)
        self.exporter = Exporter(output_dir=output_dir)

    async def run(self, query: str) -> ResearchSummary:
        selected_sources = await self.source_selector.select_sources(
            query=query,
            max_sources=self.max_sources,
        )

        documents = await self.gatherer.fetch_all(selected_sources=selected_sources, query=query)
        extracted = self.extractor.extract_relevant(query=query, documents=documents)

        deduped_findings = self.deduper.deduplicate(query=query, extracted=extracted)
        summary = await self.synthesizer.summarize(
            query=query,
            selected_sources=selected_sources,
            findings=deduped_findings,
        )

        self.exporter.export(summary)
        self.memory_store.append_summary(summary, extra={"selected_sources": [s.id for s in selected_sources]})

        return summary
