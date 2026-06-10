# Notion MCP Setup — Step-by-Step

These are the exact steps to configure the Notion MCP and run the skill in **Cowork, Codex, or OpenCode**.

---

## Option A — Direct Notion API (simplest, works everywhere)

This is what the skill uses by default. No special MCP configuration needed beyond setting two environment variables.

### 1. Create a Notion Integration

1. Go to [https://www.notion.so/my-integrations](https://www.notion.so/my-integrations)
2. Click **"+ New integration"**
3. Give it a name (e.g. `BetterWay Skill`)
4. Select your workspace
5. Under **Capabilities**, enable:
   - ✅ Read content
   - ✅ Update content
   - ✅ Insert content
6. Click **Save**
7. Copy the **"Internal Integration Secret"** — it starts with `secret_...`

This is your `NOTION_API_KEY`.

### 2. Create or pick a parent Notion page

1. In Notion, open the page where you want the report to live (or create a new one)
2. In your browser's address bar, the URL looks like:
   `https://www.notion.so/Your-Page-Title-**abc123def456**`
   The last part after the final `-` (or the whole path segment if no `-`) is the **page ID**
3. Add dashes to format it as UUID: `abc123de-f456-...` — or just use it as-is, the API accepts both formats

This is your `NOTION_PARENT_PAGE_ID`.

### 3. Connect the integration to the page

1. Open the Notion page you chose
2. Click the **"..."** (three dots) menu in the top-right
3. Click **"Connections"** → **"Connect to"**
4. Find your integration (`BetterWay Skill`) and click Connect

> Without this step, the API will return a 404 even with valid credentials.

### 4. Set environment variables

```bash
export NOTION_API_KEY=secret_abc123...
export NOTION_PARENT_PAGE_ID=abc123def456789...
```

### 5. Run the skill

```bash
python src/evaluate_candidates.py \
  --jobs-dir       sample-pack/jobs/ \
  --candidates-dir sample-pack/candidates/ \
  --output         report.json

python src/publish_to_notion.py \
  --report  report.json \
  --page-id $NOTION_PARENT_PAGE_ID
```

---

## Option B — Official Notion MCP Server (for Cowork/Codex/OpenCode agentic mode)

If you prefer to let the AI agent call Notion directly through MCP tools, follow these steps.

### 1. Install the Notion MCP server

```bash
npx -y @notionhq/notion-mcp-server
```

Or globally:

```bash
npm install -g @notionhq/notion-mcp-server
```

### 2. Get your Notion API key

Follow steps 1–3 from **Option A** above to create an integration and get `secret_...`.

### 3. Configure MCP in your environment

**For Claude Desktop / Cowork**, edit your MCP config file:

- macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`
- Windows: `%APPDATA%\Claude\claude_desktop_config.json`

Add this block:

```json
{
  "mcpServers": {
    "notion": {
      "command": "npx",
      "args": ["-y", "@notionhq/notion-mcp-server"],
      "env": {
        "OPENAPI_MCP_HEADERS": "{\"Authorization\": \"Bearer secret_YOUR_TOKEN_HERE\", \"Notion-Version\": \"2022-06-28\"}"
      }
    }
  }
}
```

Replace `secret_YOUR_TOKEN_HERE` with your actual token.

**For Codex / OpenCode**, set environment variable before running:

```bash
export OPENAPI_MCP_HEADERS='{"Authorization": "Bearer secret_YOUR_TOKEN_HERE", "Notion-Version": "2022-06-28"}'
npx -y @notionhq/notion-mcp-server
```

### 4. Restart your AI environment

Close and reopen Cowork/Codex/OpenCode so it picks up the new MCP server.

### 5. Verify the connection

Ask the agent: *"List my Notion pages"* — if MCP is working, it will list your pages.

### 6. Run the skill in agentic mode

Ask the agent:

> "Run the BetterWay candidate evaluation skill. Jobs are in `sample-pack/jobs/`, candidates in `sample-pack/candidates/`. Evaluate all candidates, then publish the report to my Notion page."

The agent will:
1. Call `evaluate_candidates.py` via bash
2. Use the Notion MCP tools to create the report page
3. Return the URL

---

## Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| `401 Unauthorized` | Wrong token | Double-check `secret_...` value |
| `404 Not Found` on page | Integration not connected to page | Go to page → "..." → Connections → add your integration |
| MCP server not found | npx not installed | Install Node.js from [nodejs.org](https://nodejs.org) |
| `Could not connect to MCP` | Config file syntax error | Validate JSON at [jsonlint.com](https://jsonlint.com) |

---

## Security reminder

- **Never commit** `NOTION_API_KEY` or `ANTHROPIC_API_KEY` to your repository
- Use environment variables or a local `.env` file (add `.env` to `.gitignore`)
- Notion integration tokens have workspace-level access — treat them like passwords
