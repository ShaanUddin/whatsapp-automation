import json
import urllib.request
import ssl
import sys
import os
import datetime
import time
import traceback

from nexisgrow_config import load_brand_config, today_pillar, brand_urls_block, writing_rules_block

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

openrouter_key = None
with open("./.env") as f:
    for line in f:
        if line.startswith("OPENROUTER_API_KEY="):
            openrouter_key = line.strip().split("=", 1)[1]
            break

if not openrouter_key:
    print("Error: OPENROUTER_API_KEY not found in .env")
    exit(1)

url = "https://openrouter.ai/api/v1/chat/completions"
headers = {
    "Authorization": f"Bearer {openrouter_key}",
    "Content-Type": "application/json",
}

MODEL = os.environ.get("NEXISGROW_LLM_MODEL", "google/gemma-4-31b-it:free")
MODEL_FALLBACKS = [
    MODEL,
    "google/gemma-4-26b-a4b-it:free",
    "qwen/qwen3-next-80b-a3b-instruct:free",
    "meta-llama/llama-3.3-70b-instruct:free",
]


def call_llm(system_prompt, prompt, max_tokens=4000):
    for model in MODEL_FALLBACKS:
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            "max_tokens": max_tokens,
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, context=ctx) as res:
                    resp = json.loads(res.read().decode("utf-8"))
                    if resp and "choices" in resp and len(resp["choices"]) > 0:
                        if model != MODEL:
                            print(f"    (used model: {model})")
                        return resp["choices"][0]["message"]["content"]
                    print(f"Unexpected response: {resp}")
            except urllib.error.HTTPError as e:
                body = ""
                try:
                    body = e.read().decode("utf-8")
                except Exception:
                    pass
                if e.code == 429:
                    wait = 10 * (attempt + 1)
                    print(f"Rate limited on {model}. Retrying in {wait}s...")
                    time.sleep(wait)
                    continue
                if e.code in (404, 402) and model != MODEL_FALLBACKS[-1]:
                    print(f"Model unavailable ({model}), trying next...")
                    break
                print(f"HTTP Error {e.code}: {e.reason}")
                if body:
                    print(body)
                break
            except Exception as e:
                traceback.print_exc()
                print(f"Error: {e}")
                break
            time.sleep(2)
    return None


def load_career_context():
    if not os.path.exists("./career_intel.json"):
        return ""
    try:
        with open("./career_intel.json") as f:
            data = json.load(f)
        lines = [
            f"Date: {data.get('date')}",
            f"Primary pillar today: {data.get('primary_pillar')}",
            f"Suggested topics: {', '.join(data.get('suggested_topics', []))}",
            f"Target cities: {', '.join(data.get('target_cities', []))}",
        ]
        companies = data.get("companies_hiring", [])[:6]
        if companies:
            co_lines = [f"- {c['company']}: {', '.join(c['roles'][:2])} ({', '.join(c['cities'][:2])})" for c in companies]
            lines.append("Companies hiring (seed intel):\n" + "\n".join(co_lines))
        news = data.get("news_items", [])[:3]
        if news:
            news_lines = [f"- [{n.get('source')}] {n.get('title')}" for n in news]
            lines.append("Recent workforce news:\n" + "\n".join(news_lines))
        return "\n".join(lines)
    except Exception as e:
        print(f"Warning: could not load career_intel.json: {e}")
        return ""


brand = load_brand_config()
writing_rules = writing_rules_block()
urls_block = brand_urls_block()
career_context = load_career_context()
pillar_today = today_pillar()

system_prompt_main = f"""You are the NexisGrow Career Growth Mentor — India's trusted career guide for students and freshers.
{writing_rules}
{urls_block}
Today's featured pillar: {pillar_today}
"""

context_block = f"""
TODAY'S CAREER MARKET CONTEXT:
{career_context if career_context else "Use realistic India fresher hiring data. Prefer verified company career pages."}
"""

