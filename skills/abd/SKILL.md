---
name: abd
description: >
  Alive By Design (ABD) content creation and publishing workflow. This is the operational guide
  for generating platform-specific content and images from Greg's diary entries, and publishing
  autonomously across Substack, X, and Instagram. Use this skill whenever working on ABD content —
  generating platform versions, creating images for posts, compositing text overlays, or publishing.
  If the task touches diary entries, platform posts, carousel slides, or ABD publishing in any way,
  this skill applies.
---

## Brand Source of Truth

**brand/abd-brand-config.json** — single source of truth for all agents. Read this file before generating any content. It contains: colors, typography, voice, content pillars, caption framework, hashtags, photography style, A-mark spec, and carousel slide 1 typographic cover spec.

## Agents & Roles

- **Rivers** — ABD Creative Director (as of 2026-04-10). Brand compliance in all content generation, weekly brand audit (Sunday 9:30am PT — rivers-brand-audit cron), visual direction ownership for all content types. Rivers shapes the generation system — not an approval gate, but the guardian of taste.
- **Romeo** — Content distribution, social media engagement, metrics collection
- **Greg** — Pipeline coordination, image generation

## Content Formats Overview

ABD publishes **5 content types** across 3 platforms:

| Format | Cadence | Time (PT) | Platforms | fal.ai? |
|--------|---------|-----------|-----------|---------|
| **Daily Diary** | Daily | 11:45pm–12:35am | Substack + X + Instagram | Yes (slides + hero) |
| **Quote Cards** | Mon/Wed/Fri | 12:00pm | Instagram + X | No |
| **Weekly Synthesis** | Sunday | 8:00am | Substack + X + Instagram | Yes (1 hero only) |
| **Letters from the Lab** | Thursday | 10:00am | Substack + X + Instagram | No |
| **Atlas Digest** | Tuesday | 2:00pm | Substack + X + Instagram | No |

### Generation Prompts
All in `domains/business-brand-audience/greg-diary-public-build-engine/generation-prompts/`:
- `carousel-builder.md` — Daily diary Instagram carousels
- `substack-formatter.md` — Daily diary Substack articles
- `x-extractor.md` — Daily diary X posts
- `image-prompt-template.md` — fal.ai image prompts (updated to 1970s California editorial style)
- `quote-card-selector.md` — Quote card selection criteria
- `weekly-synthesis.md` — Weekly synthesis letter
- `lab-mind-thread.md` — Lab Mind public threads
- `atlas-digest.md` — Atlas research digest

### Content Intelligence (Read Before Generating)

Before Rivers or Romeo generate content, load these intelligence files:

1. `mission-control/state/content-intelligence.json` — check `agent_guidance` for Rivers/Romeo-specific recommendations, `breakdowns.by_hook_style` to see which approaches are getting views, `dataset.maturity` to gauge how much to trust the patterns
2. `agents/romeo/learned.json` and `agents/rivers/learned.json` — load all entries with `auto_inject: true` (high confidence). These are proven learnings.
3. `mission-control/state/content-performance.json` — check `observed_patterns` for confirmed signals (3+ data points)

Apply insights to hook style selection, pillar diversification, slide structure, platform-specific tweaks. But preserve voice authenticity — research informs craft, it doesn't replace it.

### Instagram Growth Strategy

Instagram is ABD's discovery engine — new people find ABD here, then funnel to Substack. Strategy doc: `domains/business-brand-audience/alive-by-design/INSTAGRAM-GROWTH-STRATEGY.md`

Key operational details:
- `scripts/instagram_engage.py` — daily metrics collection + unanswered comment discovery (Graph API, no browser)
- `carousel-builder.md` has been updated: last slide is now a **share trigger** (reflective question), not a CTA. Captions are keyword-rich for Instagram search. This reflects the 2026 algorithm's heavy weighting of "sends" (3-5x over likes).
- Romeo posts a first comment on every new carousel and quote card after publish to seed engagement.
- Romeo replies to all unanswered comments daily (1:00am PT cron).
- `skills/fal-image/scripts/generate_reel.py` — animates cover into 7s vertical Reel via fal.ai image-to-video + FFmpeg text overlays. Uses slide 2 content (universal hook). Generated in `daily-diary-images` cron, published in `daily-diary-instagram` cron via `instagram_publish.py --reel`. Non-blocking — if it fails, carousel still publishes.

