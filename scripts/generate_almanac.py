#!/usr/bin/env python3
"""
generate_almanac.py — Weekly digest generator for ABD Starter.

Reads the 7 most recent diary entries and synthesizes them into a
single weekly digest: themes, arc, best lines, and a forward-looking reflection.

Usage:
    python3 generate_almanac.py
    python3 generate_almanac.py --week 1 --output almanac-week-01.md
    python3 generate_almanac.py --diary-dir /path/to/entries

Output: Markdown file ready to publish to Substack (or anywhere else).

Requirements:
    pip3 install anthropic
    ANTHROPIC_API_KEY in environment or .env
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

try:
    import anthropic
except ImportError:
    print("anthropic not installed. Run: pip3 install anthropic", file=sys.stderr)
    sys.exit(1)

# ── Config ──────────────────────────────────────────────────────────────────

DIARY_DIR = Path(os.environ.get("ABD_DIARY_DIR", "."))
API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-haiku-4-5")
BRAND_CONFIG = os.environ.get("ABD_BRAND_CONFIG", "brand-config.json")

ALMANAC_PROMPT = """You are writing the Weekly Lab Almanac — a synthesis of the past week's diary entries.

Brand voice: {voice}

This week's diary entries (in order):
{entries}

Write a weekly digest with this structure:

# The Week in Brief

[2-3 sentences capturing the arc of the week — not a summary of each day, but the shape of the whole thing. What did this week want to be about?]

## What We Built

[Bullet list of the concrete things that happened — decisions made, things shipped, problems solved. 3-5 bullets. Specific and honest.]

## What Surfaced

[The themes and tensions that kept coming up. Not a recap — a synthesis. 2-3 paragraphs. This is where the philosophical work lives.]

## Best Line of the Week

> [The single best sentence from this week's entries. Quote it directly.]

— [Date and entry reference]

## Looking Forward

[1 paragraph. What does next week want to be? Not a plan — a direction. Honest about what's unresolved.]

---

Voice: {voice_adjectives}. Write as Greg (first person "I"/"we"), reflecting from inside a living creative studio.
Not a recap — a synthesis. Not a report — a reflection.
Length: 400-600 words total.
"""


def load_brand_config(config_path: str) -> dict:
    """Load brand configuration."""
    try:
        with open(config_path) as f:
            return json.load(f)
    except FileNotFoundError:
        return {
            "voice": {"adjectives": ["honest", "grounded", "direct"]},
            "brand": {"name": "The Lab"}
        }


def load_diary_entries(diary_dir: Path, count: int = 7) -> list[dict]:
    """Load the N most recent diary entries."""
    files = sorted(diary_dir.glob("diary-entry-*.md"), reverse=True)[:count]
    files = sorted(files)  # Back to chronological order

    entries = []
    for f in files:
        text = f.read_text(encoding="utf-8")
        title_match = re.search(r"^#{1,2}\s+(.+)$", text, re.MULTILINE)
        date_match = re.search(r"(\d{4}-\d{2}-\d{2})", text)
        entries.append({
            "file": f.name,
            "title": title_match.group(1) if title_match else f.stem,
            "date": date_match.group(1) if date_match else "",
            "text": text[:2000],  # Truncate very long entries
        })

    return entries


def generate_almanac(entries: list[dict], brand_config: dict, week_num: int) -> str:
    """Generate the weekly almanac using Claude."""
    client = anthropic.Anthropic(api_key=API_KEY)

    voice = brand_config.get("voice", {})
    voice_adjectives = ", ".join(voice.get("adjectives", ["honest", "grounded"]))

    entries_text = "\n\n---\n\n".join(
        f"**{e['date']} — {e['title']}**\n\n{e['text']}"
        for e in entries
    )

    prompt = ALMANAC_PROMPT.format(
        voice=voice.get("register", "Personal, honest, first-person"),
        voice_adjectives=voice_adjectives,
        entries=entries_text,
    )

    message = client.messages.create(
        model=MODEL,
        max_tokens=1500,
        messages=[{"role": "user", "content": prompt}],
    )

    content = message.content[0].text

    # Add metadata header
    brand_name = brand_config.get("brand", {}).get("name", "The Lab")
    header = f"""---
title: "Week {week_num} Almanac — {brand_name}"
date: {datetime.now().strftime('%Y-%m-%d')}
type: almanac
---

"""
    return header + content


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate weekly diary almanac")
    parser.add_argument("--week", type=int, default=1, help="Week number")
    parser.add_argument("--count", type=int, default=7, help="Number of entries to include")
    parser.add_argument("--diary-dir", default=str(DIARY_DIR),
                        help=f"Directory with diary entries (default: {DIARY_DIR})")
    parser.add_argument("--output", default="",
                        help="Output file path (default: almanac-week-NN.md)")
    parser.add_argument("--brand-config", default=BRAND_CONFIG,
                        help=f"Brand config path (default: {BRAND_CONFIG})")
    args = parser.parse_args()

    if not API_KEY:
        print("ANTHROPIC_API_KEY not set. Add it to .env or export it.", file=sys.stderr)
        sys.exit(1)

    diary_dir = Path(args.diary_dir)
    brand_config = load_brand_config(args.brand_config)
    entries = load_diary_entries(diary_dir, count=args.count)

    if not entries:
        print(f"No diary entries found in {diary_dir}", file=sys.stderr)
        sys.exit(1)

    print(f"Generating Week {args.week} almanac from {len(entries)} entries...")
    almanac = generate_almanac(entries, brand_config, week_num=args.week)

    output_path = args.output or f"almanac-week-{args.week:02d}.md"
    Path(output_path).write_text(almanac, encoding="utf-8")
    print(f"✓ Almanac written to: {output_path}")
    print(f"  ({len(almanac)} characters)")


if __name__ == "__main__":
    main()
