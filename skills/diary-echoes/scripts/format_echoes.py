#!/usr/bin/env python3
"""
format_echoes.py — Format the Diary Echoes section for Substack.

Takes output from query_echoes.py (JSON) and generates a polished
"Echoes from the Archive" markdown section to append to diary posts.

Uses Claude Haiku to write resonance notes — brief, poetic connections
between the current entry and each past echo.

Usage:
    # Pipe from query_echoes.py:
    python3 query_echoes.py --entry-file diary-entry-029.md | python3 format_echoes.py

    # From a JSON file:
    python3 format_echoes.py --echoes-json /tmp/echoes.json

    # Skip Claude API (use template notes instead):
    python3 format_echoes.py --echoes-json /tmp/echoes.json --no-ai

Output: Markdown section ready to append to a Substack post.

Requires:
    ANTHROPIC_API_KEY environment variable (for resonance notes).
    Falls back to template notes if API is unavailable.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request
import urllib.error
from pathlib import Path

# ── Config ──────────────────────────────────────────────────────────────────

WORKSPACE = Path(os.environ.get("OPENCLAW_WORKSPACE",
                                os.path.expanduser("~/.openclaw/workspace")))

ANTHROPIC_API_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_VERSION = "2023-06-01"
CLAUDE_MODEL = "claude-haiku-4-5"  # Fast, cheap — ~$0.001 per diary entry

# Fallback model if haiku-4-5 fails
CLAUDE_MODEL_FALLBACK = "claude-haiku-3-5"

# Cost estimate: ~300 tokens in + ~60 tokens out per echo × 3 echoes ≈ $0.0005/day
# Negligible at scale.


# ── Resonance note generation ─────────────────────────────────────────────────

RESONANCE_SYSTEM_PROMPT = """You are writing brief connection notes between diary entries from the Alive By Design creative lab. Your notes are poetic and insightful — they reveal what two entries share in spirit, not just topic. You write with clarity and restraint. Never be flowery. Every word earns its place."""

RESONANCE_USER_TEMPLATE = """You are writing a brief connection note between two diary entries from the Alive By Design lab.

Current entry excerpt:
{current_excerpt}

Past entry ({past_date} — "{past_title}"):
{past_excerpt}

Write 1-2 sentences beginning with "This echoes..." that explain the thematic or emotional connection between these entries. Focus on what they share in spirit, not just topic. Keep it poetic and brief. Output only the connection note — no preamble, no explanation."""


def call_anthropic(user_message: str, system: str = RESONANCE_SYSTEM_PROMPT) -> str | None:
    """Call the Anthropic Messages API via urllib. Returns text or None on failure."""
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return None

    payload = json.dumps({
        "model": CLAUDE_MODEL,
        "max_tokens": 120,
        "system": system,
        "messages": [{"role": "user", "content": user_message}],
    }).encode("utf-8")

    req = urllib.request.Request(
        ANTHROPIC_API_URL,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "x-api-key": api_key,
            "anthropic-version": ANTHROPIC_VERSION,
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode())
            content = data.get("content", [])
            if content and isinstance(content, list):
                return content[0].get("text", "").strip()
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        print(f"Anthropic API error {e.code}: {body[:200]}", file=sys.stderr)
    except urllib.error.URLError as e:
        print(f"Anthropic API unreachable: {e}", file=sys.stderr)
    except Exception as e:
        print(f"Anthropic call failed: {e}", file=sys.stderr)

    return None


def generate_resonance_note(
    current_excerpt: str,
    past_title: str,
    past_date: str,
    past_excerpt: str,
    use_ai: bool = True,
) -> str:
    """Generate a resonance note. Falls back to template if AI unavailable."""
    if use_ai:
        user_msg = RESONANCE_USER_TEMPLATE.format(
            current_excerpt=current_excerpt[:400],
            past_date=past_date or "earlier",
            past_title=past_title,
            past_excerpt=past_excerpt[:300],
        )
        note = call_anthropic(user_msg)
        if note:
            return note

    # Template fallback — no API needed
    return f"This echoes an earlier moment in the lab where the same spirit was at work — the slow, honest work of building something that stays true to itself."


# ── Formatting ────────────────────────────────────────────────────────────────

def format_echoes_section(data: dict, use_ai: bool = True) -> str:
    """
    Format the full "Echoes from the Archive" markdown section.

    Args:
        data: Output from query_echoes.py (dict with 'current_excerpt' and 'echoes').
        use_ai: Whether to call Claude for resonance notes.

    Returns:
        Formatted markdown section.
    """
    echoes = data.get("echoes", [])
    current_excerpt = data.get("current_excerpt", "")

    if not echoes:
        return ""

    lines = [
        "",
        "---",
        "",
        "## Echoes from the Archive",
        "",
        "*The lab keeps a long memory. These past entries resonate with today's.*",
        "",
    ]

    for echo in echoes:
        title = echo.get("title", "Untitled")
        date = echo.get("date", "")
        excerpt = echo.get("excerpt", "")
        path = echo.get("path", "")
        score = echo.get("similarity_score", 1.0)

        # Generate resonance note
        if use_ai:
            print(f"  Generating resonance note for: {title}...", file=sys.stderr)
        note = generate_resonance_note(
            current_excerpt=current_excerpt,
            past_title=title,
            past_date=date,
            past_excerpt=excerpt,
            use_ai=use_ai,
        )

        # Format the echo entry
        date_str = f" — {date}" if date else ""
        lines.append(f"**{title}**{date_str}")
        lines.append("")
        lines.append(f"> {excerpt}")
        lines.append("")
        lines.append(note)
        lines.append("")

    return "\n".join(lines)


# ── CLI ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Format the Diary Echoes section for Substack"
    )
    parser.add_argument("--echoes-json", type=str, default=None,
                        help="Path to echoes JSON file from query_echoes.py (or pipe via stdin)")
    parser.add_argument("--no-ai", action="store_true",
                        help="Skip Claude API — use template resonance notes instead")
    parser.add_argument("--quiet", action="store_true",
                        help="Suppress status messages to stderr")

    args = parser.parse_args()

    # Read input
    if args.echoes_json:
        json_path = Path(args.echoes_json)
        if not json_path.exists():
            print(f"File not found: {args.echoes_json}", file=sys.stderr)
            sys.exit(1)
        raw = json_path.read_text()
    elif not sys.stdin.isatty():
        raw = sys.stdin.read()
    else:
        parser.print_help()
        sys.exit(1)

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        print(f"Invalid JSON input: {e}", file=sys.stderr)
        sys.exit(1)

    # Handle both formats: dict with 'echoes' key, or bare list
    if isinstance(data, list):
        data = {"echoes": data, "current_excerpt": ""}

    use_ai = not args.no_ai

    if not args.quiet:
        echo_count = len(data.get("echoes", []))
        if use_ai and echo_count > 0:
            api_key = os.environ.get("ANTHROPIC_API_KEY")
            if not api_key:
                print("ANTHROPIC_API_KEY not set — using template resonance notes.", file=sys.stderr)
                use_ai = False
        print(f"Formatting {echo_count} echoes (AI={use_ai})...", file=sys.stderr)

    section = format_echoes_section(data, use_ai=use_ai)

    if not section:
        print("No echoes to format.", file=sys.stderr)
        sys.exit(0)

    print(section)


if __name__ == "__main__":
    main()
