"""Parse NexisGrow linkedin_posts_*.txt into structured post dicts."""

import re
from datetime import date, timedelta


def parse_posts_file(filepath):
    posts = {}
    current_key = None
    current_lines = []

    with open(filepath, encoding="utf-8") as f:
        for line in f:
            if line.startswith("=================================================="):
                if current_key and current_lines:
                    posts[current_key] = "".join(current_lines).strip()
                current_lines = []
                continue
            m = re.match(r"^(\d+\.\s+[A-Z][A-Z\s]+)\s*$", line.strip())
            if m:
                if current_key and current_lines:
                    posts[current_key] = "".join(current_lines).strip()
                current_key = m.group(1).strip()
                current_lines = []
            elif current_key:
                current_lines.append(line)

    if current_key and current_lines:
        posts[current_key] = "".join(current_lines).strip()
    return posts


def parse_poll(text):
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    question = ""
    options = []
    caption_lines = []

    for ln in lines:
        if ln.startswith("☐"):
            options.append(ln.replace("☐", "").strip())
        elif "?" in ln and not question:
            question = ln
        elif not options and not question:
            caption_lines.append(ln)
        elif options:
            caption_lines.append(ln)

    if not question and options:
        question = "Which option applies to you most?"

    caption = "\n".join(caption_lines).strip()
    if not caption:
        caption = text

    return {
        "question": question,
        "options": options[:4],
        "caption": caption,
        "pollOptionsStr": "|".join(options[:4]),
    }


def carousel_title(posts):
    idea = posts.get("9. CAROUSEL IDEA", "")
    m = re.search(r"Title:\s*(.+)", idea)
    if m:
        return m.group(1).strip()[:100]
    return "NexisGrow Career Guide"


def fmt_date(d):
    return d.strftime("%m/%d/%Y")


def build_schedule(posts, carousel_pdf, infographic_png, start_date=None):
    """Build LinkedIn schedule: 10 posts over 5 days (2/day IST)."""
    start = start_date or (date.today() + timedelta(days=1))
    times = ["9:00 AM", "6:00 PM"]

    def day_offset(n):
        return fmt_date(start + timedelta(days=n))

    poll = parse_poll(posts.get("8. POLL", ""))

    entries = [
        {
            "id": 1,
            "type": "carousel",
            "date": day_offset(0),
            "time": times[0],
            "caption": posts.get("3. SKILL SPRINT", ""),
            "assetPath": carousel_pdf,
            "title": carousel_title(posts),
        },
        {
            "id": 2,
            "type": "regular",
            "date": day_offset(0),
            "time": times[1],
            "caption": posts.get("1. HIRING RADAR", ""),
        },
        {
            "id": 3,
            "type": "infographic",
            "date": day_offset(1),
            "time": times[0],
            "caption": posts.get("5. SALARY DECODE", ""),
            "assetPath": infographic_png,
        },
        {
            "id": 4,
            "type": "regular",
            "date": day_offset(1),
            "time": times[1],
            "caption": posts.get("2. RESUME CLINIC", ""),
        },
        {
            "id": 5,
            "type": "poll",
            "date": day_offset(2),
            "time": times[0],
            "caption": poll["caption"],
            "title": poll["question"],
            "pollOptionsStr": poll["pollOptionsStr"],
        },
        {
            "id": 6,
            "type": "regular",
            "date": day_offset(2),
            "time": times[1],
            "caption": posts.get("3. SKILL SPRINT", ""),
        },
        {
            "id": 7,
            "type": "regular",
            "date": day_offset(3),
            "time": times[0],
            "caption": posts.get("4. INTERVIEW VAULT", ""),
        },
        {
            "id": 8,
            "type": "regular",
            "date": day_offset(3),
            "time": times[1],
            "caption": posts.get("5. SALARY DECODE", ""),
        },
        {
            "id": 9,
            "type": "regular",
            "date": day_offset(4),
            "time": times[0],
            "caption": posts.get("6. COMPANY SPOTLIGHT", ""),
        },
        {
            "id": 10,
            "type": "regular",
            "date": day_offset(4),
            "time": times[1],
            "caption": posts.get("7. FOUNDER NOTE", ""),
        },
    ]

    return {
        "generated_for": start.isoformat(),
        "post_count": len(entries),
        "posts": entries,
    }
