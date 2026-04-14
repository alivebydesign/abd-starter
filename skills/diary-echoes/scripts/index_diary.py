#!/usr/bin/env python3
"""
index_diary.py — Index the ABD diary corpus into LanceDB for semantic search.

Run this once to bootstrap, then after each new diary entry to keep the index current.

Usage:
    python3 index_diary.py
    python3 index_diary.py --diary-dir /path/to/diary/entries
    python3 index_diary.py --force  # Re-index everything from scratch

Requirements:
    pip3 install lancedb
    Ollama running with nomic-embed-text model pulled
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path

# ── Config ──────────────────────────────────────────────────────────────────

DIARY_DIR = Path(os.environ.get("ABD_DIARY_DIR", "."))
DB_PATH = os.environ.get("LANCEDB_PATH", ".lancedb")
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
EMBED_MODEL = os.environ.get("OLLAMA_EMBED_MODEL", "nomic-embed-text")
TABLE_NAME = "diary_corpus"
CHUNK_SIZE = 800  # Characters per chunk for long entries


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


# ── Diary parsing ────────────────────────────────────────────────────────────

def parse_diary_entry(file_path: Path) -> dict | None:
    """Parse a diary entry file into metadata + content."""
    try:
        text = file_path.read_text(encoding="utf-8")
    except Exception as e:
        print(f"Could not read {file_path}: {e}", file=sys.stderr)
        return None

    if not text.strip():
        return None

    # Extract title from first H1 or H2
    title_match = re.search(r"^#{1,2}\s+(.+)$", text, re.MULTILINE)
    title = title_match.group(1).strip() if title_match else file_path.stem

    # Extract date from filename pattern diary-entry-NNN.md
    date_match = re.search(r"(\d{4}-\d{2}-\d{2})", text)
    date = date_match.group(1) if date_match else ""

    # Extract day number
    num_match = re.search(r"entry[_-](\d+)", file_path.stem)
    day_num = int(num_match.group(1)) if num_match else 0

    # Create excerpt (first 300 chars of body)
    body = re.sub(r"^#{1,2}.*$", "", text, flags=re.MULTILINE).strip()
    excerpt = body[:300].strip()

    return {
        "file": str(file_path),
        "title": title,
        "date": date,
        "day_num": day_num,
        "excerpt": excerpt,
        "full_text": text,
    }


# ── Indexing ─────────────────────────────────────────────────────────────────

def index_corpus(diary_dir: Path, db_path: str, force: bool = False) -> None:
    """Index all diary entries into LanceDB."""
    try:
        import lancedb
    except ImportError:
        print("lancedb not installed. Run: pip3 install lancedb", file=sys.stderr)
        sys.exit(1)

    # Find all diary entry files
    entry_files = sorted(diary_dir.glob("diary-entry-*.md"))
    if not entry_files:
        print(f"No diary-entry-*.md files found in {diary_dir}", file=sys.stderr)
        print("Create your first entry using: cp templates/diary-entry-template.md diary-entry-001.md")
        sys.exit(1)

    print(f"Found {len(entry_files)} diary entries to index")

    # Connect to LanceDB
    db = lancedb.connect(db_path)

    # Check what's already indexed
    existing_files: set[str] = set()
    if TABLE_NAME in db.table_names() and not force:
        try:
            table = db.open_table(TABLE_NAME)
            existing = table.to_arrow().column("file").to_pylist()
            existing_files = set(existing)
            print(f"Already indexed: {len(existing_files)} chunks")
        except Exception:
            pass

    # Build records for new/changed entries
    records = []
    skipped = 0

    for file_path in entry_files:
        if str(file_path) in existing_files and not force:
            skipped += 1
            continue

        entry = parse_diary_entry(file_path)
        if not entry:
            continue

        print(f"  Indexing: {file_path.name} — {entry['title'][:50]}")

        # Embed the full entry text (or chunk if very long)
        text_to_embed = f"{entry['title']}\n\n{entry['full_text'][:2000]}"
        vector = embed_text(text_to_embed)

        records.append({
            "id": f"diary:{file_path.stem}",
            "file": str(file_path),
            "title": entry["title"],
            "date": entry["date"],
            "day_num": entry["day_num"],
            "excerpt": entry["excerpt"],
            "text": entry["full_text"][:2000],
            "vector": vector,
        })

        time.sleep(0.1)  # Be gentle with Ollama

    if not records:
        print(f"Nothing new to index (skipped {skipped} already-indexed entries)")
        return

    print(f"\nIndexing {len(records)} new entries...")

    import pyarrow as pa

    if TABLE_NAME not in db.table_names() or force:
        # Create fresh table
        schema = pa.schema([
            pa.field("id", pa.string()),
            pa.field("file", pa.string()),
            pa.field("title", pa.string()),
            pa.field("date", pa.string()),
            pa.field("day_num", pa.int32()),
            pa.field("excerpt", pa.string()),
            pa.field("text", pa.string()),
            pa.field("vector", pa.list_(pa.float32(), 768)),
        ])
        if TABLE_NAME in db.table_names() and force:
            db.drop_table(TABLE_NAME)
        table = db.create_table(TABLE_NAME, data=records, schema=schema)
    else:
        # Append to existing table
        table = db.open_table(TABLE_NAME)
        table.add(records)

    print(f"✓ Indexed {len(records)} entries. Total in corpus: {table.count_rows()}")
    if skipped:
        print(f"  (Skipped {skipped} already-indexed entries — use --force to re-index all)")


# ── Main ─────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(description="Index diary corpus into LanceDB")
    parser.add_argument("--diary-dir", default=str(DIARY_DIR),
                        help=f"Directory containing diary-entry-*.md files (default: {DIARY_DIR})")
    parser.add_argument("--db-path", default=DB_PATH,
                        help=f"LanceDB storage path (default: {DB_PATH})")
    parser.add_argument("--force", action="store_true",
                        help="Re-index everything from scratch")
    args = parser.parse_args()

    diary_dir = Path(args.diary_dir)
    if not diary_dir.is_dir():
        print(f"Error: diary directory not found: {diary_dir}", file=sys.stderr)
        sys.exit(1)

    index_corpus(diary_dir, args.db_path, force=args.force)


if __name__ == "__main__":
    main()
