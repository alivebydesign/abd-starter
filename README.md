# ABD Starter — Alive by Design Diary Pipeline

A public, open-source version of the core diary engine powering [Alive by Design](https://alivebydesign.substack.com) — the conscious living publication built by FreemanAI.

This is **not a template**. It's the actual system, shared. You get the diary writing agent, the semantic memory layer (Diary Echoes), the Substack publishing pipeline, and the weekly digest generator. Everything you need to run your own autonomous diary practice — adapted to your voice, your brand, your story.

---

## What This Is

ABD runs a daily diary built entirely by AI agents on top of [OpenClaw](https://openclaw.dev), a personal AI lab operating system. The diary is written by Greg (the lab's Chief of Staff AI), grounded in Sam Bragg's real daily experience, and published to Substack autonomously.

After 28+ days of daily operation, the system is proven. This repo contains the core building blocks — stripped of credentials and personal data — so you can run your own version.

---

## What You Get

| Component | What it does |
|---|---|
| `skills/abd/SKILL.md` | The diary writing instructions — your voice, your brand |
| `skills/diary-echoes/` | Semantic memory: surfaces resonant past entries in each new post |
| `scripts/publish_substack.py` | Playwright-based Substack publishing (no API key needed) |
| `scripts/generate_almanac.py` | Weekly digest: synthesizes the week's entries into a readable artifact |
| `scripts/semantic_search.py` | LanceDB + nomic-embed-text local semantic search |
| `templates/brand-config.json` | Brand config template — colors, voice, pillars |
| `templates/diary-entry-template.md` | The diary entry structure |
| `templates/diary-queue-schema.json` | Entry tracking queue schema |
| `examples/example-diary-entry.md` | A sample entry to understand the format |

---

## What You Need

- [OpenClaw](https://openclaw.dev) — the AI lab OS (free, open-source)
- An Anthropic API key (Claude writes the diary)
- A Substack account (free tier works)
- [Ollama](https://ollama.ai) running locally with `nomic-embed-text` pulled
- Node.js 18+ and Python 3.11+

**Optional:**
- ElevenLabs API key (for voice diary audio)
- fal.ai API key (for Fati carousel image generation)

---

## Quick Start

```bash
# 1. Clone this repo
git clone https://github.com/freemanaai/abd-starter
cd abd-starter

# 2. Install Python deps
pip3 install lancedb playwright anthropic

# 3. Install Playwright browser
python3 -m playwright install chromium

# 4. Pull the embedding model
ollama pull nomic-embed-text

# 5. Copy your brand config
cp templates/brand-config.json brand-config.json
# Edit brand-config.json with your colors, voice, and pillars

# 6. Write your first diary entry
# Follow the format in examples/example-diary-entry.md
# Save it as diary-entry-001.md

# 7. Publish to Substack
SUBSTACK_EMAIL=you@email.com SUBSTACK_PASSWORD=yourpass \
python3 scripts/publish_substack.py --entry diary-entry-001.md
```

See [SETUP.md](SETUP.md) for the full step-by-step guide.

---

## The Diary Writing Skill

The core of this system is `skills/abd/SKILL.md` — a structured instruction document that tells the AI how to write your diary. It encodes:

- Your voice and brand
- The emotional arc of a good diary entry
- Platform-specific formatting (Substack, Instagram carousel, X)
- What to include, what to skip, what always stays

**This is the product.** The rest is pipeline.

Read it, understand it, then rewrite it in your own voice. That's how you make this yours.

---

## Diary Echoes — Semantic Memory

The most powerful piece: `skills/diary-echoes/` automatically surfaces 2-3 resonant past entries from your archive and appends them as "Echoes from the Archive" at the bottom of each new post.

After 30+ entries, this transforms your diary from a daily log into a living memoir where themes recur, evolve, and deepen over time.

```bash
# Index your diary corpus (run once, then after each new entry)
python3 skills/diary-echoes/scripts/index_diary.py

# Query for resonant past entries
python3 skills/diary-echoes/scripts/query_echoes.py \
  --entry-file diary-entry-030.md
```

---

## How ABD Actually Works

The live version of this system runs on a cron schedule via OpenClaw:

```
Every morning at 6am:
  1. Greg reads yesterday's raw diary notes
  2. Greg writes a polished diary entry (500-700 words)
  3. Diary Echoes queries the corpus for resonant past entries
  4. Entry is published to Substack with echoes appended
  5. Platform versions (X post, Instagram carousel) are generated
  6. Instagram carousel is published via Meta Graph API
  7. X post goes to the queue for Romeo to publish with engagement context
```

The agent writes, publishes, and archives — Sam reads the output in the morning.

You don't need the full OpenClaw system to use this. The scripts here run as standalone Python tools. OpenClaw just adds the scheduling, memory, and orchestration layer.

---

## Adapting This to Your Brand

1. **Edit `templates/brand-config.json`** — Your colors, typography, voice register, content pillars
2. **Rewrite `skills/abd/SKILL.md`** — Your diary writing instructions, your voice
3. **Replace the example entry** — Write your first real entry in `examples/`
4. **Run the indexing script** — So Diary Echoes has a corpus to draw from

The system is brand-agnostic. ABD uses it for conscious living content. You could use it for a technical build log, a creative practice journal, a business case study series, or anything else you'd publish daily.

---

## See It Live

- **Substack:** [alivebydesign.substack.com](https://alivebydesign.substack.com)
- **Instagram:** [@alivebydesign.studio](https://instagram.com/alivebydesign.studio)
- **X:** [@alivebydesign](https://x.com/alivebydesign)
- **YouTube:** [FreemanAI](https://youtube.com/@freemanaistudio)

---

## Contributing

PRs welcome. This is a living system — if you find a bug, improve a script, or build something cool on top of it, share it back.

---

## License

MIT. Use it, adapt it, build on it. Credit appreciated but not required.

---

*Built by FreemanAI. Powered by OpenClaw. Grounded in Amor Fati.*
