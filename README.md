# Autonomous Research Agent (OpenRouter + CLI)

## What it does
A CLI agent that:
- Accepts a user query
- Autonomously selects sources (best-effort) using an LLM
- Fetches pages in parallel
- Extracts relevant snippets
- Deduplicates similar snippets
- Synthesizes a structured summary (Key points, Important findings, Actionable insights, References)
- Saves:
  - `reports/<timestamp>_<slug>.md`
  - persistent history: `data/memory.json` (or custom path)

## Setup

### 0) Clone the repository
```bash
git clone https://github.com/Lakshya-2440/xiarch-assessment.git
cd xiarch-assessment
```

### 1) Install dependencies
```bash
pip install -r requirements.txt
```

### 2) Set environment variables
You must provide an OpenRouter API key:

```bash
export OPENROUTER_API_KEY="your_openrouter_api_key"
# optional:
# export OPENROUTER_MODEL="openai/gpt-4o-mini"
# export OPENROUTER_BASE_URL="https://openrouter.ai/api/v1"
```

## Run

### Basic
```bash
python -m research_agent.cli "advancements in self-driving cars in 2024"
```

### Customize
```bash
python -m research_agent.cli "your topic" \
  --max-sources 4 \
  --parallelism 4 \
  --output-dir reports \
  --memory data/memory.json
```

## Output
- Prints a JSON payload to stdout
- Writes a Markdown report to `reports/`
- Appends the query summary to `data/memory.json`

## Notes / limitations
- “Source selection” is best-effort and may include less relevant links depending on the query.
- “General web” search is not implemented via a search API; current fetching is best-effort using direct URLs (e.g., Wikipedia).
- PDF export is not implemented (best-effort Markdown output is always generated).