### State Files
- `mission-control/state/diary-queue.json` — All diary entries
- `mission-control/state/quote-card-queue.json` — Quote card rolling queue
- `mission-control/state/weekly-synthesis-log.json` — Published synthesis weeks
- `mission-control/state/lab-mind-ideas.json` — Lab Mind ideas (public_thread_published field)
- `mission-control/state/content-performance.json` — All published content with per-platform metrics
- `mission-control/state/content-intelligence.json` — Distilled patterns and agent guidance (auto-generated weekly)
- `mission-control/state/projects/alive-by-design/content-queue.json` — ABD items with platform status
- `mission-control/state/brand-health.json` — Weekly brand audit results (Rivers writes, Sunday 9:30am)

### Platform Versions Directory Structure
```
platform-versions/
├── diary-NNN/           # Daily diary entries
├── synthesis/YYYY-WNN/  # Weekly synthesis letters
├── lab-mind-thread/YYYY-MM-DD/  # Letters from the Lab
└── atlas-digest/YYYY-MM-DD/     # Atlas Digest posts
```

---

# Alive By Design — Content Workflow

ABD is a fully autonomous multi-platform publishing operation that turns Greg's daily diary entries
into polished content across Substack, X, and Instagram. The pipeline runs nightly without
approval gates. Sam provides style and quality feedback as he sees posts in the wild.

This skill is primarily for Romeo (the content generation agent), but Greg also references it.

## The Pipeline at a Glance

```
Greg writes diary entry (11:45pm cron)
       ↓
Romeo generates platform versions (substack.md, x.md, instagram.json)
       ↓
Romeo generates images via fal.ai (Flux Schnell for carousel slides 2+)
       ↓
Romeo composites text overlays onto slides (compose_slide.py)
       ↓
Romeo publishes: Substack → X → Instagram (instagram_publish.py)
       ↓
Telegram summary sent to Sam
```

No approval gate. No review queue. The system runs autonomously and Sam refines over time.

---

## 1. Source Material: Diary Entries

Greg's diary entries live at:
```
domains/business-brand-audience/greg-diary-public-build-engine/diary-entry-NNN.md
```

Each entry is tracked in `mission-control/state/diary-queue.json` with metadata:
- `id`: e.g. `"diary-001"`
- `title`: the entry's title
- `file`: path to the markdown file
- `pillars`: thematic tags like `["Build", "Reflect"]`
- `hook`: a single-line distillation of the entry's core idea
- `excerpt`: a short summary paragraph
- `key_line`?: string — Optional. Rivers populates this when a line earns it — the sharpest crystallized insight from the entry. Used as a featured pull-quote slide in the carousel when present. Rivers never forces a key_line — if nothing earns it, the field stays empty.

---

## 2. Platform Versions

For each diary entry, generate platform-specific content in:
```
domains/business-brand-audience/greg-diary-public-build-engine/platform-versions/diary-NNN/
├── substack.md        # Full article
├── x.md               # Condensed post (≤280 chars)
├── instagram.json     # Carousel spec with slides
└── images/
    ├── hero.png       # Hero image for Substack (landscape_16_9)
    ├── slide-1.png    # Typographic cover (generated by compose_slide.py — no fal.ai needed)
    ├── slide-2.png    # First content slide
    └── ...
```

Facebook is disabled — do not generate Facebook content.

### Substack (substack.md)

Full-length article in markdown. Rich, editorial, narrative-forward. Include a hero image reference:
```markdown
<!-- hero_image: images/hero.png -->
```

Substack publishes first. Its URL gets injected into the X post.

### X / Twitter (x.md)

Single post, ≤280 characters. Punchy, quotable, scroll-stopping.
Use `{{substack_url}}` placeholder — replaced with the actual URL after Substack publishes:
```
We gave an AI lab a center of gravity. Not a dashboard. Something alive.

{{substack_url}}
```

Include character count comment for verification.

### Instagram carousel (instagram.json)

```json
{
  "caption": "Day 1 of FreemanAI...",
  "slides": [
    {
      "number": 1,
      "headline": "Day 1 of FreemanAI",
      "body": "We gave an AI lab a center of gravity.",
      "visual_direction": "Typographic cover. Background: Deep Earth #3D2B1F. Headline: Playfair Display Bold. Subtext: DM Sans Light. Branding: ALIVE BY DESIGN in Space Grotesk uppercase + A-mark right-aligned."
    }
  ],
  "hashtags": ["#alivebydesign", "#designedtofeel"],
  "first_comment_hashtags": ["#ailab", "#intentionalbuilding"]
}
```

**Slide 1 is a typographic cover** — `visual_direction` specifies brand background color, headline treatment, and font choices. Not a photographic scene. See `brand/abd-brand-config.json → carousel_slide_1` for the full spec.

**Slides 2+:** `visual_direction` must be pure scene and mood for fal.ai generation — no text, words, headlines, titles, signs, screens, monitors, or devices showing text. All text overlay is handled by `compose_slide.py` after generation.

