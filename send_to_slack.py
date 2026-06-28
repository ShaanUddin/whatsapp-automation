import os
import json
import urllib.request
import urllib.parse
import datetime
import re

slack_token = None
slack_channel = None
with open(".env") as f:
    for line in f:
        if line.startswith("SLACK_BOT_TOKEN="):
            slack_token = line.strip().split("=", 1)[1]
        elif line.startswith("SLACK_CHANNEL_ID="):
            slack_channel = line.strip().split("=", 1)[1]

if not slack_token:
    print("Error: SLACK_BOT_TOKEN not found in .env")
    exit(1)

channel = slack_channel or "C0AVBBTD529"
date_str = datetime.date.today().isoformat()
date_compact = date_str.replace("-", "")


def send_slack_message(text):
    print(f"Sending message (length: {len(text)})...")
    url = "https://slack.com/api/chat.postMessage"
    headers = {
        "Authorization": f"Bearer {slack_token}",
        "Content-Type": "application/json; charset=utf-8",
    }
    payload = {
        "channel": channel,
        "text": text,
        "unfurl_links": False,
        "unfurl_media": False,
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as res:
            resp = json.loads(res.read().decode("utf-8"))
            if not resp.get("ok"):
                print(f"Error sending message: {resp.get('error')}")
            else:
                print("Message sent successfully.")
    except Exception as e:
        print(f"Exception sending message: {e}")


def upload_slack_file(file_path, file_name, initial_comment):
    if not file_path or not os.path.exists(file_path):
        print(f"File not found, skipping upload: {file_path}")
        return

    print(f"Uploading: {file_name}...")
    url = "https://slack.com/api/files.getUploadURLExternal"
    headers = {
        "Authorization": f"Bearer {slack_token}",
        "Content-Type": "application/x-www-form-urlencoded",
    }
    data = urllib.parse.urlencode({
        "filename": file_name,
        "length": os.path.getsize(file_path),
    }).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")

    try:
        with urllib.request.urlopen(req) as res:
            resp = json.loads(res.read().decode("utf-8"))
            if not resp.get("ok"):
                print(f"Error getting upload URL: {resp.get('error')}")
                return
            upload_url = resp.get("upload_url")
            file_id = resp.get("file_id")
    except Exception as e:
        print(f"Exception getting upload URL: {e}")
        return

    try:
        with open(file_path, "rb") as f:
            req = urllib.request.Request(upload_url, data=f.read(), method="POST")
            with urllib.request.urlopen(req) as res:
                if res.status != 200:
                    print("Error uploading file data")
                    return
    except Exception as e:
        print(f"Exception uploading file: {e}")
        return

    url = "https://slack.com/api/files.completeUploadExternal"
    headers = {
        "Authorization": f"Bearer {slack_token}",
        "Content-Type": "application/json; charset=utf-8",
    }
    payload = {
        "files": [{"id": file_id, "title": file_name}],
        "channel_id": channel,
        "initial_comment": initial_comment,
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as res:
            resp = json.loads(res.read().decode("utf-8"))
            if resp.get("ok"):
                print(f"Uploaded: {file_name}")
            else:
                print(f"Upload complete error: {resp.get('error')}")
    except Exception as e:
        print(f"Exception completing upload: {e}")


def parse_nexisgrow_posts(filepath):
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


posts_file = f"linkedin_posts_{date_compact}.txt"
if not os.path.exists(posts_file):
    posts_file = "linkedin_posts_today.txt"

if not os.path.exists(posts_file):
    print(f"Error: {posts_file} not found. Run generate_all_content_gemini.py first.")
    exit(1)

posts = parse_nexisgrow_posts(posts_file)

header = (
    f"📅 *NexisGrow LinkedIn Content — {date_str}*\n"
    "12 items ready: 7 pillar posts + poll + carousel idea + infographic idea + hashtags + best-first pick.\n"
    "Naukri ki baat, NexisGrow ke saath."
)
send_slack_message(header)

pillar_posts = [
    "1. HIRING RADAR",
    "2. RESUME CLINIC",
    "3. SKILL SPRINT",
    "4. INTERVIEW VAULT",
    "5. SALARY DECODE",
    "6. COMPANY SPOTLIGHT",
    "7. FOUNDER NOTE",
]

for key in pillar_posts:
    if key in posts:
        send_slack_message(f"*{key}*\n\n{posts[key]}")

extras = [
    "8. POLL",
    "9. CAROUSEL IDEA",
    "10. INFOGRAPHIC IDEA",
    "11. SUGGESTED HASHTAGS",
    "12. BEST POST TO PUBLISH FIRST",
]
send_slack_message("📋 *Extras — Poll, Visual Ideas, Hashtags*")
for key in extras:
    if key in posts:
        send_slack_message(f"*{key}*\n\n{posts[key]}")

upload_slack_file(
    posts_file,
    os.path.basename(posts_file),
    f"Raw NexisGrow content batch — {date_str}",
)

pdf_dir = f"./carousel-routine/output/{date_str}/carousel-branded"
pdf_path = None
if os.path.exists(pdf_dir):
    pdfs = [os.path.join(pdf_dir, f) for f in os.listdir(pdf_dir) if f.endswith(".pdf")]
    if pdfs:
        pdfs.sort(key=os.path.getmtime, reverse=True)
        pdf_path = pdfs[0]

png_path = f"./linkedin-infographic-{date_compact}.png"
carousel_idea = posts.get("9. CAROUSEL IDEA", "")
infographic_idea = posts.get("10. INFOGRAPHIC IDEA", "")

if pdf_path:
    upload_slack_file(pdf_path, os.path.basename(pdf_path), f"━━━ CAROUSEL PDF ━━━\n\n{carousel_idea[:500]}")
if os.path.exists(png_path):
    upload_slack_file(png_path, "linkedin-infographic.png", f"━━━ INFOGRAPHIC PNG ━━━\n\n{infographic_idea[:500]}")

print("NexisGrow Slack delivery complete.")
