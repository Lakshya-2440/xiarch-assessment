from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

from research_agent.models import ExtractedFinding


def _normalize(s: str) -> str:
    s = s.lower()
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _tokens(s: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]{3,}", s.lower()))


@dataclass
class Deduper:
    similarity_threshold: float = 0.82
    min_len: int = 60

    def deduplicate(self, *, query: str, extracted: list[ExtractedFinding]) -> list[ExtractedFinding]:
        seen: list[tuple[set[str], ExtractedFinding]] = []
        out: list[ExtractedFinding] = []

        for item in extracted:
            if not item.finding or len(item.finding.strip()) < self.min_len:
                continue

            t = _tokens(item.finding)
            if not t:
                continue

            duplicated = False
            for prev_tokens, prev_item in seen:
                if not prev_tokens:
                    continue
                # Jaccard similarity
                inter = len(t & prev_tokens)
                union = len(t | prev_tokens)
                sim = inter / union if union else 0.0
                if sim >= self.similarity_threshold:
                    duplicated = True
                    break

            if duplicated:
                continue

            seen.append((t, item))
            out.append(item)

        return out