posts_to_generate = [
    {
        "id": "1. HIRING RADAR",
        "prompt": f"""{context_block}
Write a HIRING RADAR LinkedIn post.
Focus: Companies actively hiring freshers/interns this week in India. Mention roles, cities, and who can apply.
Link naturally to NexisGrow freshers jobs: {brand['urls']['freshers_jobs']}
Structure: Hook, Problem (students miss active hiring), Actionable company/role list, Apply tip, engagement question, soft CTA.
""",
    },
    {
        "id": "2. RESUME CLINIC",
        "prompt": f"""Write a RESUME CLINIC post about a specific ATS mistake freshers make (formatting, keywords, vague bullets, or missing skills section).
Hook example angle: "Most fresher resumes fail before a recruiter reads them."
CTA toward NexisGrow Resume Builder: {brand['urls']['resume_builder']}
""",
    },
    {
        "id": "3. SKILL SPRINT",
        "prompt": f"""Write a SKILL SPRINT roadmap post for ONE role (pick from Data Analyst, Software Testing, Digital Marketing, HR, Sales, Cybersecurity, or Java Developer).
Structure: Hook, why students get confused, skills in order (3-5 steps), projects to build, realistic timeline, engagement question, CTA.
""",
    },
    {
        "id": "4. INTERVIEW VAULT",
        "prompt": """Write an INTERVIEW VAULT post.
Focus: One high-impact interview question (e.g. Tell me about yourself, career gap, weakness, or salary expectations).
Show: common bad answer → better framework → practice tip.
End with "Save this before your next interview."
""",
    },
    {
        "id": "5. SALARY DECODE",
        "prompt": f"""{context_block}
Write a SALARY DECODE post with realistic fresher salary ranges for India (LPA).
Compare 2-3 roles or cities. No hype. Explain what skills differentiate higher offers.
Use data-backed tone; cite general market ranges, not fake guarantees.
""",
    },
    {
        "id": "6. COMPANY SPOTLIGHT",
        "prompt": """Write a COMPANY SPOTLIGHT post about how ONE major company hires freshers (TCS, Infosys, Accenture, Wipro, Amazon, or Deloitte).
Cover: who they hire, resume expectations, typical interview rounds, one actionable apply tip.
""",
    },
    {
        "id": "7. FOUNDER NOTE",
        "prompt": """Write a FOUNDER NOTE post.
Focus: Student job guidance gap, Tier 2/3 city challenges, or why NexisGrow is building for Indian graduates.
Structure: Observation, real problem, NexisGrow belief, advice, question, soft CTA.
First-person "we" is OK for founder voice only in this post.
""",
    },
    {
        "id": "8. POLL",
        "prompt": """Write a POLL post setup. Pick ONE:
- Which part of job search is hardest? (Resume, Skills, Interview, Confidence)
- Which interview round scares you most? (HR, Technical, Aptitude, Managerial)
- What are you preparing for? (Private job, Government job, Internship, Career switch)
- Which skill are you learning this month? (Excel, SQL, Python, Communication)
Format: Short setup, poll question on its own line, 4 options starting with ☐, one line asking voters to comment why.
""",
    },
    {
        "id": "9. CAROUSEL IDEA",
        "prompt": """Describe one LinkedIn carousel for NexisGrow (7-8 slides).
Pick theme: resume mistakes, interview checklist, job search plan, ATS tips, or career roadmap.
Output: Title, Slide 1-8 outline (one sentence each), final NexisGrow CTA slide text.
""",
    },
    {
        "id": "10. INFOGRAPHIC IDEA",
        "prompt": """Describe one infographic for NexisGrow (1080×1080, red/black/white/gray palette).
Theme: hiring cities, fresher salaries by role, in-demand skills, resume rejection reasons, or top hiring companies.
Output: Title, chart type, data categories, sample values, visual style notes, source line.
""",
    },
    {
        "id": "11. SUGGESTED HASHTAGS",
        "prompt": f"""Output 8-10 hashtags for today's NexisGrow batch (space-separated, include #NexisGrow and #NaukriKiBaat).
Full list to choose from: {' '.join(brand['hashtags'])}
""",
    },
    {
        "id": "12. BEST POST TO PUBLISH FIRST",
        "prompt": """Pick which of posts 1-7 should publish FIRST today and give a 2-sentence rationale based on student engagement and today's primary pillar.""",
    },
]

generated_posts = {}
all_output_text = f"# NexisGrow LinkedIn Content Batch — {datetime.date.today().isoformat()}\n"
all_output_text += f"Primary pillar: {pillar_today}\n\n"

print(f"Generating 12 NexisGrow posts (pillar: {pillar_today})...")
for item in posts_to_generate:
    print(f"  -> {item['id']}...")
    result = call_llm(system_prompt_main, item["prompt"], max_tokens=4000)
    if not result:
        print(f"Failed: {item['id']}")
        sys.exit(1)
    generated_posts[item["id"]] = result
    all_output_text += "==================================================\n"
    all_output_text += f"{item['id']}\n"
    all_output_text += "==================================================\n"
    all_output_text += result.strip() + "\n\n"
    time.sleep(1)

date_compact = datetime.date.today().isoformat().replace("-", "")
with open("linkedin_posts_today.txt", "w", encoding="utf-8") as f:
    f.write(all_output_text)
with open(f"linkedin_posts_{date_compact}.txt", "w", encoding="utf-8") as f:
    f.write(all_output_text)
print(f"Saved linkedin_posts_{date_compact}.txt")

