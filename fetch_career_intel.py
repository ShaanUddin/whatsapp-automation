"""
Fetch career market intelligence for NexisGrow daily content generation.
Saves career_intel.json with hiring trends, companies, and research context.
"""

import json
import os
import ssl
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
OUTPUT_PATH = os.path.join(ROOT, "career_intel.json")

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

# RSS feeds with career/hiring relevance (public feeds; best-effort fetch)
RSS_SOURCES = [
    {
        "name": "Indeed Hiring Lab",
        "url": "https://www.hiringlab.org/feed/",
        "category": "hiring_reports",
    },
    {
        "name": "LinkedIn Economic Graph",
        "url": "https://economicgraph.linkedin.com/blog/rss.xml",
        "category": "workforce_trends",
    },
]

# Static seed data when RSS fails — realistic India career context
SEED_COMPANIES_HIRING = [
    {"company": "TCS", "roles": ["Software Engineer", "Business Analyst", "Support"], "cities": ["Bangalore", "Pune", "Noida"]},
    {"company": "Infosys", "roles": ["Java Developer", "Testing", "Operations"], "cities": ["Hyderabad", "Mumbai", "Chennai"]},
    {"company": "Accenture", "roles": ["Associate Software Engineer", "HR", "Sales"], "cities": ["Bangalore", "Gurgaon", "Pune"]},
    {"company": "Wipro", "roles": ["Full Stack", "Data Analyst", "BPO"], "cities": ["Bangalore", "Hyderabad", "Noida"]},
    {"company": "Capgemini", "roles": ["Software Testing", "Digital Marketing", "Finance"], "cities": ["Pune", "Mumbai", "Bangalore"]},
    {"company": "Deloitte", "roles": ["Analyst", "Consulting", "Audit"], "cities": ["Delhi NCR", "Bangalore", "Hyderabad"]},
    {"company": "Amazon", "roles": ["Operations", "SDE", "Customer Support"], "cities": ["Bangalore", "Hyderabad", "Chennai"]},
    {"company": "HCL", "roles": ["Software Engineer", "Network Support", "HR"], "cities": ["Noida", "Lucknow", "Chennai"]},
]

SEED_ROADMAPS = [
    "Data Analyst", "Software Testing", "Java Developer", "Digital Marketing",
    "HR Executive", "Sales Executive", "Cybersecurity Analyst", "Finance Fresher",
]

SEED_SALARY_INSIGHTS = [
    {"role": "Data Analyst", "range_lpa": "3.5–7", "city": "Bangalore"},
    {"role": "Software Tester", "range_lpa": "3–5.5", "city": "Pune"},
    {"role": "Digital Marketing", "range_lpa": "2.5–5", "city": "Delhi NCR"},
    {"role": "HR Executive", "range_lpa": "2.5–4.5", "city": "Mumbai"},
    {"role": "Sales/BDE", "range_lpa": "3–6", "city": "Hyderabad"},
]

PILLAR_TOPICS = {
    "monday": ["companies hiring freshers this week", "off-campus drives", "internship alerts", "walk-in interviews"],
    "tuesday": ["ATS resume mistakes", "resume keywords by role", "fresher resume structure"],
    "wednesday": ["data analyst roadmap", "software testing roadmap", "digital marketing roadmap"],
    "thursday": ["tell me about yourself", "HR interview questions", "salary expectation answers"],
    "friday": ["fresher salary by role", "salary by city", "skills that increase pay"],
    "saturday": ["how TCS hires", "how Accenture hires", "how startups hire freshers"],
    "sunday": ["student job search problems", "Tier 2 city hiring challenges", "why guidance matters"],
}


def fetch_rss(url, timeout=15):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "NexisGrow-CareerBot/1.0"},
    )
    with urllib.request.urlopen(req, context=ctx, timeout=timeout) as res:
        return res.read().decode("utf-8", errors="replace")


def parse_rss_items(xml_text, limit=5):
    items = []
    try:
        root = ET.fromstring(xml_text)
        for item in root.iter("item"):
            title = item.findtext("title", "").strip()
            link = item.findtext("link", "").strip()
            desc = item.findtext("description", "").strip()
            pub = item.findtext("pubDate", "").strip()
            if title:
                items.append({
                    "title": title[:200],
                    "url": link,
                    "summary": desc[:400] if desc else "",
                    "published": pub,
                })
            if len(items) >= limit:
                break
    except ET.ParseError:
        pass
    return items


def build_intel():
    today = date.today()
    day_key = today.strftime("%A").lower()
    pillar = {
        "monday": "Hiring Radar",
        "tuesday": "Resume Clinic",
        "wednesday": "Skill Sprint",
        "thursday": "Interview Vault",
        "friday": "Salary Decode",
        "saturday": "Company Spotlight",
        "sunday": "Founder Note",
    }.get(day_key, "Hiring Radar")

    news_items = []
    for src in RSS_SOURCES:
        try:
            xml = fetch_rss(src["url"])
            for item in parse_rss_items(xml, limit=3):
                item["source"] = src["name"]
                item["category"] = src["category"]
                news_items.append(item)
            print(f"Fetched {src['name']}")
        except Exception as e:
            print(f"RSS skip {src['name']}: {e}")

    intel = {
        "generated_at": datetime.now().isoformat(),
        "date": today.isoformat(),
        "day_of_week": today.strftime("%A"),
        "primary_pillar": pillar,
        "suggested_topics": PILLAR_TOPICS.get(day_key, PILLAR_TOPICS["monday"]),
        "companies_hiring": SEED_COMPANIES_HIRING,
        "skill_roadmaps": SEED_ROADMAPS,
        "salary_insights": SEED_SALARY_INSIGHTS,
        "target_cities": ["Bangalore", "Hyderabad", "Pune", "Delhi NCR", "Noida", "Mumbai", "Lucknow", "Prayagraj"],
        "news_items": news_items,
        "research_note": "Prefer company career pages for verified openings. Cross-check aggregators before publishing.",
    }
    return intel


def main():
    intel = build_intel()
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(intel, f, indent=2, ensure_ascii=False)
    print(f"Saved {OUTPUT_PATH} - pillar: {intel['primary_pillar']}, news: {len(intel['news_items'])} items")


if __name__ == "__main__":
    main()
