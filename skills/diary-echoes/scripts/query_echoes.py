#!/usr/bin/env python3
"""
query_echoes.py — Find resonant past diary entries for a new diary entry.

Given a new diary entry (text or file), queries LanceDB for the 3 most
semantically similar past entries from the ABD diary corpus.

Usage:
    python3 query_echoes.py --entry-text "..." [--top 3]
    python3 query_echoes.py --entry-file path/to/diary-entry-029.md
    python3 query_echoes.py --entry-file diary-entry-029.md --exclude diary-entry-029

Output: JSON list of {title, date, excerpt, path, similarity_score}

Requirements:
    pip3 install lancedb --break-system-packages
    Ollama running with nomic-embed-text model pulled
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.request
import urllib.error
from pathlib import Path

# ── Config ──────────────────────────────────────────────────────────────────

WORKSPACE = Path(os.environ.get("OPENCLAW_WORKSPACE",
                                os.path.expanduser("~/.openclaw/workspace")))
DB_PATH = os.environ.get("LANCEDB_PATH",
                         os.path.expanduser("~/.openclaw/vector-db"))
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
EMBED_MODEL = os.environ.get("OLLAMA_EMBED_MODEL", "nomic-embed-text")
TABLE_NAME = "openclaw_knowledge"

# The diary corpus identifier — matches file paths in the index
DIARY_PATH_MARKER = "greg-diary-public-build-engine/diary-entry-"

EXCERPT_LENGTH = 200


# ── Embedding ────────────────────────────────────────────────────────────────

def embed_text(text: str) -> list[float]:
    """Get a single embedding from Ollama."""
    payload = json.dumps({
        "model": EMBED_MODEL,
        "input": [text],
    }).encode("utf-8")

    req = urllib.request.Request(
        f"{OLLAMA_URL}/api/embed",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            result = json.loads(resp.read().decode())
            embeddings = result.get("embeddings", [])
            if not embeddings:
                print("No embeddings returned from Ollama", file=sys.stderr)
                sys.exit(1)
            return embeddings[0]
    except urllib.error.URLError as e:
        print(f"Ollama not reachable at {OLLAMA_URL}: {e}", file=sys.stderr)
        print("Make sure Ollama is running: ollama serve", file=sys.stderr)
        sys.exit(1)


# ── Diary metadata ────────────────────────────────────────────────────────────

def extract_diary_metadata(file_path: str, text: str) -> dict:
    """Extract title, date, and day number from a diary entry file."""
    # Try to extract from the file path (diary-entry-028.md → 028)
    stem = Path(file_path).stem
    day_match = re.search(r'diary-entry-(\d+)', stem)
    day_num = int(day_match.group(1)) if day_match else None

    # Try to parse title from content — look for "# Day N: Title" pattern
    title = ""
    date = ""

    lines = text.split("\n")
    for line in lines:
        line = line.strip()
        if not title and line.startswith("#"):
            title = line.lstrip("#").strip()
        if not date and line.startswith("**Date:**"):
            date = line.replace("**Date:**", "").strip()
        if title and date:
            break

    # Fallback title
    if not title and day_num:
        title = f"Day {day_num}"

    return {
        "title": title,
        "date": date,
        "day_num": day_num,
    }


# ── Search ────────────────────────────────────────────────────────────────────

def find_echoes(
    entry_text: str,
    exclude_file: str | None = None,
    top_k: int = 3,
) -> list[dict]:
    """
    Find the top-k most semantically similar past diary entries.

    Args:
        entry_text: The full text of the new diary entry.
        exclude_file: File path fragment to exclude (the entry itself).
        top_k: Number of echoes to return (default: 3).

    Returns:
        List of echo dicts sorted by relevance.
    """
    try:
        import lancedb
    except ImportError:
        print("Missing package: lancedb", file=sys.stderr)
        print("Install with: pip3 install lancedb --break-system-packages", file=sys.stderr)
        sys.exit(1)

    # Embed the entry (use first 2000 chars for the query — captures the essence)
    query_text = entry_text[:2000]
    print(f"Embedding entry ({len(query_text)} chars)...", file=sys.stderr)
    query_vec = embed_text(query_text)

    db = lancedb.connect(DB_PATH)
    try:
        table = db.open_table(TABLE_NAME)
    except Exception:
        print(f"LanceDB table '{TABLE_NAME}' not found at {DB_PATH}", file=sys.stderr)
        print("Run: python3 scripts/semantic_search.py --index", file=sys.stderr)
        sys.exit(1)

    # Search with a generous limit to allow for filtering
    fetch_limit = top_k * 20
    raw_results = table.search(query_vec).limit(fetch_limit).to_list()

    # Filter to only diary entries, excluding self
    seen_days = set()
    echoes = []

    for row in raw_results:
        file_path = row.get("file", "")

        # Must be a diary entry from the corpus
        if DIARY_PATH_MARKER not in file_path:
            continue

        # Exclude self — check by file path fragment
        if exclude_file and (
            exclude_file in file_path
            or Path(exclude_file).stem in file_path
        ):
            continue

        # Deduplicate — same diary entry can have multiple chunks
        # Use the file path as the dedup key
        if file_path in seen_days:
            continue
        seen_days.add(file_path)

        # Extract metadata from the indexed text
        text = row.get("text", "")
        title_in_index = row.get("title", "")  # e.g. "Strategy — diary-entry-028"

        # Parse day number from file path
        day_match = re.search(r'diary-entry-(\d+)', file_path)
        day_num = int(day_match.group(1)) if day_match else 0

        # Try to extract title and date from indexed text
        parsed_title = ""
        parsed_date = ""
        for line in text.split("\n"):
            line = line.strip()
            if not parsed_title and line.startswith("#"):
                parsed_title = line.lstrip("#").strip()
            if not parsed_date and "**Date:**" in line:
                parsed_date = line.replace("**Date:**", "").strip()
            if parsed_title and parsed_date:
                break

        # Fallback: try to read the actual diary file for metadata
        if not parsed_title or not parsed_date:
            diary_file = WORKSPACE / file_path
            if diary_file.exists():
                full_text = diary_file.read_text(errors="replace")
                for line in full_text.split("\n")[:20]:
                    line = line.strip()
                    if not parsed_title and line.startswith("#"):
                        parsed_title = line.lstrip("#").strip()
                    if not parsed_date and "**Date:**" in line:
                        parsed_date = line.replace("**Date:**", "").strip()
                    if parsed_title and parsed_date:
                        break

        title = parsed_title or f"Day {day_num}"
        date = parsed_date or ""

        # Build excerpt from the chunk text
        # Remove markdown formatting for cleaner excerpt
        clean_text = re.sub(r'#{1,6}\s+', '', text)
        clean_text = re.sub(r'\*\*(.+?)\*\*', r'\1', clean_text)
        clean_text = re.sub(r'\*(.+?)\*', r'\1', clean_text)
        clean_text = re.sub(r'\n+', ' ', clean_text).strip()
        excerpt = clean_text[:EXCERPT_LENGTH].strip()
        if len(clean_text) > EXCERPT_LENGTH:
            excerpt += "..."

        echoes.append({
            "title": title,
            "date": date,
            "day_num": day_num,
            "excerpt": excerpt,
            "path": file_path,
            "similarity_score": float(row.get("_distance", 1.0)),
        })

        if len(echoes) >= top_k:
            break

    return echoes


# ── CLI ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Find resonant past diary entries for a new diary entry"
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--entry-text", type=str,
                       help="Diary entry text (inline)")
    group.add_argument("--entry-file", type=str,
                       help="Path to the diary entry markdown file")
    parser.add_argument("--exclude", type=str, default=None,
                        help="File path fragment to exclude (default: auto-detects from --entry-file)")
    parser.add_argument("--top", type=int, default=3,
                        help="Number of echoes to return (default: 3)")
    parser.add_argument("--quiet", action="store_true",
                        help="Suppress status messages to stderr")

    args = parser.parse_args()

    if args.entry_file:
        entry_path = Path(args.entry_file)
        if not entry_path.is_absolute():
            # Try relative to workspace first, then cwd
            ws_path = WORKSPACE / args.entry_file
            if ws_path.exists():
                entry_path = ws_path
        if not entry_path.exists():
            print(f"Entry file not found: {args.entry_file}", file=sys.stderr)
            sys.exit(1)
        entry_text = entry_path.read_text(errors="replace")
        # Auto-exclude self using the stem
        exclude = args.exclude or entry_path.stem
    else:
        entry_text = args.entry_text
        exclude = args.exclude

    if not args.quiet:
        print(f"Searching for echoes (top {args.top})...", file=sys.stderr)

    echoes = find_echoes(entry_text, exclude_file=exclude, top_k=args.top)

    if not echoes:
        print("No diary echoes found in the index.", file=sys.stderr)
        print("[]")
        return

    if not args.quiet:
        print(f"Found {len(echoes)} echo(es).", file=sys.stderr)

    # Include current entry excerpt for format_echoes.py context
    clean_entry = re.sub(r'#{1,6}\s+', '', entry_text)
    clean_entry = re.sub(r'\*\*(.+?)\*\*', r'\1', clean_entry)
    clean_entry = re.sub(r'\*(.+?)\*', r'\1', clean_entry)
    clean_entry = re.sub(r'\n+', ' ', clean_entry).strip()

    output = {
        "current_excerpt": clean_entry[:400],
        "echoes": echoes,
    }

    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
