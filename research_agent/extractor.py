from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

from research_agent.models import ExtractedFinding, SourceDocument


def _tokenize(query: str) -> list[str]:
    q = query.lower()
    parts = re.findall(r"[a-z0-9]+", q)
    # remove very small tokens
    return [p for p in parts if len(p) >= 3][:12]


@dataclass
class Extractor:
    max_findings_per_doc: int = 6

    def extract_relevant(self, *, query: str, documents: list[SourceDocument]) -> list[ExtractedFinding]:
        tokens = set(_tokenize(query))
        if not tokens:
            tokens = {"information"}

        findings: list[ExtractedFinding] = []

        for doc in documents:
            text = doc.text or ""
            if not text.strip():
                continue

            # Score lines by token overlap.
            lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
            scored: list[tuple[int, str]] = []
            for ln in lines:
                low = ln.lower()
                overlap = sum(1 for t in tokens if t in low)
                if overlap > 0:
                    scored.append((overlap, ln))

            scored.sort(key=lambda x: x[0], reverse=True)

            chosen: list[str] = []
            for _, ln in scored:
                if len(ln) < 20:
                    continue
                if any(ln == c for c in chosen):
                    continue
                chosen.append(ln)
                if len(chosen) >= self.max_findings_per_doc:
                    break

            # Fallback: take first meaningful paragraphs/sentences
            if not chosen:
                chunks = "\n".join(lines[:1200])
                sentences = re.split(r"(?<=[.!?])\s+", chunks)
                for s in sentences:
                    s = s.strip()
                    if len(s) >= 80:
                        chosen.append(s)
                    if len(chosen) >= self.max_findings_per_doc:
                        break

            for c in chosen:
                findings.append(
                    ExtractedFinding(
                        source_url=doc.url,
                        title=doc.title,
                        finding=c,
                    )
                )

        return findings
