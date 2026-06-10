# BetterWay Candidate Evaluation Skill

## What this skill does

Given a folder of **job description PDFs** and a folder of **candidate profile PDFs**, this skill:

1. Reads and understands each job description
2. Scores every candidate (0–100) against each job using Claude
3. Assigns each candidate a fit category: **Both / Job A Only / Job B Only / Neither**
4. Produces a prioritized JSON report
5. Publishes the report to **Notion** as a formatted, recruiter-ready page

---

## Prerequisites

Install dependencies (once):

```bash
pip install groq pdfminer.six requests
```

Set environment variables:

```bash
export GROQ_API_KEY=gsk_...                  # Your Groq API key (free at console.groq.com)
export NOTION_API_KEY=secret_...             # Your Notion integration token
export NOTION_PARENT_PAGE_ID=<page-id>       # Notion page ID where report will be created
```

> How to get these: see `docs/notion-mcp-setup.md`

---

## Running the skill

### Step 1 — Evaluate candidates

```bash
python src/evaluate_candidates.py \
  --jobs-dir       <path/to/jobs/> \
  --candidates-dir <path/to/candidates/> \
  --output         report.json
```

**Options:**
| Flag | Default | Description |
|------|---------|-------------|
| `--jobs-dir` | required | Folder containing job description PDFs |
| `--candidates-dir` | required | Folder containing candidate profile PDFs |
| `--output` | `report.json` | Where to write the JSON report |
| `--job-a-pattern` | first PDF | Substring to identify Job A (e.g. `integration`) |
| `--job-b-pattern` | second PDF | Substring to identify Job B (e.g. `analyst`) |

**Example with the sample pack:**

```bash
python src/evaluate_candidates.py \
  --jobs-dir       sample-pack/jobs/ \
  --candidates-dir sample-pack/candidates/ \
  --job-a-pattern  integration \
  --job-b-pattern  analyst \
  --output         report.json
```

The script evaluates all candidates and prints a summary table.

---

### Step 2 — Publish to Notion

```bash
python src/publish_to_notion.py \
  --report  report.json \
  --page-id $NOTION_PARENT_PAGE_ID
```

The script creates a sub-page inside the specified Notion page and prints its URL.

---

## How it works (architecture)

```
[Job PDFs]  [Candidate PDFs]
     │              │
     └──── pdfminer ────┘
                │
        evaluate_candidates.py
                │
      Groq API — Llama 3.3 70B (free)
      (scores each candidate 0-100 per job,
       identifies fit, writes recruiter notes)
                │
          report.json
                │
      publish_to_notion.py
                │
        Notion REST API
                │
        ✅ Notion Page (URL)
```

---

## Report structure

The Notion report is organized in four sections:

| Section | Who's here |
|---------|------------|
| 🌟 Fit Both Roles | Highest priority — contact immediately |
| 🔵 Fit Job A Only | Integration Developer candidates |
| 🟢 Fit Job B Only | Business Systems Analyst candidates |
| ⚪ No Strong Fit | Low priority — archive |

Each candidate card shows:
- Name, location, current title
- Score bar (visual 0–100) per job
- Fit/No-fit verdict
- Strengths and gaps
- Recruiter contact note

---

## Using with new vacancies

The skill is fully generic. To run with new jobs:

1. Put new job description PDFs in any folder
2. Put candidate PDFs in any folder
3. Run the two commands above pointing to those folders
4. Done — new Notion page with the report

No code changes needed.

---

## Troubleshooting

| Error | Fix |
|-------|-----|
| `GROQ_API_KEY not set` | Export the env variable |
| `NOTION_API_KEY not set` | Export the env variable |
| `No PDFs found in jobs-dir` | Check the path; must contain .pdf files |
| Notion 401 error | Check your integration token and that it has access to the parent page |
| Notion 404 error | Check the parent page ID; make sure the integration is connected to that page |
| Rate limit on Anthropic | Script auto-retries; or wait and rerun — already-evaluated candidates can be merged manually |
