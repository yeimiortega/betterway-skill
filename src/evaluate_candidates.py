#!/usr/bin/env python3
"""
BetterWay Candidate Evaluation Skill
=====================================
Evaluates candidate PDFs against job descriptions and produces a
structured JSON report ready for Notion publishing.

Usage:
    python evaluate_candidates.py \
        --jobs-dir  <path_to_jobs_folder> \
        --candidates-dir <path_to_candidates_folder> \
        --output report.json

Dependencies:
    pip install groq pdfminer.six
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path

from groq import Groq
from pdfminer.high_level import extract_text


# ─────────────────────────────────────────────
# PDF helpers
# ─────────────────────────────────────────────

def read_pdf(path: Path) -> str:
    try:
        text = extract_text(str(path))
        return text.strip()
    except Exception as e:
        print(f"  [WARN] Could not read {path.name}: {e}", file=sys.stderr)
        return ""


def load_jobs(jobs_dir: Path) -> dict:
    jobs = {}
    pdfs = sorted(jobs_dir.glob("*.pdf"))
    if not pdfs:
        sys.exit(f"ERROR: No PDFs found in {jobs_dir}")
    for pdf in pdfs:
        text = read_pdf(pdf)
        jobs[pdf.stem] = text
        print(f"  Loaded job: {pdf.name} ({len(text)} chars)")
    return jobs


def load_candidates(candidates_dir: Path) -> list:
    candidates = []
    pdfs = sorted(candidates_dir.glob("*.pdf"))
    if not pdfs:
        sys.exit(f"ERROR: No candidate PDFs found in {candidates_dir}")
    for pdf in pdfs:
        text = read_pdf(pdf)
        name_hint = next((ln.strip() for ln in text.splitlines() if ln.strip()), pdf.stem)
        candidates.append({
            "id": pdf.stem,
            "name_hint": name_hint[:80],
            "text": text,
        })
        print(f"  Loaded candidate: {pdf.name}")
    return candidates


# ─────────────────────────────────────────────
# LLM evaluation
# ─────────────────────────────────────────────

SYSTEM_PROMPT = """You are a senior technical recruiter specializing in Oracle EBS talent.
Your task is to evaluate a candidate profile against one or more job descriptions and return
a structured JSON assessment.

You must respond ONLY with valid JSON — no preamble, no markdown fences, no explanation outside the JSON.

For each job provided, score the candidate 0–100 and explain briefly.
Also assign an overall fit category: "job_a_only", "job_b_only", "both", or "neither".
A score >= 65 means the candidate fits that role.

Required JSON schema:
{
  "candidate_name": "<full name>",
  "location": "<city, country>",
  "current_title": "<most recent title>",
  "years_experience": <integer or null>,
  "key_skills": ["skill1", "skill2"],
  "languages": ["lang1", "lang2"],
  "scores": {
    "job_a": {
      "score": <0-100>,
      "fit": <true or false>,
      "strengths": ["..."],
      "gaps": ["..."],
      "summary": "<2-3 sentence recruiter note>"
    },
    "job_b": {
      "score": <0-100>,
      "fit": <true or false>,
      "strengths": ["..."],
      "gaps": ["..."],
      "summary": "<2-3 sentence recruiter note>"
    }
  },
  "overall_fit": "job_a_only or job_b_only or both or neither",
  "priority_rank_hint": <1-5 where 5 = highest priority to contact>,
  "contact_note": "<one sentence on why/how to approach this candidate>"
}"""


def evaluate_candidate(client, candidate, job_a_text, job_b_text,
                        job_a_label, job_b_label, retries=3):
    user_message = f"""## JOB A — {job_a_label}
{job_a_text}

---

## JOB B — {job_b_label}
{job_b_text}

---

## CANDIDATE PROFILE
{candidate['text']}