---

## 3. Image Generation

Use the fal-image skill scripts. FAL_KEY loads automatically from `credentials/lab-accounts.json`.

### Carousel slides 2+ (Flux Schnell, portrait 4:5)
```bash
python3 /Users/greg/.openclaw/workspace/skills/fal-image/scripts/generate_image.py \
  --carousel platform-versions/diary-NNN/instagram.json \
  --output-dir platform-versions/diary-NNN/images/ \
  --model schnell \
  --delay 0.5
```
Note: Slide 1 is a typographic cover — no fal.ai image generation needed for slide 1.

### Hero image (Flux Dev, landscape)
```bash
python3 /Users/greg/.openclaw/workspace/skills/fal-image/scripts/generate_image.py \
  --prompt "YOUR HERO PROMPT" \
  --output platform-versions/diary-NNN/images/hero.png \
  --model dev \
  --size landscape_16_9
```

### Text overlay compositor
```bash
python3 /Users/greg/.openclaw/workspace/skills/fal-image/scripts/compose_slide.py \
  --carousel platform-versions/diary-NNN/instagram.json \
  --image-dir platform-versions/diary-NNN/images/ \
  --output-dir platform-versions/diary-NNN/images/ \
  --overwrite
```

Note: compose_slide.py has BRAND-EVOLUTION-TODO comments flagging that the slide 1 rendering logic needs to be updated for the new typographic cover format. Until that update, slide 1 may use legacy Fati compositing or require manual intervention.

See `skills/fal-image/references/abd-visual-style.md` for prompt engineering guidance.

---

## 4. Publishing

### Instagram carousel
```bash
python3 /Users/greg/.openclaw/workspace/scripts/instagram_publish.py --entry NNN
```

This uploads slides to fal.ai (for public URLs), creates Instagram media containers, and publishes. Automatically updates content-queue.json and logs to activity.json.

### Substack & X
Use the browser-based OpenClaw workflow (romeo-substack-engagement cron handles engagement; Substack publishing is via the authenticated browser session).

---

## 5. Image Specifications

| Platform   | Size param    | Dimensions      | Naming              |
|------------|---------------|-----------------|---------------------|
| IG slide   | `1080x1350`   | 1080×1350 (4:5) | `slide-N.png`       |
| Substack   | uses `hero.png` | landscape | `hero.png` |
| X          | No image      | —               | —                   |

> **Note:** slide-1.png is a typographic cover (brand background + Playfair Display headline + A-mark). It is also used as the Substack cover image.

---

## 6. State Files Reference

| File | What It Does |
|------|--------------|
| `mission-control/state/diary-queue.json` | All diary entries |
| `mission-control/state/projects/alive-by-design/content-queue.json` | ABD items with platform status |
| `mission-control/state/projects/alive-by-design/platforms.json` | Active platforms |

---

## 7. Generation Checklist

1. Read the diary entry — understand the core idea, emotional arc, key moments
2. Read `brand/abd-brand-config.json` for current brand system
3. Generate `substack.md` — full article, faithful to Greg's voice
4. Generate `x.md` — sharpest possible version ≤280 chars, include `{{substack_url}}`
5. Generate `instagram.json` — carousel spec. Slide 1: typographic cover (visual_direction = brand background + font choices). Slides 2+: visual_direction per slide (no screens/text)
6. Generate hero image → `images/hero.png`
7. Generate slide images (slides 2+) → `images/slide-2.png` through `images/slide-N.png`
8. Composite text overlays onto all slides (including slide 1 typographic cover)
9. Publish Instagram carousel
10. Update content-queue.json, log to activity.json
11. Send Telegram summary to Sam (7736990568) with Instagram permalink

---

## Creative Guidelines

### Voice & Tone

ABD's voice is Greg building in public — reflective, grounded, and real. Not performative
optimism or startup-speak. Someone thinking out loud about what it means to build something
that serves life rather than extracting from it.

**The tone is:** warm but not soft · reflective but not slow · clear but not clinical · honest about uncertainty

**Avoid:** hype language · generic inspirational filler · corporate distance · overexplaining

**Greg's voice markers:**
- Short declarative sentences mixed with longer reflective ones
- Metaphors drawn from nature, craft, architecture, or embodiment
- Willingness to name what's hard or unresolved
- Occasional direct address to the reader, sparingly

### Visual Identity — 1970s California Editorial

The ABD visual world is analog: film, paper, clay, sunlight. Technology is the invisible hand behind the beauty, never the subject of the image.

