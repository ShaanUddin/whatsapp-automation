"""
Pull latest NexisGrow batch from Slack (#linkedin-content):
  linkedin_posts_*.txt, carousel PDF, infographic PNG
Writes slack_downloads/slack_batch_manifest.json for the scheduler.
"""

import os
import json
import urllib.request
import urllib.parse
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
ENV_PATH = os.path.join(ROOT, ".env")
DOWNLOAD_DIR = os.path.join(ROOT, "slack_downloads")
MANIFEST_PATH = os.path.join(DOWNLOAD_DIR, "slack_batch_manifest.json")
HISTORY_PATH = os.path.join(ROOT, "scheduled_history.json")

slack_token = None
slack_channel = None

with open(ENV_PATH, encoding="utf-8") as f:
    for line in f:
        if line.startswith("SLACK_BOT_TOKEN="):
            slack_token = line.strip().split("=", 1)[1]
        elif line.startswith("SLACK_CHANNEL_ID="):
            slack_channel = line.strip().split("=", 1)[1]

if not slack_token:
    print(json.dumps({"error": "SLACK_BOT_TOKEN not found in .env"}))
    exit(1)

channel = slack_channel or "C0BD7EFDFC3"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

scheduled_history = []
if os.path.exists(HISTORY_PATH):
    try:
        with open(HISTORY_PATH, encoding="utf-8") as f:
            scheduled_history = json.load(f)
    except Exception:
        scheduled_history = []

oldest_ts = str(int(time.time() - 86400 * 2))


def slack_api_call(method, params=None):
    url = f"https://slack.com/api/{method}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {slack_token}"})
    with urllib.request.urlopen(req) as res:
        return json.loads(res.read().decode("utf-8"))


def download_file(url_private, dest_path):
    req = urllib.request.Request(url_private, headers={"Authorization": f"Bearer {slack_token}"})
    with urllib.request.urlopen(req) as res, open(dest_path, "wb") as out:
        out.write(res.read())


try:
    history = slack_api_call(
        "conversations.history",
        {"channel": channel, "oldest": oldest_ts, "limit": 200},
    )
    if not history.get("ok"):
        print(json.dumps({"error": history.get("error")}))
        exit(1)

    messages = sorted(history.get("messages", []), key=lambda x: float(x.get("ts", 0)))

    text_file_info = None
    carousel_file_info = None
    infographic_file_info = None

    for msg in messages:
        for f in msg.get("files", []):
            name = f.get("name", "")
            if name.endswith(".txt") and "linkedin_posts_" in name:
                text_file_info = f
            elif name.endswith(".pdf") and "carousel" in name.lower():
                carousel_file_info = f
            elif name.endswith(".png") and "infographic" in name.lower():
                infographic_file_info = f

    if not text_file_info:
        print(json.dumps({"status": "no_new_posts", "reason": "no_txt_file_in_channel"}))
        exit(0)

    batch_id = text_file_info["id"]
    if batch_id in scheduled_history:
        print(json.dumps({"status": "no_new_posts", "reason": "already_scheduled", "batch_id": batch_id}))
        exit(0)

    txt_path = os.path.join(DOWNLOAD_DIR, text_file_info["name"])
    download_file(text_file_info["url_private_download"], txt_path)

    manifest = {
        "batch_id": batch_id,
        "text": txt_path,
        "text_name": text_file_info["name"],
        "downloaded_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }

    if carousel_file_info:
        pdf_path = os.path.join(DOWNLOAD_DIR, carousel_file_info["name"])
        download_file(carousel_file_info["url_private_download"], pdf_path)
        manifest["carousel_pdf"] = pdf_path

    if infographic_file_info:
        png_path = os.path.join(DOWNLOAD_DIR, infographic_file_info["name"])
        download_file(infographic_file_info["url_private_download"], png_path)
        manifest["infographic_png"] = png_path

    with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    print(json.dumps({
        "status": "success",
        "batch_id": batch_id,
        "manifest": MANIFEST_PATH,
        "files": {k: v for k, v in manifest.items() if k in ("text", "carousel_pdf", "infographic_png")},
        "message": "Downloaded from Slack. Run prepare_nexisgrow_schedule.py then schedule_nexisgrow_posts.cjs",
    }))

except Exception as e:
    print(json.dumps({"error": str(e)}))
    exit(1)
