# SETUP.md — Full Step-by-Step Guide

This guide walks you through getting ABD Starter running from scratch.

---

## Prerequisites

### Required
- **Python 3.11+** — `python3 --version`
- **Node.js 18+** — `node --version`
- **Ollama** — [ollama.ai](https://ollama.ai) — local embedding model
- **Anthropic API key** — [console.anthropic.com](https://console.anthropic.com)
- **Substack account** — [substack.com](https://substack.com) (free tier works)

### Optional
- **ElevenLabs API key** — for voice diary audio narration
- **fal.ai API key** — for AI image generation (carousel slides)
- **OpenClaw** — for scheduling, cron, and multi-agent orchestration

---

## Step 1: Clone and Install

```bash
git clone https://github.com/freemanaai/abd-starter
cd abd-starter

# Python dependencies
pip3 install lancedb anthropic playwright requests python-dotenv

# Playwright browser for Substack publishing
python3 -m playwright install chromium

# Embedding model for semantic search
ollama pull nomic-embed-text
```

---

## Step 2: Configure Your Brand

Copy and edit the brand config:

```bash
cp templates/brand-config.json brand-config.json
```

Open `brand-config.json` and fill in:
- **name** — Your publication name
- **voice** — Your brand voice (3-5 adjectives)
- **pillars** — Your content pillars (Build, Life, Community, etc.)
- **colors** — Your color palette
- **substack_url** — Your Substack publication URL

---

## Step 3: Set Up Credentials

Create a `.env` file (never commit this):

```bash
cp .env.example .env
```

Edit `.env`:

```bash
# Required
ANTHROPIC_API_KEY=sk-ant-...
SUBSTACK_EMAIL=you@email.com
SUBSTACK_PASSWORD=yourpassword
SUBSTACK_URL=https://yourpub.substack.com

# Optional
ELEVENLABS_API_KEY=...
FAL_KEY=...
OLLAMA_URL=http://127.0.0.1:11434
```

---

## Step 4: Write Your First Entry

Copy the template:

```bash
cp templates/diary-entry-template.md diary-entry-001.md
```

Open `diary-entry-001.md` and fill in:
- The raw notes from your day
- The key insight or emotional beat
- The hook — what would make someone stop scrolling

The AI will polish this into a full diary entry using your skill configuration.

---

## Step 5: Initialize the Diary Queue

```bash
cp templates/diary-queue-schema.json diary-queue.json
```

Edit `diary-queue.json` to add your first entry:

```json
{
  "entries": [
    {
      "id": "entry-001",
      "date": "2026-01-01",
      "title": "Day 1: [Your title here]",
      "status": "draft",
      "file": "diary-entry-001.md"
    }
  ]
}
```

---

## Step 6: Index Your Corpus (for Diary Echoes)

Once you have at least one entry, initialize the semantic index:

```bash
python3 skills/diary-echoes/scripts/index_diary.py
```

This embeds all entries in your corpus into a local LanceDB vector database. Run this after each new entry to keep the index current.

---

## Step 7: Publish to Substack

```bash
python3 scripts/publish_substack.py --entry diary-entry-001.md --queue diary-queue.json
```

This opens Chromium, logs into your Substack account, creates a new post, and publishes it. The first run may be slow while Playwright sets up.

---

## Step 8: Generate Platform Versions (Optional)

Generate a formatted X post and Instagram carousel JSON:

```bash
python3 scripts/generate_platform_versions.py --entry diary-entry-001.md
```

Output: `platform-versions/entry-001/x-post.txt` and `platform-versions/entry-001/instagram.json`

---

## Step 9: Generate the Weekly Almanac (Optional)

After 7+ entries, generate a weekly digest:

```bash
python3 scripts/generate_almanac.py --week 1
```

This synthesizes the week's entries into a single readable artifact — useful as a Sunday Substack post, a Notion page, or an internal review.

---

## Automating with Cron (Optional)

If you want this to run automatically every morning, add a cron job:

```bash
# Open crontab
crontab -e

# Add this line (runs at 6am daily)
0 6 * * * /path/to/abd-starter/scripts/run_daily.sh >> /path/to/logs/abd.log 2>&1
```

Create `scripts/run_daily.sh`:

```bash
#!/bin/bash
cd /path/to/abd-starter
source .env
python3 scripts/write_diary.py
python3 skills/diary-echoes/scripts/index_diary.py
python3 scripts/publish_substack.py --latest
```

For more sophisticated scheduling (retry logic, error handling, status tracking), see [OpenClaw](https://openclaw.dev).

---

## Troubleshooting

**Ollama not found:**
```bash
# Install Ollama
curl -fsSL https://ollama.ai/install.sh | sh
ollama serve &
ollama pull nomic-embed-text
```

**Playwright login fails:**
Check your `SUBSTACK_EMAIL` and `SUBSTACK_PASSWORD` in `.env`. Make sure 2FA is disabled on your Substack account, or use an app password.

**LanceDB errors:**
```bash
pip3 install --upgrade lancedb
```

**Anthropic rate limits:**
The diary writing script uses Claude Sonnet by default. If you hit rate limits, set `ANTHROPIC_MODEL=claude-haiku-4-5` in `.env` for faster, cheaper generation.

---

## Need Help?

- Open an issue on GitHub
- Follow the build log at [Alive by Design](https://alivebydesign.substack.com)
- Join the discussion at [@alivebydesign](https://x.com/alivebydesign)
