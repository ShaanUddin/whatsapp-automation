# Slack → LinkedIn Auto-Scheduler (NexisGrow)

Pull the latest content batch from Slack and schedule 10 posts on the NexisGrow LinkedIn company page (5 days, 2 posts/day IST).

## Prerequisites

1. **agent-browser** with a logged-in LinkedIn session:

```powershell
agent-browser --session-name linkedin_bot open "https://www.linkedin.com/company/109531422/admin/page-posts/published/?share=true"
```

2. **`.env`** keys:

```
SLACK_BOT_TOKEN=xoxb-...
SLACK_CHANNEL_ID=C0BD7EFDFC3
LINKEDIN_SCHEDULE_URL=https://www.linkedin.com/company/109531422/admin/page-posts/published/?share=true
```

Slack bot scopes: `chat:write`, `files:write`, `channels:history`, `files:read`

## One-command run

```powershell
python run_slack_to_linkedin.py
```

## Step-by-step

```powershell
python check_slack_for_posts.py          # downloads txt + PDF + PNG to slack_downloads/
python prepare_nexisgrow_schedule.py     # writes nexisgrow_schedule.json
node schedule_nexisgrow_posts.cjs        # browser automation
```

## Local mode (skip Slack)

Use when files are already on disk from a daily run:

```powershell
python run_slack_to_linkedin.py --local
```

## Schedule layout

| Day | 9:00 AM | 6:00 PM |
|-----|---------|---------|
| 1 | Carousel (Skill Sprint + PDF) | Hiring Radar |
| 2 | Infographic (Salary Decode + PNG) | Resume Clinic |
| 3 | Poll | Skill Sprint |
| 4 | Interview Vault | Salary Decode |
| 5 | Company Spotlight | Founder Note |

## Deduplication

`scheduled_history.json` stores Slack file IDs for batches already scheduled. A batch is marked only after all posts schedule successfully.
