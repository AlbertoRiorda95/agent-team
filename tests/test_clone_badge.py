#!/usr/bin/env python3
"""The clone badge: days are counted once, the total is written in the form
Shields.io reads, and the workflow's git steps work from a fresh repository.

Run: python3 tests/test_clone_badge.py
"""
import importlib.util
import os
import subprocess
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
spec = importlib.util.spec_from_file_location("clone_badge", os.path.join(ROOT, "scripts", "clone_badge.py"))
cb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cb)


def traffic(*days):
    return {"clones": [{"timestamp": f"{d}T00:00:00Z", "count": c, "uniques": u} for d, c, u in days]}


class CloneBadge(unittest.TestCase):
    def test_a_day_is_counted_once(self):
        days = cb.merge({}, traffic(("2026-11-01", 4, 2), ("2026-11-02", 6, 3)))
        again = cb.merge(days, traffic(("2026-11-02", 6, 3), ("2026-11-03", 5, 1)))
        self.assertEqual(sum(d["count"] for d in again.values()), 15)

    def test_days_that_left_the_window_are_kept_and_a_day_only_grows(self):
        days = cb.merge({}, traffic(("2026-11-01", 4, 2), ("2026-11-02", 3, 1)))
        days = cb.merge(days, traffic(("2026-11-02", 7, 2)))
        self.assertEqual((days["2026-11-01"]["count"], days["2026-11-02"]["count"]), (4, 7))
        days = cb.merge(days, traffic(("2026-11-02", 5, 1)))
        self.assertEqual(days["2026-11-02"]["count"], 7)

    def test_short(self):
        self.assertEqual([cb.short(n) for n in (0, 999, 1000, 1249, 1250, 15300, 999949, 999950, 1000000, 2500000)],
                         ["0", "999", "1k", "1.2k", "1.2k", "15.3k", "999.9k", "1M", "1M", "2.5M"])

    def test_the_badge_is_what_shields_reads(self):
        days = cb.merge({}, traffic(("2026-11-01", 1200, 5), ("2026-11-02", 300, 4)))
        self.assertEqual(cb.badge(days), {"schemaVersion": 1, "label": "clones", "message": "1.5k", "color": "blue"})

    def test_the_workflow_creates_the_branch_then_updates_it(self):
        git = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
        with tempfile.TemporaryDirectory() as tmp:
            origin = os.path.join(tmp, "origin.git")
            subprocess.run(["git", "init", "-q", "--bare", origin], check=True)
            for n in (1, 2):
                work = os.path.join(tmp, f"work{n}")
                subprocess.run(["git", "clone", "-q", origin, work], check=True, capture_output=True)
                if subprocess.run(["git", "ls-remote", "--exit-code", "--heads", "origin", "badges"], cwd=work,
                                  capture_output=True).returncode == 0:
                    subprocess.run(["git", "fetch", "--depth", "1", "origin", "badges"], cwd=work, check=True,
                                   capture_output=True)
                    subprocess.run(["git", "worktree", "add", "data", "FETCH_HEAD"], cwd=work, check=True,
                                   capture_output=True)
                else:
                    subprocess.run(["git", "worktree", "add", "--orphan", "-b", "badges", "data"], cwd=work,
                                   check=True, capture_output=True)
                data = os.path.join(work, "data")
                with open(os.path.join(data, "clones.json"), "w") as f:
                    f.write(f"{n}\n")
                subprocess.run(["git", "add", "clones.json"], cwd=data, check=True)
                subprocess.run(git + ["commit", "-q", "-m", "x"], cwd=data, check=True)
                subprocess.run(["git", "push", "-q", "origin", "HEAD:badges"], cwd=data, check=True,
                               capture_output=True)
            shown = subprocess.run(["git", "show", "badges:clones.json"], cwd=origin, capture_output=True, text=True)
            self.assertEqual(shown.stdout.strip(), "2")


if __name__ == "__main__":
    unittest.main()
