# Candidate Prioritization Skill

## Purpose
You are an expert technical recruiter. Your task is to evaluate candidate profiles against job descriptions, prioritize them, and publish a structured report to Notion.

This skill is fully generic — it works with any job descriptions and any candidate profiles.

---

## Inputs
- `jobs/` — folder containing job description files (PDF or text)
- `candidates/` — folder containing candidate profile files (PDF or text)

---

## Instructions

### Step 1 — Read the job descriptions
Read every file inside the `jobs/` folder. For each job, extract:
- Job title
- Required skills and technologies
- Required experience (years, domain)
- Key responsibilities
- Location and language requirements

### Step 2 — Read the candidate profiles
Read every file inside the `candidates/` folder. For each candidate, extract:
- Full name
- Current title and company
- Years of experience
- Key skills and technologies
- Education
- Location
- Languages
- Salary expectation (if available)

### Step 3 — Evaluate each candidate against each job
For every candidate, score them against each job on a scale of 0 to 100.
A score of 65 or above means the candidate fits that role.

For each candidate produce:
- Score per job (0-100)
- Fit verdict per job (true/false)
- Top 3 strengths for that job
- Top 2 gaps for that job
- A 2-sentence recruiter note explaining the fit
- Overall fit category: "both", "job_a_only", "job_b_only", or "neither"
- Priority to contact: 1 (low) to 5 (high)
- One-sentence contact note for the recruiter

### Step 4 — Sort candidates by priority
Sort all candidates in this order:
1. Fit both roles (highest priority)
2. Fit job A only
3. Fit job B only
4. No fit (lowest priority)

Within each group, sort by priority score descending.

### Step 5 — Publish the report to Notion using MCP
Use the Notion MCP tool to create a new page inside the configured parent page.

Structure the Notion page as follows:

**Page title:** `Candidate Report — {date} ({N} candidates)`

**Section 1 — Overview**
- Date and total candidates evaluated
- Summary table: how many fit both, job A only, job B only, neither

**Section 2 — 🌟 Fit Both Roles (Top Priority)**
For each candidate in this group, create a card with:
- Name, location, current title
- Score bar for each job
- Fit verdict
- Strengths and gaps
- Recruiter note
- Contact recommendation

**Section 3 — 🔵 Fit Job A Only**
Same card format as above.

**Section 4 — 🟢 Fit Job B Only**
Same card format as above.

**Section 5 — ⚪ No Strong Fit**
List with name, scores, and brief reason for exclusion.

---

## Configuration
Before running, set these environment variables or pass them as arguments:
- `NOTION_PARENT_PAGE_ID` — the Notion page where the report will be created

No API keys or LLM client code should be in this skill.
The Notion MCP server handles all Notion authentication.

---

## How to run this skill

### With Claude Code
```bash
cd /path/to/your/project
claude
```
Then tell Claude:
> "Read the agent.md and execute the candidate evaluation skill. Jobs are in jobs/, candidates are in candidates/. Publish the report to Notion page ID: <your-page-id>"

### With any MCP-compatible agent (Cursor, OpenCode, Codex)
1. Configure the Notion MCP server (see notion-mcp-setup.md)
2. Open the agent
3. Say: "Follow the instructions in agent.md and execute the skill"

---

## Notion MCP setup (one time)
Add this to your MCP config file:

```json
{
  "mcpServers": {
    "notion": {
      "command": "npx",
      "args": ["-y", "@notionhq/notion-mcp-server"],
      "env": {
        "OPENAPI_MCP_HEADERS": "{\"Authorization\": \"Bearer YOUR_NOTION_TOKEN\", \"Notion-Version\": \"2022-06-28\"}"
      }
    }
  }
}
```

Replace `YOUR_NOTION_TOKEN` with your Notion integration token (secret_...).
See docs/notion-mcp-setup.md for the full setup guide.

---

## What makes this skill agentically correct
- No LLM client code — the agent itself is the LLM
- No hardcoded job titles, domains, or role names
- No hardcoded API calls to Notion — uses MCP tools
- Fully driven by natural language instructions
- Works with any job descriptions and any candidate profiles
- Reusable without touching any code
