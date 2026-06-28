# NexisGrow Daily LinkedIn Posts Pipeline

Complete automation for generating daily LinkedIn content for **NexisGrow** — India's trusted career growth platform for students, freshers, and job seekers.

**Brand line:** Naukri ki baat, NexisGrow ke saath.

Every run is governed by [`content-doctrine.md`](content-doctrine.md) and [`nexisgrow-brand.json`](nexisgrow-brand.json).

---

## What it generates (12 items/day)

| # | Output |
|---|--------|
| 1 | Hiring Radar post |
| 2 | Resume Clinic post |
| 3 | Skill Sprint post |
| 4 | Interview Vault post |
| 5 | Salary Decode post |
| 6 | Company Spotlight post |
| 7 | Founder Note post |
| 8 | Poll |
| 9 | Carousel idea |
| 10 | Infographic idea |
| 11 | Suggested hashtags |
| 12 | Best post to publish first |

Visual assets: **7-slide carousel PDF** + **1080×1080 infographic PNG** (NexisGrow red/white brand).

---

## Prerequisites

- **Node.js** ≥ 18
- **Python** 3.10+
- **Google Chrome** (or set `CHROME_PATH` in `.env`)
- **OpenRouter API key** for LLM generation

### `.env`

```
OPENROUTER_API_KEY=...
SLACK_BOT_TOKEN=...        # optional, for Slack delivery
SLACK_CHANNEL_ID=...       # optional
CHROME_PATH=...            # optional, Windows/Linux custom Chrome path
NEXISGROW_LLM_MODEL=...    # optional, default google/gemma-3-27b-it:free
```

### Install

```bash
cd carousel-routine && npm install
```

---

## Quick start

```bash
# Full pipeline (text + visuals)
python run_nexisgrow_daily.py

# Text posts only (no Chrome needed)
python run_nexisgrow_daily.py --text-only

# Full pipeline + Slack delivery
python run_nexisgrow_daily.py --slack
```

### Manual steps

```bash
python fetch_career_intel.py          # career_intel.json
python generate_all_content_gemini.py # linkedin_posts_YYYYMMDD.txt
python generate_carousel_today.py     # carousel HTML slides
python generate_infographic_today.py  # linkedin-infographic.html
node cap_infographic_today.cjs        # infographic PNG
node build_carousel.cjs               # carousel PDF
python send_to_slack.py               # optional Slack delivery
```

---

## Pipeline flow

```
Phase 1: fetch_career_intel.py
         → career_intel.json (companies, salaries, workforce news)

Phase 2: generate_all_content_gemini.py
         → linkedin_posts_YYYYMMDD.txt (12 content items)
         → carousel_data.json + infographic_data.json

Phase 3: generate_carousel_today.py + generate_infographic_today.py
         → HTML slides + infographic
         → cap_infographic_today.cjs + build_carousel.cjs
         → PNG + PDF assets

Phase 4: send_to_slack.py (optional)
         → delivers posts + assets to Slack

Phase 5: run_slack_to_linkedin.py (optional)
         → pulls batch from Slack → schedules 10 posts on LinkedIn
```

---

## Slack → LinkedIn auto-scheduling

After content is delivered to Slack, schedule a 5-day batch (2 posts/day IST) on the NexisGrow company page.

### Prerequisites

1. **agent-browser** with LinkedIn logged in:

```powershell
agent-browser --session-name linkedin_bot open "https://www.linkedin.com/company/109531422/admin/page-posts/published/?share=true"
```

2. Add to `.env`:

```
LINKEDIN_SCHEDULE_URL=https://www.linkedin.com/company/109531422/admin/page-posts/published/?share=true
```

### Run

```powershell
# Full flow: Slack download → schedule prep → LinkedIn
python run_slack_to_linkedin.py

# Or use local files (skip Slack download)
python run_slack_to_linkedin.py --local
```

See [`commands/slack-auto-scheduler.md`](commands/slack-auto-scheduler.md) for step-by-step details.

---

## Weekly content calendar

| Day | Primary pillar |
|-----|----------------|
| Monday | Hiring Radar |
| Tuesday | Resume Clinic |
| Wednesday | Skill Sprint |
| Thursday | Interview Vault |
| Friday | Salary Decode |
| Saturday | Company Spotlight |
| Sunday | Founder Note |

---

## Key files

| File | Purpose |
|------|---------|
| `content-doctrine.md` | Brand voice, pillars, CTAs, banned patterns |
| `nexisgrow-brand.json` | URLs, colors, hashtags, config |
| `nexisgrow_config.py` | Python brand config loader |
| `daily-linkedin-posts/SKILL.md` | Agent skill for content generation |
| `commands/linkedin-content.md` | Command spec for AI runs |
| `skills/nexisgrow-carousel/SKILL.md` | Carousel slide templates |
| `linkedin-infographic-template.html` | Infographic HTML template |
| `run_nexisgrow_daily.py` | Master orchestrator |
| `run_slack_to_linkedin.py` | Slack → LinkedIn scheduling orchestrator |
| `commands/slack-auto-scheduler.md` | Auto-scheduler command spec |

---

## NexisGrow links (used in CTAs)

- Jobs: https://nexisgrow.com/jobs
- Freshers: https://nexisgrow.com/jobs/freshers
- Resume Builder: https://nexisresume.nexisgrow.com/
- Certifications: https://getcertified.nexisgrow.com/
- WhatsApp: https://whatsapp.com/channel/0029VatAYQHK0IBs25IhrF06
- LinkedIn: https://www.linkedin.com/company/nexisgrowconnect/

---

## Brand colors

- Primary red: `#E30613`
- Dark gray: `#2C2C2C`
- Light gray: `#F5F5F5`
- Fonts: Poppins (headings) + Inter (body)

### Logo

1. Save your PNG to `assets/nexisgrow/logo.png`
2. Optional: adjust path in `nexisgrow-brand.json` → `"logo.path"`
3. Re-run the pipeline — logo shows on carousel slides and infographic footer

If no logo file exists, the text **NexisGrow** is used as fallback.

---

## Legacy Founders Wing files

Older Reddit/AI-news scripts (`generate_posts_via_openrouter.py`, `skills/linkedin-ai-news-engine/`, etc.) remain in the repo but are **not part of the NexisGrow pipeline**. Use `run_nexisgrow_daily.py` as the entry point.
