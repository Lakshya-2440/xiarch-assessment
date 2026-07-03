from __future__ import annotations

import json
import os
from dataclasses import asdict
from datetime import datetime
from typing import Any

from research_agent.models import ResearchSummary


class JsonFileMemoryStore:
    def __init__(self, path: str):
        self.path = path

    @staticmethod
    def default() -> "JsonFileMemoryStore":
        base_dir = os.getenv("RESEARCH_AGENT_DATA_DIR", "data")
        os.makedirs(base_dir, exist_ok=True)
        return JsonFileMemoryStore(os.path.join(base_dir, "memory.json"))

    def load_all(self) -> list[dict[str, Any]]:
        if not os.path.exists(self.path):
            return []
        with open(self.path, "r", encoding="utf-8") as f:
            return json.load(f)

    def append_summary(self, summary: ResearchSummary, extra: dict[str, Any] | None = None) -> None:
        items = self.load_all()
        record: dict[str, Any] = {
            "type": "ResearchSummary",
            "timestamp": summary.generated_at.isoformat(),
            "query": summary.query,
            "key_points": summary.key_points,
            "important_findings": summary.important_findings,
            "actionable_insights": summary.actionable_insights,
            "references": summary.references,
            "raw_notes": summary.raw_notes,
        }
        if extra:
            record["extra"] = extra

        items.append(record)
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(items, f, ensure_ascii=False, indent=2)
