#!/usr/bin/env python3
"""
NexisGrow daily LinkedIn content pipeline orchestrator.

Usage:
  python run_nexisgrow_daily.py              # full pipeline
  python run_nexisgrow_daily.py --text-only  # skip visual assets
  python run_nexisgrow_daily.py --slack      # also deliver to Slack
"""

import argparse
import subprocess
import sys
import os

ROOT = os.path.dirname(os.path.abspath(__file__))


def run(cmd, label):
    print(f"\n{'='*60}\n{label}\n{'='*60}")
    print(f"$ {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=ROOT)
    if result.returncode != 0:
        print(f"Failed: {label}")
        sys.exit(result.returncode)


def main():
    parser = argparse.ArgumentParser(description="Run NexisGrow daily LinkedIn pipeline")
    parser.add_argument("--text-only", action="store_true", help="Generate text posts only")
    parser.add_argument("--slack", action="store_true", help="Send output to Slack after build")
    args = parser.parse_args()

    py = sys.executable

    run([py, "fetch_career_intel.py"], "Phase 1: Fetch career intelligence")
    run([py, "generate_all_content_gemini.py"], "Phase 2: Generate LinkedIn content (12 items)")

    if not args.text_only:
        run([py, "generate_carousel_today.py"], "Phase 3a: Build carousel HTML slides")
        run([py, "generate_infographic_today.py"], "Phase 3b: Build infographic HTML")

        node = "node"
        cap_script = os.path.join(ROOT, "cap_infographic_today.cjs")
        if os.path.exists(cap_script):
            run([node, cap_script], "Phase 3c: Screenshot infographic PNG")

        build_script = os.path.join(ROOT, "build_carousel.cjs")
        if os.path.exists(build_script):
            run([node, build_script], "Phase 3d: Render carousel PDF")

    if args.slack:
        run([py, "send_to_slack.py"], "Phase 4: Deliver to Slack")

    print(f"\nNexisGrow daily pipeline complete.")
    print("  Output: linkedin_posts_YYYYMMDD.txt")
    if not args.text_only:
        print("  Assets: carousel PDF + linkedin-infographic-YYYYMMDD.png")


if __name__ == "__main__":
    main()