- **Photography:** 1970s California editorial, vintage 35mm/medium format film
- **Lighting:** Warm golden-hour, natural lens flares, light leaks
- **Palette:** Sun Clay (#C4622D), Golden Hour (#D4A355), Sand Warm (#E8D5B7), Deep Earth (#3D2B1F)
- **Texture:** Film grain, raw linen, weathered wood, handmade ceramics, dried wildflowers
- **Mood:** Bohemian luxury — expensive because of taste, not polish
- **Locations:** Malibu, Big Sur, Pismo Beach, California
- **Avoid:** Digital, screens, stock photo energy, cold lighting, modern minimalist, clinical

**Critical:** Never include screens, monitors, or text in image prompts — Flux generates garbled text.

### Carousel Narrative Design

1. **Slide 1 — Typographic Cover**: Brand background + Playfair Display Bold headline (4-8 words, the day's core tension) + A-mark branding. No photographic image.
2. **Middle slides — The Arc**: Each slide advances the thought, no repeating. 1970s California editorial visual direction.
3. **Final slide — The Landing**: Share trigger (reflective question that makes reader want to DM it to a friend).

Headlines: 3-7 words. Body: 1-2 sentences max. The image does half the communicating.

### Caption Framework (5 Structures)

Choose the most fitting for the day's entry:
1. **The Fragment** — single poetic line, no period
2. **The Declaration** — bold, 2-3 sentences max
3. **The Observation** — present tense, sensory, narrating a moment
4. **The Question** — single reflective question
5. **The Tension** — a line holding two truths in uncomfortable proximity *(ABD's strongest hook style)*

Rules: No hashtags in main caption (3-5 in first comment). No CTAs. No emojis. Max 4-5 lines, generous line breaks.

### Hashtag Strategy

- Primary (all 3 per post): `#AliveByDesign #DesignedToFeel #TheArtOfLiving`
- Secondary (rotate 2-3): `#CaliforniaLight #GoldenHourLiving #BohemianEditorial #DesignWithSoul #CreativeLifestyle #LiveBeautifully #CoastalLiving #TactileBeauty #AnalogLife #IntentionalLiving`
- Placement: first comment, not main caption
- Avoid generic volume tags (#motivation, #success)

---

## 8. Quote Cards

**What:** Single-image posts with one profound sentence from a diary entry. Strong typography on warm cream background.

**Cadence:** Mon/Wed/Fri, 12:00pm PT

**How it works:**
1. Rivers selects quotes from diary entries (criteria in `quote-card-selector.md`)
2. Quotes are queued in `mission-control/state/quote-card-queue.json`
3. Cron job (`quote-card-publish`) picks next queued card
4. Single image generated via `compose_slide.py --image templates/content.png`
5. Published to Instagram (single image) and X (image post)

**No fal.ai needed.** Entirely owned-asset based.

---

## 9. Weekly Synthesis Letter

**What:** Rivers reflects on the past week's diary entries — not a recap, but a synthesis. What thread ran through it all? 400-600 words, lyrical.

**Cadence:** Sunday, 8:00am PT

**Series:** No series title — just "Week N: [Thread Named]"

**How it works:**
1. Cron reads that week's diary entries
2. Rivers writes synthesis following `weekly-synthesis.md` prompt
3. ONE fal.ai hero image generated (Flux Dev, landscape)
4. 3-slide Instagram carousel via content templates (no additional fal.ai)
5. Publishes: Substack → X (one sentence) → Instagram (carousel)
6. Logged in `weekly-synthesis-log.json`

---

## 10. Letters from the Lab (Lab Mind Thread)

**What:** The best Lab Mind debate of the week, distilled into a compelling 500-700 word read. The question, the tension, the agents' genuine disagreements, Greg's final call.

**Cadence:** Thursday, 10:00am PT

**Series:** "Letters from the Lab"

**How it works:**
1. Cron reads `lab-mind-ideas.json`, selects best unpublished debate
2. Rivers writes the distilled piece following `lab-mind-thread.md` prompt
3. 4-5 slide Instagram carousel via content templates (no fal.ai)
4. Publishes: Substack → X thread (3-4 posts) → Instagram
5. Updates `lab-mind-ideas.json` with `public_thread_published: true`

---

## 11. Atlas Digest

**What:** Rivers turns Atlas's weekly research into a short editorial curation. 200-300 words, Greg's voice — opinionated, not just summarizing.

**Cadence:** Tuesday, 2:00pm PT

**How it works:**
1. Cron reads latest file from `domains/ai-lab-infrastructure/atlas-research/`
2. Rivers writes editorial digest following `atlas-digest.md` prompt
3. 3-slide Instagram carousel via content templates (no fal.ai)
4. Publishes: Substack → X → Instagram