Evaluate this candidate against both jobs and return the JSON assessment."""

    for attempt in range(retries):
        try:
            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_message},
                ],
                temperature=0.1,
                max_tokens=1200,
            )
            raw = response.choices[0].message.content.strip()
            # Strip markdown fences if present
            if raw.startswith("```"):
                parts = raw.split("```")
                raw = parts[1] if len(parts) > 1 else raw
                if raw.startswith("json"):
                    raw = raw[4:]
            result = json.loads(raw.strip())
            result["candidate_id"] = candidate["id"]
            return result
        except json.JSONDecodeError as e:
            print(f"    [WARN] JSON parse error attempt {attempt+1}: {e}", file=sys.stderr)
            time.sleep(2)
        except Exception as e:
            msg = str(e)
            if "rate_limit" in msg.lower() or "429" in msg:
                print(f"    [WARN] Rate limit, waiting 20s...", file=sys.stderr)
                time.sleep(20)
            else:
                print(f"    [WARN] API error attempt {attempt+1}: {e}", file=sys.stderr)
                time.sleep(5)
    return None


# ─────────────────────────────────────────────
# Report assembly
# ─────────────────────────────────────────────

FIT_ORDER = {"both": 0, "job_a_only": 1, "job_b_only": 2, "neither": 3}


def build_report(evaluations, job_a_label, job_b_label):
    def sort_key(e):
        fit_bucket = FIT_ORDER.get(e.get("overall_fit", "neither"), 3)
        rank = -(e.get("priority_rank_hint") or 0)
        score = -(max(
            e.get("scores", {}).get("job_a", {}).get("score", 0),
            e.get("scores", {}).get("job_b", {}).get("score", 0),
        ))
        return (fit_bucket, rank, score)

    sorted_evals = sorted(evaluations, key=sort_key)

    both    = [e for e in sorted_evals if e.get("overall_fit") == "both"]
    job_a   = [e for e in sorted_evals if e.get("overall_fit") == "job_a_only"]
    job_b   = [e for e in sorted_evals if e.get("overall_fit") == "job_b_only"]
    neither = [e for e in sorted_evals if e.get("overall_fit") == "neither"]

    return {
        "meta": {
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "total_candidates": len(evaluations),
            "job_a_label": job_a_label,
            "job_b_label": job_b_label,
            "summary": {
                "fit_both": len(both),
                "fit_job_a_only": len(job_a),
                "fit_job_b_only": len(job_b),
                "fit_neither": len(neither),
            },
        },
        "priority_order": sorted_evals,
        "buckets": {
            "both": both,
            "job_a_only": job_a,
            "job_b_only": job_b,
            "neither": neither,
        },
    }


# ─────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="BetterWay Candidate Evaluation Skill")
    parser.add_argument("--jobs-dir", required=True)
    parser.add_argument("--candidates-dir", required=True)
    parser.add_argument("--output", default="report.json")
    parser.add_argument("--job-a-pattern", default=None)
    parser.add_argument("--job-b-pattern", default=None)
    args = parser.parse_args()

    jobs_dir       = Path(args.jobs_dir)
    candidates_dir = Path(args.candidates_dir)
    output_path    = Path(args.output)

    # ── API client ─────────────────────────────
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        sys.exit("ERROR: GROQ_API_KEY environment variable not set.\n"
                 "Export it: export GROQ_API_KEY=gsk_...")
    client = Groq(api_key=api_key)

    # ── Load data ──────────────────────────────
    print("\n📂 Loading job descriptions...")
    jobs = load_jobs(jobs_dir)
    job_stems = sorted(jobs.keys())

    if len(job_stems) < 2:
        sys.exit("ERROR: Need at least 2 job description PDFs in jobs-dir.")

    job_a_stem = next((s for s in job_stems if args.job_a_pattern and args.job_a_pattern.lower() in s.lower()), job_stems[0])
    job_b_stem = next((s for s in job_stems if args.job_b_pattern and args.job_b_pattern.lower() in s.lower()), job_stems[1])

    job_a_text = jobs[job_a_stem]
    job_b_text = jobs[job_b_stem]
    print(f"  Job A → {job_a_stem}")
    print(f"  Job B → {job_b_stem}")

    print("\n👤 Loading candidates...")
    candidates = load_candidates(candidates_dir)
    print(f"  Total candidates: {len(candidates)}")

    # ── Evaluate ───────────────────────────────
    print("\n🤖 Evaluating candidates with Llama 3.3 (via Groq)...")
    evaluations = []
    failed = []

    for i, candidate in enumerate(candidates, 1):
        print(f"  [{i:02d}/{len(candidates)}] {candidate['name_hint'][:50]}", end=" ", flush=True)
        result = evaluate_candidate(
            client, candidate,
            job_a_text, job_b_text,
            job_a_stem, job_b_stem,
        )
        if result:
            evaluations.append(result)
            fit     = result.get("overall_fit", "?")
            score_a = result.get("scores", {}).get("job_a", {}).get("score", 0)
            score_b = result.get("scores", {}).get("job_b", {}).get("score", 0)
            print(f"✓  fit={fit}  A={score_a}  B={score_b}")
        else:
            failed.append(candidate["id"])
            print("✗  FAILED")

    if failed:
        print(f"\n  [WARN] Failed: {', '.join(failed)}", file=sys.stderr)

    # ── Build & save report ────────────────────
    print("\n📊 Building report...")
    report = build_report(evaluations, job_a_stem, job_b_stem)
    output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"  Report saved → {output_path}")

    meta = report["meta"]["summary"]
    print(f"""
┌─────────────────────────────────────┐
│         EVALUATION COMPLETE         │
├─────────────────────────────────────┤
│  Total evaluated : {len(evaluations):>3}               │
│  Fit BOTH jobs   : {meta['fit_both']:>3}               │
│  Fit Job A only  : {meta['fit_job_a_only']:>3}               │
│  Fit Job B only  : {meta['fit_job_b_only']:>3}               │
│  No fit          : {meta['fit_neither']:>3}               │
└─────────────────────────────────────┘
  Next step: python src/publish_to_notion.py --report {output_path}
""")


if __name__ == "__main__":
    main()
