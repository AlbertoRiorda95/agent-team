#!/usr/bin/env python3
"""Total clones of this repository, for the badge in the README.

GitHub keeps the clone traffic of the last 14 days, and shows it only to people
with push access. Run every day (.github/workflows/clone-badge.yml), this script
adds those days to a file that keeps them all, and writes the file Shields.io
reads to draw the badge (https://shields.io/badges/endpoint-badge). A day is
counted once however many times it is seen.

Usage: clone_badge.py DAYS_FILE BADGE_FILE
Environment: TRAFFIC_TOKEN (read access to the repository's traffic), and
GITHUB_REPOSITORY (owner/name; set by GitHub Actions).
"""
import json
import os
import sys
import urllib.request


def fetch(repo, token):
    req = urllib.request.Request(
        f"https://api.github.com/repos/{repo}/traffic/clones",
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                 "X-GitHub-Api-Version": "2022-11-28"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def merge(days, traffic):
    """The days the API returns, over the ones kept. A day only grows while it is under way."""
    for c in traffic["clones"]:
        day = c["timestamp"][:10]
        old = days.get(day, {"count": 0, "uniques": 0})
        days[day] = {"count": max(old["count"], c["count"]), "uniques": max(old["uniques"], c["uniques"])}
    return days


def short(n):
    if n < 1000:
        return str(n)
    for size, unit in ((1000, "k"), (1000000, "M")):
        if round(n / size, 1) < 1000 or unit == "M":
            return f"{n / size:.1f}".removesuffix(".0") + unit


def badge(days):
    total = sum(d["count"] for d in days.values())
    return {"schemaVersion": 1, "label": "clones", "message": short(total), "color": "blue"}


def main(days_file, badge_file):
    token, repo = os.environ.get("TRAFFIC_TOKEN"), os.environ.get("GITHUB_REPOSITORY")
    if not token or not repo:
        sys.exit("TRAFFIC_TOKEN and GITHUB_REPOSITORY must be set (see .github/workflows/clone-badge.yml)")
    days = {}
    if os.path.exists(days_file):
        with open(days_file) as f:
            days = json.load(f)
    days = merge(days, fetch(repo, token))
    with open(days_file, "w") as f:
        json.dump(dict(sorted(days.items())), f, indent=1)
        f.write("\n")
    with open(badge_file, "w") as f:
        json.dump(badge(days), f)
        f.write("\n")
    print(f"{len(days)} days, {sum(d['count'] for d in days.values())} clones")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
