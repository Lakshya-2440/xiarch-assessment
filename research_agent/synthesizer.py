from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Iterable

from research_agent.llm_client import OpenRouterLLMClient
from research_agent.models import ExtractedFinding, ResearchSummary, SourceCandidate


@dataclass
class Synthesizer:
    llm: OpenRouterLLMClient | None
    max_findings_for_context: int = 28

    async def summarize(
        self,
        *,
        query: str,
        selected_sources: list[SourceCandidate],
        findings: list[ExtractedFinding],
    ) -> ResearchSummary:
        # Trim context for token safety.
        findings_ctx = findings[: self.max_findings_for_context]

        # If LLM is not configured, do a best-effort heuristic summary.
        if self.llm is None:
            references = []
            for f in findings_ctx:
                if f.source_url and f.source_url not in references:
                    references.append(f.source_url)
                if len(references) >= 10:
                    break

            top = [f.finding for f in findings_ctx if f.finding][:10]
            key_points = []
            important_findings = []
            actionable_insights = []

            for i, t in enumerate(top):
                if i < 3:
                    key_points.append(t)
                important_findings.append(t)
                # crude actionable insight: prepend
                if i < 2:
                    actionable_insights.append(f"Based on the extracted snippet: {t}")

            return ResearchSummary(
                query=query,
                generated_at=datetime.utcnow(),
                key_points=key_points[:8],
                important_findings=important_findings[:10],
                actionable_insights=actionable_insights[:8],
                references=references[:12],
            )

        sources_list = [
            {"id": s.id, "type": s.type, "url": s.url, "description": s.description}
            for s in selected_sources
        ]

        findings_text = []
        for f in findings_ctx:
            title = f.title or ""
            findings_text.append(
                f"- Source: {f.source_url}\n  Title: {title}\n  Finding: {f.finding}\n"
            )
        findings_blob = "\n".join(findings_text)

        system = (
            "You are an autonomous research synthesizer. "
            "Create a structured research summary from extracted web/document snippets. "
            "Requirements: remove duplicates conceptually, ignore irrelevant snippets, "
            "and write grounded statements that reflect the snippets provided. "
            "Return ONLY valid JSON matching the given schema."
        )

        schema = {
            "key_points": ["string"],
            "important_findings": ["string"],
            "actionable_insights": ["string"],
            "references": ["string"],
        }

        user = (
            f"User query: {query}\n\n"
            f"Selected sources:\n{json.dumps(sources_list, ensure_ascii=False, indent=2)}\n\n"
            f"Extracted findings:\n{findings_blob}\n\n"
            "Now produce the summary JSON."
        )

        # Instruct output schema explicitly.
        system += f"\nSchema (JSON only): {json.dumps(schema)}"

        content = await self.llm.chat(system=system, user=user, temperature=0.2)

        # Robust JSON parsing: try direct, else extract first {...}
        summary_json = None
        try:
            summary_json = json.loads(content)
        except Exception:
            m = re.search(r"\{[\s\S]*\}", content)
            if m:
                summary_json = json.loads(m.group(0))
            else:
                summary_json = {}

        key_points = summary_json.get("key_points") or []
        important_findings = summary_json.get("important_findings") or []
        actionable_insights = summary_json.get("actionable_insights") or []
        references = summary_json.get("references") or []

        # Enforce types/lengths
        key_points = [str(x) for x in key_points][:8]
        important_findings = [str(x) for x in important_findings][:10]
        actionable_insights = [str(x) for x in actionable_insights][:8]
        references = [str(x) for x in references if isinstance(x, str)][:12]

        return ResearchSummary(
            query=query,
            generated_at=datetime.utcnow(),
            key_points=key_points,
            important_findings=important_findings,
            actionable_insights=actionable_insights,
            references=references,
        )
