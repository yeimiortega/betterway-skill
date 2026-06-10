#!/usr/bin/env python3
"""
BetterWay → Notion Publisher
==============================
Reads the JSON report produced by evaluate_candidates.py
and publishes a formatted, prioritized candidate report to Notion
using the official Notion MCP (via subprocess/MCP protocol) OR
directly via the Notion REST API as a fallback.

Usage (MCP mode — recommended, works in Cowork/Codex/OpenCode):
    The agent calls this script's logic through the MCP tool.
    See agent.md for the full agentic workflow.

Usage (direct API mode — for local testing):
    export NOTION_API_KEY=secret_xxx
    python publish_to_notion.py --report report.json [--page-id <parent_page_id>]

Dependencies:
    pip install requests
"""

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

import requests

NOTION_API_VERSION = "2022-06-28"
NOTION_BASE = "https://api.notion.com/v1"


# ─────────────────────────────────────────────
# Notion API helpers
# ─────────────────────────────────────────────

def notion_headers(api_key: str) -> dict:
    return {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Notion-Version": NOTION_API_VERSION,
    }


def notion_post(endpoint: str, payload: dict, api_key: str) -> dict:
    url = f"{NOTION_BASE}{endpoint}"
    resp = requests.post(url, headers=notion_headers(api_key), json=payload, timeout=30)
    if not resp.ok:
        print(f"  Notion API error {resp.status_code}: {resp.text[:400]}", file=sys.stderr)
        resp.raise_for_status()
    return resp.json()


def notion_patch(endpoint: str, payload: dict, api_key: str) -> dict:
    url = f"{NOTION_BASE}{endpoint}"
    resp = requests.patch(url, headers=notion_headers(api_key), json=payload, timeout=30)
    if not resp.ok:
        print(f"  Notion API error {resp.status_code}: {resp.text[:400]}", file=sys.stderr)
        resp.raise_for_status()
    return resp.json()


# ─────────────────────────────────────────────
# Block builders
# ─────────────────────────────────────────────

def h1(text: str) -> dict:
    return {"object": "block", "type": "heading_1",
            "heading_1": {"rich_text": [{"type": "text", "text": {"content": text}}]}}

def h2(text: str) -> dict:
    return {"object": "block", "type": "heading_2",
            "heading_2": {"rich_text": [{"type": "text", "text": {"content": text}}]}}

def h3(text: str) -> dict:
    return {"object": "block", "type": "heading_3",
            "heading_3": {"rich_text": [{"type": "text", "text": {"content": text}}]}}

def paragraph(text: str) -> dict:
    return {"object": "block", "type": "paragraph",
            "paragraph": {"rich_text": [{"type": "text", "text": {"content": text[:2000]}}]}}

def divider() -> dict:
    return {"object": "block", "type": "divider", "divider": {}}

def callout(text: str, emoji: str = "💡") -> dict:
    return {
        "object": "block", "type": "callout",
        "callout": {
            "rich_text": [{"type": "text", "text": {"content": text[:2000]}}],
            "icon": {"type": "emoji", "emoji": emoji},
        }
    }

def bullet(text: str) -> dict:
    return {
        "object": "block", "type": "bulleted_list_item",
        "bulleted_list_item": {"rich_text": [{"type": "text", "text": {"content": text[:2000]}}]},
    }

def score_bar(score: int) -> str:
    """Visual score bar using unicode blocks."""
    filled = round(score / 10)
    empty = 10 - filled
    return "█" * filled + "░" * empty + f"  {score}/100"

def fit_emoji(overall_fit: str) -> str:
    return {"both": "🌟", "job_a_only": "🔵", "job_b_only": "🟢", "neither": "⚪"}.get(overall_fit, "⚪")

def fit_label(overall_fit: str) -> str:
    return {
        "both": "Fits Both Roles",
        "job_a_only": "Fits Job A Only",
        "job_b_only": "Fits Job B Only",
        "neither": "No Fit",
    }.get(overall_fit, overall_fit)


# ─────────────────────────────────────────────
# Report → Notion blocks
# ─────────────────────────────────────────────

def build_summary_blocks(meta: dict) -> list[dict]:
    s = meta["summary"]
    generated = meta.get("generated_at", "")[:19].replace("T", " ")
    blocks = [
        callout(
            f"Generated: {generated} UTC  •  Total candidates evaluated: {meta['total_candidates']}",
            "📋"
        ),
        paragraph(""),
        h2("📊 Overview"),
        bullet(f"🌟  Fit BOTH roles: {s['fit_both']}"),
        bullet(f"🔵  Fit {meta['job_a_label']} only: {s['fit_job_a_only']}"),
        bullet(f"🟢  Fit {meta['job_b_label']} only: {s['fit_job_b_only']}"),
        bullet(f"⚪  No fit: {s['fit_neither']}"),
        divider(),
    ]
    return blocks


