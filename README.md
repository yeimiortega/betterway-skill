# BetterWay Candidate Evaluation Skill

An agentic skill that evaluates candidate profiles against job descriptions, produces a prioritized recruiter report, and publishes it to Notion.

## Quick Start

```bash
# 1. Install dependencies
pip install anthropic pdfminer.six requests

# 2. Set credentials
export ANTHROPIC_API_KEY=sk-ant-...
export NOTION_API_KEY=secret_...
export NOTION_PARENT_PAGE_ID=<your-notion-page-id>

# 3. Evaluate candidates
python src/evaluate_candidates.py \
  --jobs-dir       sample-pack/jobs/ \
  --candidates-dir sample-pack/candidates/ \
  --output         report.json

# 4. Publish to Notion
python src/publish_to_notion.py --report report.json
```

## Documentation

- **[agent.md](agent.md)** — Full instructions to run the skill
- **[docs/notion-mcp-setup.md](docs/notion-mcp-setup.md)** — Notion MCP configuration guide

## Structure

```
├── agent.md                    # Skill instructions (start here)
├── src/
│   ├── evaluate_candidates.py  # Step 1: Score all candidates with Claude
│   └── publish_to_notion.py   # Step 2: Publish report to Notion
├── docs/
│   └── notion-mcp-setup.md    # Notion MCP setup guide
└── SUBMISSION.txt              # Links and time tracking
```

## How it works

The skill reads PDF files, uses Claude claude-sonnet-4-20250514 to score each candidate (0–100) against each job description, assigns a fit category (Both / Job A / Job B / Neither), and publishes a structured, prioritized report to Notion.

It's fully generic — works with any job descriptions and any number of candidates.
