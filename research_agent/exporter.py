from __future__ import annotations

import os
import re
from dataclasses import asdict
from datetime import datetime

from research_agent.models import ResearchSummary


class Exporter:
    def __init__(self, output_dir: str = "reports"):
        self.output_dir = output_dir

    def export(self, summary: ResearchSummary) -> str:
        os.makedirs(self.output_dir, exist_ok=True)

        ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", summary.query.strip())[:60] or "report"

        md_path = os.path.join(self.output_dir, f"{ts}_{slug}.md")
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(self._to_markdown(summary))

        # Best-effort PDF export (optional, no extra deps required).
        # If markdown2/weasyprint are installed later, this can be extended.
        return md_path

    def _to_markdown(self, summary: ResearchSummary) -> str:
        lines: list[str] = []
        lines.append(f"# Research Summary\n")
        lines.append(f"**Query:** {summary.query}\n")
        lines.append(f"**Generated at (UTC):** {summary.generated_at.isoformat()}Z\n")

        lines.append("\n## Key Points\n")
        if summary.key_points:
            for kp in summary.key_points:
                lines.append(f"- {kp}")
        else:
            lines.append("_No key points generated._")

        lines.append("\n## Important Findings\n")
        if summary.important_findings:
            for gf in summary.important_findings:
                lines.append(f"- {gf}")
        else:
            lines.append("_No important findings generated._")

        lines.append("\n## Actionable Insights\n")
        if summary.actionable_insights:
            for ai in summary.actionable_insights:
                lines.append(f"- {ai}")
        else:
            lines.append("_No actionable insights generated._")

        lines.append("\n## References / Sources\n")
        if summary.references:
            for ref in summary.references:
                lines.append(f"- {ref}")
        else:
            lines.append("_No references generated._")

        return "\n".join(lines) + "\n"
