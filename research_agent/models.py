from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal
from datetime import datetime


Role = Literal["user", "assistant", "system"]


@dataclass(frozen=True)
class SourceCandidate:
    """
    Represents a candidate external source the agent may query.
    """
    id: str
    type: Literal["url", "wikipedia", "github_docs", "general_web"]
    description: str
    query_url_template: str | None = None  # if type=general_web/url
    url: str | None = None  # if type=url/wikipedia


@dataclass(frozen=True)
class SourceDocument:
    source_id: str
    url: str
    fetched_at: datetime
    title: str | None
    text: str


@dataclass(frozen=True)
class ExtractedFinding:
    source_url: str
    title: str | None
    finding: str


@dataclass(frozen=True)
class ResearchSummary:
    query: str
    generated_at: datetime
    key_points: list[str]
    important_findings: list[str]
    actionable_insights: list[str]
    references: list[str]  # URLs
    raw_notes: str | None = None
