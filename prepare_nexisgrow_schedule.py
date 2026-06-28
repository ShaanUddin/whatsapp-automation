"""Build nexisgrow_schedule.json from Slack manifest + parsed posts."""

import argparse
import glob
import json
import os
import sys

from parse_nexisgrow_posts import parse_posts_file, build_schedule

ROOT = os.path.dirname(os.path.abspath(__file__))
MANIFEST_PATH = os.path.join(ROOT, "slack_downloads", "slack_batch_manifest.json")
SCHEDULE_PATH = os.path.join(ROOT, "nexisgrow_schedule.json")


def _newest_match(patterns):
    candidates = []
    for pattern in patterns:
        candidates.extend(glob.glob(pattern, recursive=True))
    candidates = [p for p in candidates if os.path.isfile(p)]
    if not candidates:
        return None
    return max(candidates, key=os.path.getmtime)


def build_local_manifest():
    txt_path = _newest_match([
        os.path.join(ROOT, "linkedin_posts_*.txt"),
        os.path.join(ROOT, "slack_downloads", "linkedin_posts_*.txt"),
    ])
    if not txt_path:
        print("Error: no linkedin_posts_*.txt found locally.")
        sys.exit(1)

    carousel_pdf = _newest_match([
        os.path.join(ROOT, "slack_downloads", "*carousel*.pdf"),
        os.path.join(ROOT, "carousel-routine", "output", "**", "*carousel*.pdf"),
        os.path.join(ROOT, "*carousel*.pdf"),
    ])
    infographic_png = _newest_match([
        os.path.join(ROOT, "slack_downloads", "*infographic*.png"),
        os.path.join(ROOT, "linkedin-infographic-*.png"),
    ])

    return {
        "batch_id": f"local-{os.path.basename(txt_path)}",
        "text": txt_path,
        "text_name": os.path.basename(txt_path),
        "carousel_pdf": carousel_pdf,
        "infographic_png": infographic_png,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--local", action="store_true", help="Use local files instead of Slack manifest")
    args = parser.parse_args()

    if args.local:
        manifest = build_local_manifest()
        print(f"Local mode: {manifest['text_name']}")
    else:
        if not os.path.exists(MANIFEST_PATH):
            print("Error: slack_batch_manifest.json not found. Run check_slack_for_posts.py first.")
            sys.exit(1)
        with open(MANIFEST_PATH, encoding="utf-8") as f:
            manifest = json.load(f)

    txt_path = manifest.get("text")
    if not txt_path or not os.path.exists(txt_path):
        print("Error: text file missing from manifest.")
        sys.exit(1)

    posts = parse_posts_file(txt_path)
    carousel_pdf = manifest.get("carousel_pdf")
    infographic_png = manifest.get("infographic_png")

    if not carousel_pdf or not os.path.exists(carousel_pdf):
        print("Warning: carousel PDF not in manifest.")
    if not infographic_png or not os.path.exists(infographic_png):
        print("Warning: infographic PNG not in manifest.")

    schedule = build_schedule(
        posts,
        carousel_pdf=carousel_pdf or "",
        infographic_png=infographic_png or "",
    )
    schedule["batch_id"] = manifest.get("batch_id")
    schedule["source_text"] = txt_path

    filtered = []
    for p in schedule["posts"]:
        if p["type"] == "carousel" and (not p.get("assetPath") or not os.path.exists(p["assetPath"])):
            print(f"Skipping post {p['id']} carousel (no PDF)")
            continue
        if p["type"] == "infographic" and (not p.get("assetPath") or not os.path.exists(p["assetPath"])):
            print(f"Skipping post {p['id']} infographic (no PNG)")
            continue
        if p["type"] == "poll" and not p.get("pollOptionsStr"):
            print(f"Skipping post {p['id']} poll (could not parse options)")
            continue
        if not p.get("caption", "").strip():
            print(f"Skipping post {p['id']} (empty caption)")
            continue
        filtered.append(p)

    schedule["posts"] = filtered
    schedule["post_count"] = len(filtered)

    with open(SCHEDULE_PATH, "w", encoding="utf-8") as f:
        json.dump(schedule, f, indent=2)

    print(f"Wrote {SCHEDULE_PATH} with {len(filtered)} posts to schedule.")


if __name__ == "__main__":
    main()
