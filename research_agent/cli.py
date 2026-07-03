from __future__ import annotations

import argparse
import asyncio
import json
import os

from research_agent.agent import ResearchAgent


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Autonomous Research Agent (CLI)")
    p.add_argument("query", help="User query/topic to research")
    p.add_argument(
        "--max-sources",
        type=int,
        default=int(os.getenv("RESEARCH_AGENT_MAX_SOURCES", "4")),
        help="Maximum number of sources to fetch (chosen autonomously when possible).",
    )
    p.add_argument(
        "--parallelism",
        type=int,
        default=int(os.getenv("RESEARCH_AGENT_PARALLELISM", "4")),
        help="How many sources to fetch concurrently.",
    )
    p.add_argument(
        "--output-dir",
        default=os.getenv("RESEARCH_AGENT_REPORTS_DIR", "reports"),
        help="Directory to write the generated report.",
    )
    p.add_argument(
        "--memory",
        default=os.getenv("RESEARCH_AGENT_MEMORY_PATH", ""),
        help="Optional path to memory.json (if empty uses default).",
    )
    return p


async def _run_async(args: argparse.Namespace) -> int:
    memory_path = args.memory.strip() or None
    agent = ResearchAgent(
        max_sources=args.max_sources,
        parallelism=args.parallelism,
        memory_path=memory_path,
        output_dir=args.output_dir,
    )
    summary = await agent.run(args.query)

    payload = {
        "query": summary.query,
        "generated_at": summary.generated_at.isoformat(),
        "key_points": summary.key_points,
        "important_findings": summary.important_findings,
        "actionable_insights": summary.actionable_insights,
        "references": summary.references,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()
    try:
        exit_code = asyncio.run(_run_async(args))
    except KeyboardInterrupt:
        exit_code = 130
    raise SystemExit(exit_code)


if __name__ == "__main__":
    main()
