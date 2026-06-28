# NexisGrow LinkedIn Automation Pipeline

End-to-end automation for **NexisGrow** — India's career growth platform for students, freshers, and job seekers.

**Tagline:** Naukri ki baat, NexisGrow ke saath.

This repo generates daily LinkedIn content (text, carousel PDF, infographic PNG), delivers it to Slack, and can auto-schedule posts on the **NexisGrow LinkedIn company page** via browser automation.

---

## Table of contents

1. [What this pipeline does](#what-this-pipeline-does)
2. [Architecture overview](#architecture-overview)
3. [Prerequisites](#prerequisites)
4. [Installation](#installation)
5. [Environment setup (.env)](#environment-setup-env)
6. [How to get API keys](#how-to-get-api-keys)
7. [Slack bot setup](#slack-bot-setup)
8. [LinkedIn scheduling setup](#linkedin-scheduling-setup)
9. [Daily workflow](#daily-workflow)
10. [LinkedIn schedule layout](#linkedin-schedule-layout)
11. [Project structure](#project-structure)
12. [Configuration & branding](#configuration--branding)
13. [Troubleshooting](#troubleshooting)
14. [Security notes](#security-notes)

---

## What this pipeline does

Each run produces **12 content items**:

| # | Output | Used on LinkedIn? |
|---|--------|-------------------|
| 1 | Hiring Radar | Yes (text post) |
| 2 | Resume Clinic | Yes (text post) |
| 3 | Skill Sprint | Yes (carousel caption + PDF) |
| 4 | Interview Vault | Yes (text post) |
| 5 | Salary Decode | Yes (infographic caption + PNG) |
| 6 | Company Spotlight | Yes (text post) |
| 7 | Founder Note | Yes (text post) |
| 8 | Poll | Yes (LinkedIn poll) |
| 9 | Carousel idea | Metadata for PDF title |
| 10 | Infographic idea | Metadata for PNG |
| 11 | Suggested hashtags | Reference |
| 12 | Best post to publish first | Reference |

**Visual assets:**
- 7-slide carousel → `linkedin-carousel-YYYY-MM-DD.pdf`
- 1080×1080 infographic → `linkedin-infographic-YYYYMMDD.png`

**Scheduling:** 10 posts are spread over **5 days** (2 per day at 9:00 AM and 6:00 PM in your LinkedIn account timezone).

Brand voice and rules live in [`content-doctrine.md`](content-doctrine.md) and [`nexisgrow-brand.json`](nexisgrow-brand.json).

---

## Architecture overview

```mermaid
flowchart LR
  subgraph generate [Content generation]
    A[fetch_career_intel.py] --> B[generate_all_content_gemini.py]
    B --> C[generate_carousel_today.py]
    B --> D[generate_infographic_today.py]
    C --> E[build_carousel.cjs]
    D --> F[cap_infographic_today.cjs]
  end

  subgraph deliver [Delivery]
    G[send_to_slack.py]
  end

  subgraph schedule [LinkedIn scheduling]
    H[check_slack_for_posts.py]
    I[prepare_nexisgrow_schedule.py]
    J[schedule_nexisgrow_posts.cjs]
  end

  B --> G
  E --> G
  F --> G
  G --> H
  H --> I
  I --> J
```

**Entry points:**

| Command | Purpose |
|---------|---------|
| `python run_nexisgrow_daily.py` | Generate content + assets |
| `python run_nexisgrow_daily.py --slack` | Generate + send to Slack |
| `python run_slack_to_linkedin.py --local` | Schedule on LinkedIn from local files |
| `python run_slack_to_linkedin.py` | Pull from Slack → schedule on LinkedIn |

---

## Prerequisites

| Tool | Version | Required for |
|------|---------|--------------|
| **Python** | 3.10+ | Content generation, Slack |
| **Node.js** | 18+ | Carousel PDF, infographic PNG, LinkedIn scheduler |
| **Google Chrome** | Latest | Puppeteer screenshots & LinkedIn automation |
| **Git** | Any | Clone repo |

**Optional:**
- [agent-browser](https://www.npmjs.com/package/agent-browser) — CLI helper for LinkedIn login debugging
- OpenRouter account — LLM content generation (required)

---

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/ShaanUddin/linkedIn-automation.git
cd linkedIn-automation
```

### 2. Install Node dependencies

```bash
cd carousel-routine
npm install
cd ..
```

Puppeteer (bundled under `carousel-routine/node_modules`) is used for infographic screenshots and LinkedIn browser automation.

### 3. Create your environment file

```bash
# Windows
copy .env.example .env

# macOS / Linux
cp .env.example .env
```

Edit `.env` with your keys (see sections below). **Never commit `.env` to Git** — it is listed in `.gitignore`.

### 4. Add the NexisGrow logo (optional)

1. Save your logo PNG to `assets/nexisgrow/logo.png`
2. Or update the path in `nexisgrow-brand.json` → `"logo.path"`
3. Logo appears on carousel slides and infographic footer

---

## Environment setup (.env)

Copy from [`.env.example`](.env.example):

```env
# Required — content generation
OPENROUTER_API_KEY=

# Optional — Slack delivery
SLACK_BOT_TOKEN=
SLACK_CHANNEL_ID=

# Optional — override default free LLM model
NEXISGROW_LLM_MODEL=

# Optional — custom Chrome path (Windows example)
CHROME_PATH=C:\Program Files\Google\Chrome\Application\chrome.exe

# Required for LinkedIn auto-scheduling
LINKEDIN_EMAIL=
LINKEDIN_PASSWORD=
LINKEDIN_SCHEDULE_URL=https://www.linkedin.com/company/109531422/admin/page-posts/published/?share=true
LINKEDIN_ADMIN_URL=https://www.linkedin.com/company/109531422/admin/dashboard/
```

| Variable | Required? | Description |
|----------|-----------|-------------|
| `OPENROUTER_API_KEY` | **Yes** | Powers all LLM content generation |
| `SLACK_BOT_TOKEN` | For Slack | Bot token starting with `xoxb-` |
| `SLACK_CHANNEL_ID` | For Slack | Channel ID starting with `C` |
| `NEXISGROW_LLM_MODEL` | No | Default: `google/gemma-4-31b-it:free` |
| `CHROME_PATH` | No | Only if Chrome is not in default location |
| `LINKEDIN_EMAIL` | For scheduling | Account with NexisGrow page admin access |
| `LINKEDIN_PASSWORD` | For scheduling | LinkedIn password for that account |
| `LINKEDIN_SCHEDULE_URL` | For scheduling | Company page composer URL (see below) |
| `LINKEDIN_ADMIN_URL` | No | Admin dashboard URL |

---

## How to get API keys

### OpenRouter (required)

OpenRouter routes requests to free/cheap LLM models used by `generate_all_content_gemini.py`.

1. Go to [https://openrouter.ai](https://openrouter.ai)
2. Sign up / log in
3. Open **Keys** → **Create Key**
4. Copy the key (starts with `sk-or-v1-...`)
5. Paste into `.env`:
   ```env
   OPENROUTER_API_KEY=sk-or-v1-your-key-here
   ```

**Default model:** `google/gemma-4-31b-it:free` (no credit card needed for free models).

**Override model (optional):**
```env
NEXISGROW_LLM_MODEL=meta-llama/llama-3.3-70b-instruct:free
```

The script automatically tries fallback models if the primary one is unavailable.

**Verify it works:**
```bash
python fetch_career_intel.py
python generate_all_content_gemini.py
```
You should see `linkedin_posts_YYYYMMDD.txt` created in the project root.

---

### Slack (optional — for delivery & scheduling trigger)

Used by `send_to_slack.py` and `check_slack_for_posts.py`.

#### Step 1: Create a Slack app

1. Go to [https://api.slack.com/apps](https://api.slack.com/apps)
2. **Create New App** → **From scratch**
3. Name it (e.g. `NexisGrow Content Bot`) and pick your workspace

#### Step 2: Add bot scopes

Under **OAuth & Permissions** → **Bot Token Scopes**, add:

| Scope | Why |
|-------|-----|
| `chat:write` | Send text messages |
| `files:write` | Upload PDF/PNG/txt files |
| `channels:history` | Read channel for scheduling download |
| `files:read` | Read uploaded files |

#### Step 3: Install app to workspace

1. **Install App** → **Install to Workspace**
2. Copy the **Bot User OAuth Token** (`xoxb-...`)
3. Add to `.env`:
   ```env
   SLACK_BOT_TOKEN=xoxb-your-token-here
   ```

#### Step 4: Create channel & invite bot

1. Create a channel (e.g. `#linkedin-content`)
2. Invite the bot: `/invite @NexisGrow Content Bot`
3. Get channel ID:
   - Right-click channel → **View channel details** → scroll to bottom for ID  
   - Or open channel in browser — ID is in the URL after `/archives/`
4. Add to `.env`:
   ```env
   SLACK_CHANNEL_ID=C0BD7EFDFC3
   ```

#### Step 5: Test Slack delivery

```bash
python run_nexisgrow_daily.py --slack
```

Check your Slack channel for 12 text messages + 3 file uploads (txt, PDF, PNG).

---

### LinkedIn (required for auto-scheduling only)

You need an account with **Content Admin** or **Super Admin** access on the NexisGrow company page.

**Important URLs** (use company ID `109531422`, not the public vanity URL):

| Purpose | URL |
|---------|-----|
| Admin dashboard | https://www.linkedin.com/company/109531422/admin/dashboard/ |
| Post composer (schedule here) | https://www.linkedin.com/company/109531422/admin/page-posts/published/?share=true |
| Public page | https://www.linkedin.com/company/nexisgrowconnect/ |

**Verify access:** Log in manually and open the admin dashboard URL. If it loads (not "unavailable"), your account can schedule posts.

Add credentials to `.env`:
```env
LINKEDIN_EMAIL=your-admin@gmail.com
LINKEDIN_PASSWORD=your-password
LINKEDIN_SCHEDULE_URL=https://www.linkedin.com/company/109531422/admin/page-posts/published/?share=true
```

> **Note:** Job-posting permissions alone are not enough — you need **page content admin** access.

---

## Slack bot setup

Quick checklist:

- [ ] Slack app created with scopes: `chat:write`, `files:write`, `channels:history`, `files:read`
- [ ] Bot installed to workspace, token in `.env`
- [ ] Bot invited to `#linkedin-content` (or your channel)
- [ ] `SLACK_CHANNEL_ID` set in `.env`
- [ ] Test: `python send_to_slack.py` after a content run

---

## LinkedIn scheduling setup

LinkedIn has no public API for scheduling company page posts. This repo uses **Puppeteer browser automation** (same approach as a logged-in user clicking Schedule).

### Step 1: Install agent-browser (optional but helpful)

```bash
npm install -g agent-browser
agent-browser install
```

### Step 2: Log in and keep browser open

**Option A — automated login script:**

```powershell
# Terminal 1 — keeps Chrome open on port 9222
node login_linkedin.cjs
```

Reads `LINKEDIN_EMAIL` and `LINKEDIN_PASSWORD` from `.env`.

**Option B — manual login via agent-browser:**

```powershell
agent-browser --cdp 9222 open "https://www.linkedin.com/login"
# Fill credentials in the browser window
# Complete any 2FA / security checkpoint LinkedIn shows
```

If LinkedIn shows a security checkpoint, complete it in the browser — the script waits up to 5 minutes.

### Step 3: Verify company page access

Navigate to:
```
https://www.linkedin.com/company/109531422/admin/page-posts/published/?share=true
```

You should see the NexisGrow admin **Page posts** view with a **Start a post** composer.

### Step 4: Run the scheduler

**From local files (recommended first time):**

```powershell
python run_slack_to_linkedin.py --local
```

**From Slack (after content was delivered there):**

```powershell
python run_slack_to_linkedin.py
```

This runs:
1. `check_slack_for_posts.py` — downloads txt + PDF + PNG from Slack (skipped with `--local`)
2. `prepare_nexisgrow_schedule.py` — builds `nexisgrow_schedule.json`
3. `schedule_nexisgrow_posts.cjs` — schedules all 10 posts in Chrome

**Test with one post first:**

```powershell
node schedule_nexisgrow_posts.cjs --test
```

Schedules a single dummy text post far in the future on your profile (test mode). Delete it from LinkedIn → Scheduled posts afterward.

**Resume if interrupted:**

```powershell
node schedule_nexisgrow_posts.cjs --from=3
```

Skips posts 1–2 and continues from post 3.

### Step 5: Confirm scheduled posts

On LinkedIn admin → **Page posts** → **Scheduled**, or click **View scheduled posts** after each successful run.

---

## Daily workflow

### Full daily run (recommended)

```bash
# 1. Generate everything + send to Slack
python run_nexisgrow_daily.py --slack

# 2. Schedule on LinkedIn (browser must be logged in)
python run_slack_to_linkedin.py --local
```

### Text-only (no Chrome needed)

```bash
python run_nexisgrow_daily.py --text-only
```

Skips carousel PDF and infographic PNG generation.

### Manual step-by-step

```bash
python fetch_career_intel.py           # → career_intel.json
python generate_all_content_gemini.py  # → linkedin_posts_YYYYMMDD.txt
python generate_carousel_today.py        # → HTML slides
python generate_infographic_today.py     # → linkedin-infographic.html
node cap_infographic_today.cjs           # → linkedin-infographic-YYYYMMDD.png
node build_carousel.cjs                  # → carousel PDF
python send_to_slack.py                  # → Slack delivery
python prepare_nexisgrow_schedule.py --local
node schedule_nexisgrow_posts.cjs
```

### Output files (generated locally, gitignored)

| File | Description |
|------|-------------|
| `linkedin_posts_YYYYMMDD.txt` | All 12 content items |
| `career_intel.json` | Hiring/salary research context |
| `carousel_data.json` | Carousel slide content |
| `infographic_data.json` | Infographic content |
| `linkedin-infographic-YYYYMMDD.png` | Branded infographic image |
| `carousel-routine/output/.../linkedin-carousel-YYYY-MM-DD.pdf` | Carousel PDF |
| `nexisgrow_schedule.json` | Parsed schedule for LinkedIn automation |
| `scheduled_history.json` | Tracks Slack batches already scheduled |

---

## LinkedIn schedule layout

When you run the scheduler, **Day 1 starts tomorrow** (relative to when you run `prepare_nexisgrow_schedule.py`).

| Day | 9:00 AM | 6:00 PM |
|-----|---------|---------|
| 1 | Carousel PDF (Skill Sprint caption) | Hiring Radar (text) |
| 2 | Infographic PNG (Salary Decode caption) | Resume Clinic (text) |
| 3 | Poll | Skill Sprint (text) |
| 4 | Interview Vault (text) | Salary Decode (text) |
| 5 | Company Spotlight (text) | Founder Note (text) |

Times use your **LinkedIn account timezone** (typically IST if you're in India).

---

## Project structure

```
linkedIn-automation/
├── run_nexisgrow_daily.py          # Main content orchestrator
├── run_slack_to_linkedin.py        # Slack → LinkedIn orchestrator
├── fetch_career_intel.py           # RSS + seed career data
├── generate_all_content_gemini.py  # LLM content (OpenRouter)
├── generate_carousel_today.py      # Carousel HTML slides
├── generate_infographic_today.py   # Infographic HTML
├── build_carousel.cjs              # HTML → PDF
├── cap_infographic_today.cjs       # HTML → PNG screenshot
├── send_to_slack.py                # Slack delivery
├── check_slack_for_posts.py        # Download batch from Slack
├── prepare_nexisgrow_schedule.py   # Build schedule JSON
├── parse_nexisgrow_posts.py        # Parse txt → schedule entries
├── schedule_nexisgrow_posts.cjs    # Browser scheduling loop
├── login_linkedin.cjs              # Open Chrome + login
├── lib/
│   ├── schedule_helpers.cjs        # Puppeteer + browser connect
│   └── schedule_one_post.cjs       # Schedule one post (text/pdf/png/poll)
├── nexisgrow-brand.json            # Brand URLs, colors, hashtags
├── nexisgrow_config.py             # Python brand loader
├── content-doctrine.md             # Voice, pillars, banned patterns
├── linkedin-infographic-template.html
├── assets/nexisgrow/logo.png       # Brand logo
├── carousel-routine/               # Puppeteer + npm deps
├── commands/                       # Agent command specs
├── daily-linkedin-posts/SKILL.md   # AI skill for content gen
├── skills/nexisgrow-carousel/      # Carousel templates
├── .env.example                    # Template (safe to commit)
└── .gitignore                      # Excludes .env, secrets, outputs
```

---

## Configuration & branding

### Weekly content pillars

| Day | Pillar |
|-----|--------|
| Monday | Hiring Radar |
| Tuesday | Resume Clinic |
| Wednesday | Skill Sprint |
| Thursday | Interview Vault |
| Friday | Salary Decode |
| Saturday | Company Spotlight |
| Sunday | Founder Note |

### Brand colors

| Name | Hex |
|------|-----|
| Primary red | `#E30613` |
| Dark gray | `#2C2C2C` |
| Light gray | `#F5F5F5` |
| White | `#FFFFFF` |

Fonts: **Poppins** (headings), **Inter** (body)

### NexisGrow links (used in post CTAs)

- Jobs: https://nexisgrow.com/jobs
- Freshers: https://nexisgrow.com/jobs/freshers
- Resume Builder: https://nexisresume.nexisgrow.com/
- Certifications: https://getcertified.nexisgrow.com/
- WhatsApp Channel: https://whatsapp.com/channel/0029VatAYQHK0IBs25IhrF06
- LinkedIn: https://www.linkedin.com/company/nexisgrowconnect/

Edit URLs in `nexisgrow-brand.json` if they change.

---

## Troubleshooting

### `OPENROUTER_API_KEY not found in .env`

Copy `.env.example` to `.env` and add your OpenRouter key.

### OpenRouter model unavailable / 429 rate limit

The script tries fallback models automatically. Wait a few minutes and retry, or set a different model:
```env
NEXISGROW_LLM_MODEL=qwen/qwen3-next-80b-a3b-instruct:free
```

### Slack `channel_not_found`

- Verify `SLACK_CHANNEL_ID` is correct
- Invite the bot to the channel: `/invite @YourBotName`

### Slack `missing_scope`

Add missing scopes in Slack app settings → reinstall app → update `SLACK_BOT_TOKEN`.

### LinkedIn `company/unavailable`

Wrong URL or account lacks admin access. Use:
```
https://www.linkedin.com/company/109531422/admin/page-posts/published/?share=true
```
Not the vanity URL `nexisgrowconnect/admin/...`.

### LinkedIn security checkpoint

Complete verification manually in the Chrome window opened by `login_linkedin.cjs`, then rerun the scheduler.

### `No browser session found` / port 9222

Start the login script first in a separate terminal:
```powershell
node login_linkedin.cjs
```
Keep it running while `schedule_nexisgrow_posts.cjs` executes.

### `composer editor did not close` but post was scheduled

Check LinkedIn → Scheduled posts. If the green **Post scheduled** toast appeared, the post succeeded. The script now detects that toast.

### Puppeteer / Chrome errors on Windows

Set explicit Chrome path:
```env
CHROME_PATH=C:\Program Files\Google\Chrome\Application\chrome.exe
```

---

## Security notes

- **Never commit `.env`** — it contains API keys and LinkedIn credentials
- **Never share bot tokens or API keys** in chat, issues, or screenshots
- `.gitignore` excludes `.env`, `.linkedin-profile/` (browser cookies), and generated outputs
- Rotate Slack bot token and LinkedIn password if they were ever exposed
- Use a dedicated LinkedIn admin account for automation, not your personal profile if possible

---

## Legacy files

Older scripts from a previous project (Founders Wing / Reddit / AI-news) remain in the repo but are **not part of the NexisGrow pipeline**. Always use:

- `run_nexisgrow_daily.py` — content generation
- `run_slack_to_linkedin.py` — LinkedIn scheduling

---

## License & support

Built for [NexisGrow](https://nexisgrow.com). For issues, open a GitHub issue on [ShaanUddin/linkedIn-automation](https://github.com/ShaanUddin/linkedIn-automation).