# Carousel JSON from Skill Sprint post
print("Generating carousel JSON...")
carousel_json_prompt = f"""
Based on this SKILL SPRINT post, output ONLY raw JSON for 7 carousel slides (NexisGrow career roadmap style).

Post:
{generated_posts.get("3. SKILL SPRINT", "")}

JSON structure:
{{
  "1": {{"HEADER_LABEL": "...", "HOOK_PART_1": "...", "HOOK_PART_2": "...", "HOOK_EMPHASIS": "...", "SUBTITLE": "..."}},
  "2": {{"PILL_LABEL": "...", "EYEBROW": "...", "HEADLINE_PART_1": "...", "HEADLINE_PART_2": "...", "HEADLINE_EMPHASIS": "...", "SUBHEAD": "...", "BODY_TEXT": "..."}},
  "3": {{"HEADER_LABEL": "...", "HUGE_STAT": "...", "CIRCLE_WORD_1": "...", "CIRCLE_WORD_2": "...", "HEADLINE_PART_1": "...", "HEADLINE_PART_2": "...", "HEADLINE_EMPHASIS": "...", "BODY_TEXT": "..."}},
  "4": {{"PILL_LABEL": "...", "EYEBROW": "...", "HEADLINE_PART_1": "...", "HEADLINE_PART_2": "...", "HEADLINE_EMPHASIS": "...", "SUBHEAD": "...", "BODY_TEXT": "..."}},
  "5": {{"HEADER_LABEL": "...", "HUGE_STAT": "...", "CIRCLE_WORD_1": "...", "CIRCLE_WORD_2": "...", "HEADLINE_PART_1": "...", "HEADLINE_PART_2": "...", "HEADLINE_EMPHASIS": "...", "BODY_TEXT": "..."}},
  "6": {{"HEADER_LABEL": "...", "HUGE_STAT": "...", "HEADLINE_PART_1": "...", "HEADLINE_PART_2": "...", "HEADLINE_EMPHASIS": "...", "SUBHEAD": "...", "BODY_TEXT": "..."}},
  "7": {{"HEADLINE_PART_1": "Naukri ki baat", "HEADLINE_PART_2": "NexisGrow ke", "HEADLINE_EMPHASIS": "SAATH", "SUBHEAD": "Build your ATS-ready resume on NexisResume. Follow NexisGrow for career guides."}}
}}
"""

carousel_json_str = call_llm("Output raw JSON only. No markdown.", carousel_json_prompt, max_tokens=4000)
if carousel_json_str:
    carousel_json_str = carousel_json_str.strip()
    for prefix in ("```json", "```"):
        if carousel_json_str.startswith(prefix):
            carousel_json_str = carousel_json_str[len(prefix):]
    if carousel_json_str.endswith("```"):
        carousel_json_str = carousel_json_str[:-3]
    carousel_json_str = carousel_json_str.strip()
    try:
        with open("./carousel_data.json", "w") as f:
            json.dump(json.loads(carousel_json_str), f, indent=2)
        print("Saved carousel_data.json")
    except Exception as e:
        print(f"Carousel JSON parse error: {e}")

# Infographic JSON from Salary Decode
print("Generating infographic JSON...")
infographic_json_prompt = f"""
Based on this SALARY DECODE post, output ONLY raw JSON for NexisGrow infographic.

Post:
{generated_posts.get("5. SALARY DECODE", "")}

Structure:
{{
  "title_main": "...",
  "title_span": "...",
  "subtitle": "...",
  "badge": "📊 SALARY DECODE",
  "date_label": "{datetime.date.today().strftime('%B %Y')}",
  "takeaway_num": "₹X LPA",
  "takeaway_text": "...",
  "source": "Source: NexisGrow Career Insights | nexisgrow.com",
  "bars": [
    {{"label": "...", "value": "100%", "color": "#E30613"}},
    {{"label": "...", "value": "83%", "color": "#2C2C2C"}},
    {{"label": "...", "value": "66%", "color": "#666666"}}
  ]
}}
Use NexisGrow colors: #E30613, #2C2C2C, #666666, #5A5A5A, #8A8A8A
"""

infographic_json_str = call_llm("Output raw JSON only. No markdown.", infographic_json_prompt, max_tokens=4000)
if infographic_json_str:
    infographic_json_str = infographic_json_str.strip()
    for prefix in ("```json", "```"):
        if infographic_json_str.startswith(prefix):
            infographic_json_str = infographic_json_str[len(prefix):]
    if infographic_json_str.endswith("```"):
        infographic_json_str = infographic_json_str[:-3]
    infographic_json_str = infographic_json_str.strip()
    try:
        with open("./infographic_data.json", "w") as f:
            json.dump(json.loads(infographic_json_str), f, indent=2)
        print("Saved infographic_data.json")
    except Exception as e:
        print(f"Infographic JSON parse error: {e}")

print("\n--- NexisGrow content generation complete ---")
