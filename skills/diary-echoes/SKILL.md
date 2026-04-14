# Diary Echoes Skill

**Purpose:** Automatically surface 2–3 resonant past diary entries from the ABD archive when a new entry is written. Appended as an "Echoes from the Archive" section before Substack publishing — turning the daily log into a self-referencing living memoir where themes recur and evolve.

**Shipped:** 2026-04-12
**Status:** Active — integrated into `run_diary_substack.py`

---

## How It Works

1. **`query_echoes.py`** — Embeds the new diary entry text via Ollama (`nomic-embed-text`), queries LanceDB for the 3 nearest semantic neighbors, filters to only entries from the diary corpus, and outputs structured JSON.

2. **`format_echoes.py`** — Takes the JSON from `query_echoes.py`, calls Claude Haiku to write 1–2 sentence resonance notes for each echo, and outputs a formatted markdown section ready to append to a Substack post.

---

## Usage

### Query Echoes

```bash
# From file
python3 skills/diary-echoes/scripts/query_echoes.py \
  --entry-file domains/business-brand-audience/greg-diary-public-build-engine/diary-entry-029.md

# From inline text
python3 skills/diary-echoes/scripts/query_echoes.py \
  --entry-text "Today we shipped the kill switch..."

# Control number of results
python3 skills/diary-echoes/scripts/query_echoes.py --entry-file diary-entry-029.md --top 5
```

**Output:** JSON with `current_excerpt` and `echoes` list.

```json
{
  "current_excerpt": "Day 29: ...",
  "echoes": [
    {
      "title": "Day 12: The Lab Learns to Tell the Truth About Itself",
      "date": "2026-03-25",
      "day_num": 12,
      "excerpt": "...",
      "path": "domains/business-brand-audience/greg-diary-public-build-engine/diary-entry-012.md",
      "similarity_score": 0.527
    }
  ]
}
```

### Format Echoes

```bash
# Pipe from query_echoes.py
python3 skills/diary-echoes/scripts/query_echoes.py --entry-file diary-entry-029.md | \
  python3 skills/diary-echoes/scripts/format_echoes.py

# From a saved JSON file
python3 skills/diary-echoes/scripts/format_echoes.py --echoes-json /tmp/echoes.json

# Without Claude API (uses template fallback)
python3 skills/diary-echoes/scripts/format_echoes.py --echoes-json /tmp/echoes.json --no-ai
```

**Requires:** `ANTHROPIC_API_KEY` env var for resonance note generation. Falls back to a template if unavailable.

### Full Pipeline

```bash
DIARY_FILE="domains/business-brand-audience/greg-diary-public-build-engine/diary-entry-029.md"

python3 skills/diary-echoes/scripts/query_echoes.py --entry-file "$DIARY_FILE" > /tmp/echoes.json \
  && python3 skills/diary-echoes/scripts/format_echoes.py --echoes-json /tmp/echoes.json
```

---

## Integration with Diary Pipeline

Diary Echoes is hooked into `scripts/run_diary_substack.py`, which runs as the `daily-diary-substack` cron job at 00:20 PT.

**Location in pipeline:**
1. ✅ diary-entry-NNN.md written by Rivers (`daily-diary-write`, 23:45)
2. ✅ Echoes queried and appended to `platform-versions/diary-NNN/substack.md` ← **HERE**
3. ✅ `substack_publish.py` publishes the augmented content

The integration in `run_diary_substack.py` is wrapped in a try/except — if echoes fail for any reason, publishing continues normally.

---

## Example Output

```markdown
---

## Echoes from the Archive

*The lab keeps a long memory. These past entries resonate with today's.*

**Day 12: The Lab Learns to Tell the Truth About Itself**

> ...a small rounded figure with a wide flat hat showed up in the workspace, and Sam said "Omg it's perfect. I can't wait to see Fati everyday."...

This echoes the paradox at the heart of creation: we must fall in love with what we make to bring it to life, then find the courage to release it when it no longer serves.

**Day 17: The Character Who Won't Hold Still**

> Day 17: The Character Who Won't Hold Still March 30, 2026 There's a small, round figure...

This echoes the arc of creation itself—a character born into movement and possibility, then confronted with the harder truth that love sometimes means release.

**Day 13: The Day the Lab Saw Its Own Future**

> There's a moment in any serious project when the thing you're building stops being a personal experiment...

This echoes the paradox of growth: to move forward, we must surrender what we built to understand ourselves.
```

---

## Cost Estimate

Claude Haiku resonance notes:
- ~350 tokens in + ~80 tokens out per echo × 3 echoes = ~1,290 tokens/day
- At claude-haiku-4-5 pricing: **~$0.0005/day** (~$0.18/year)
- Negligible. No throttling needed.

---

## Known Limitations

1. **Chunk excerpts may start mid-sentence** — LanceDB returns the best matching *chunk*, not the full entry. Excerpts occasionally begin partway through a sentence if the semantic match is in a middle chunk. Mitigation: the script tries to read the full diary file for metadata (title/date) and uses chunk text only for the excerpt.

2. **Dates not always indexed** — The `date` field in the LanceDB index is `""` for most diary entries (the `collect_research_docs()` function only parses dates from filenames matching `YYYY-MM-DD`). Dates are read from `**Date:**` frontmatter in the actual file when available.

3. **Index freshness** — The nightly vector reindex (`nightly-vector-reindex`, 03:00 PT) keeps the corpus fresh. New entries written tonight appear in tomorrow's echoes.

4. **Early entries (1–10)** — The first few diary entries are short; semantic diversity improves as the corpus grows.

---

## Dependencies

| Dependency | Status |
|-----------|--------|
| LanceDB (`pip3 install lancedb`) | Already installed |
| Ollama + nomic-embed-text | Running |
| ANTHROPIC_API_KEY | Set in environment |
| `openclaw_knowledge` LanceDB table | Populated (1,793+ chunks) |

---

## Files

```
skills/diary-echoes/
├── SKILL.md                   ← This file
└── scripts/
    ├── query_echoes.py        ← LanceDB semantic retrieval
    └── format_echoes.py       ← Claude Haiku resonance note generation
```
