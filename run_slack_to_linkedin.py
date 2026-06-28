"""Orchestrate Slack download -> schedule prep -> LinkedIn scheduling."""

import argparse
import subprocess
import sys
import os

ROOT = os.path.dirname(os.path.abspath(__file__))


def run(cmd):
    print(f"\n>>> {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=ROOT)
    return result.returncode


def main():
    parser = argparse.ArgumentParser(description="Pull NexisGrow batch from Slack and schedule on LinkedIn")
    parser.add_argument(
        "--local",
        action="store_true",
        help="Skip Slack download; build schedule from local files",
    )
    args = parser.parse_args()

    if not args.local:
        rc = run([sys.executable, "check_slack_for_posts.py"])
        if rc != 0:
            sys.exit(rc)

    prep_cmd = [sys.executable, "prepare_nexisgrow_schedule.py"]
    if args.local:
        prep_cmd.append("--local")
    rc = run(prep_cmd)
    if rc != 0:
        sys.exit(rc)

    rc = run(["node", "schedule_nexisgrow_posts.cjs"])
    sys.exit(rc)


if __name__ == "__main__":
    main()