def candidate_blocks(candidate: dict, rank: int, job_a_label: str, job_b_label: str) -> list[dict]:
    name = candidate.get("candidate_name", candidate.get("candidate_id", "Unknown"))
    title = candidate.get("current_title", "N/A")
    location = candidate.get("location", "N/A")
    fit = candidate.get("overall_fit", "neither")
    languages = ", ".join(candidate.get("languages", []))
    skills = ", ".join(candidate.get("key_skills", [])[:8])
    contact_note = candidate.get("contact_note", "")
    priority = candidate.get("priority_rank_hint", 0)

    scores = candidate.get("scores", {})
    a = scores.get("job_a", {})
    b = scores.get("job_b", {})

    blocks = [
        h3(f"{rank}. {fit_emoji(fit)} {name}"),
        paragraph(f"📍 {location}  •  💼 {title}  •  🗣 {languages}"),
        paragraph(f"🏷  {fit_label(fit)}  •  Priority: {'⭐' * int(priority or 0)}"),
    ]

    if skills:
        blocks.append(paragraph(f"🔧 Key skills: {skills}"))

    # Job A score
    if a:
        blocks.append(paragraph(
            f"Job A — {job_a_label[:40]}\n"
            f"{score_bar(a.get('score', 0))}\n"
            f"{'✅ FIT' if a.get('fit') else '❌ Not recommended'}"
        ))
        if a.get("summary"):
            blocks.append(callout(a["summary"], "🔵"))
        if a.get("strengths"):
            for s_item in a["strengths"][:3]:
                blocks.append(bullet(f"✓ {s_item}"))
        if a.get("gaps"):
            for g in a["gaps"][:2]:
                blocks.append(bullet(f"△ {g}"))

    # Job B score
    if b:
        blocks.append(paragraph(
            f"Job B — {job_b_label[:40]}\n"
            f"{score_bar(b.get('score', 0))}\n"
            f"{'✅ FIT' if b.get('fit') else '❌ Not recommended'}"
        ))
        if b.get("summary"):
            blocks.append(callout(b["summary"], "🟢"))
        if b.get("strengths"):
            for s_item in b["strengths"][:3]:
                blocks.append(bullet(f"✓ {s_item}"))
        if b.get("gaps"):
            for g in b["gaps"][:2]:
                blocks.append(bullet(f"△ {g}"))

    if contact_note:
        blocks.append(callout(f"📞 {contact_note}", "📞"))

    blocks.append(divider())
    return blocks


def build_section_blocks(title: str, emoji: str, candidates: list[dict],
                          start_rank: int, job_a_label: str, job_b_label: str) -> list[dict]:
    if not candidates:
        return []
    blocks = [h2(f"{emoji} {title} ({len(candidates)})")]
    rank = start_rank
    for c in candidates:
        blocks.extend(candidate_blocks(c, rank, job_a_label, job_b_label))
        rank += 1
    return blocks


# ─────────────────────────────────────────────
# Notion page creation
# ─────────────────────────────────────────────

def create_report_page(report: dict, api_key: str, parent_page_id: str) -> str:
    """Create the Notion page and return its URL."""
    meta = report["meta"]
    buckets = report["buckets"]
    job_a_label = meta["job_a_label"]
    job_b_label = meta["job_b_label"]
    date_str = datetime.utcnow().strftime("%Y-%m-%d")

    title = f"Candidate Report — {date_str} ({meta['total_candidates']} candidates)"

    # Build all blocks
    all_blocks = [
        h1("🎯 Candidate Fit Report"),
        *build_summary_blocks(meta),
    ]

    rank = 1
    sections = [
        ("🌟 Fit Both Roles — Top Priority", "🌟", buckets.get("both", [])),
        ("🔵 Fit Job A Only — Integration Developer", "🔵", buckets.get("job_a_only", [])),
        ("🟢 Fit Job B Only — Business Systems Analyst", "🟢", buckets.get("job_b_only", [])),
        ("⚪ No Strong Fit — Not Recommended", "⚪", buckets.get("neither", [])),
    ]

    for sec_title, emoji, candidates in sections:
        blocks = build_section_blocks(sec_title, emoji, candidates, rank, job_a_label, job_b_label)
        all_blocks.extend(blocks)
        rank += len(candidates)

    # Notion API: page creation supports up to 100 children at once
    # We create the page first, then append remaining blocks
    BATCH = 95
    first_batch = all_blocks[:BATCH]
    rest_blocks = all_blocks[BATCH:]

    print(f"  Creating Notion page ({len(all_blocks)} blocks total)...")
    page_payload = {
        "parent": {"type": "page_id", "page_id": parent_page_id},
        "properties": {
            "title": {"title": [{"type": "text", "text": {"content": title}}]}
        },
        "children": first_batch,
    }

    page = notion_post("/pages", page_payload, api_key)
    page_id = page["id"]
    page_url = page.get("url", f"https://notion.so/{page_id.replace('-', '')}")

    # Append remaining blocks in batches
    for i in range(0, len(rest_blocks), BATCH):
        batch = rest_blocks[i:i + BATCH]
        notion_post(f"/blocks/{page_id}/children", {"children": batch}, api_key)
        print(f"  Appended blocks {i+BATCH+1}–{min(i+BATCH+BATCH, len(all_blocks))}...")

    return page_url


# ─────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Publish candidate report to Notion")
    parser.add_argument("--report", required=True, help="Path to report.json from evaluate_candidates.py")
    parser.add_argument("--page-id", default=None,
                        help="Notion parent page ID (or set NOTION_PARENT_PAGE_ID env var)")
    args = parser.parse_args()

    api_key = os.environ.get("NOTION_API_KEY")
    if not api_key:
        sys.exit("ERROR: NOTION_API_KEY environment variable not set.\n"
                 "Export it: export NOTION_API_KEY=secret_xxx")

    parent_page_id = args.page_id or os.environ.get("NOTION_PARENT_PAGE_ID")
    if not parent_page_id:
        sys.exit("ERROR: Provide --page-id or set NOTION_PARENT_PAGE_ID env var.\n"
                 "This is the Notion page ID where the report will be created as a sub-page.")

    report_path = Path(args.report)
    if not report_path.exists():
        sys.exit(f"ERROR: Report file not found: {report_path}")

    report = json.loads(report_path.read_text())

    print("\n📤 Publishing to Notion...")
    url = create_report_page(report, api_key, parent_page_id)

    print(f"""
✅ Report published successfully!
   URL: {url}

   Share this link with the recruiting team.
""")


if __name__ == "__main__":
    main()
