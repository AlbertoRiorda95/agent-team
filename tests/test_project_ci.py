#!/usr/bin/env python3
"""A project made from the template runs its own CI: ci.yml of a GitHub
profile, on a small npm app, run by act (https://github.com/nektos/act) in
Docker the way GitHub runs it. With green tests every job passes and so does
ci-ok, the required check; with a failing test build-test fails and ci-ok
fails with it, while the jobs that do not need build-test still run.

No model and no token: the CI jobs do not call an agent.
Skipped without act (ACT_BIN, else act on PATH) or a working Docker. Needs
the network (the runner image, the actions, the scanners).
Run: python3 tests/test_project_ci.py
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TEMPLATE = os.path.join(ROOT, "template")
sys.path.insert(0, os.path.join(TEMPLATE, "scripts"))
from agentteam import profile  # noqa: E402

ACT = shutil.which(os.environ.get("ACT_BIN") or "act")
IMAGE = "ubuntu-latest=catthehacker/ubuntu:act-latest"
# act's artifact server does not take upload-artifact v7 and download-artifact v8
# yet (nektos/act#6022, #6114): the copy under test moves them to v4, which only
# changes how the reports travel between jobs.
ARTIFACT_ACTIONS = {
    r"actions/upload-artifact@\w+ +# v7[\d.]*": "actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02  # v4.6.2",
    r"actions/download-artifact@\w+ +# v8[\d.]*": "actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093  # v4.3.0",
}


def docker_works():
    return shutil.which("docker") and subprocess.run(["docker", "info"], capture_output=True).returncode == 0


def put(path, text):
    with open(path, "w") as f:
        f.write(text)


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=cwd, check=True,
                   capture_output=True)


@unittest.skipUnless(ACT and docker_works(), "needs act (ACT_BIN) and a working Docker")
class ProjectCI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.proj = os.path.join(cls.tmp, "proj")
        profile.render_tree(TEMPLATE, cls.proj, {"harnesses": ["claude"], "ci": "github", "tracker": "github",
                                                 "features": []})
        ci = os.path.join(cls.proj, ".github", "workflows", "ci.yml")
        with open(ci) as f:
            text = f.read()
        for pattern, pin in ARTIFACT_ACTIONS.items():
            text, n = re.subn(pattern, pin, text)
            assert n, pattern
        put(ci, text)
        put(os.path.join(cls.proj, "package.json"), json.dumps({
            "name": "app", "version": "0.0.0", "license": "MIT", "private": True,
            "scripts": {"lint": "node --check index.js", "typecheck": "node --check index.js",
                        "build": "node --check index.js", "test": "node --test"}}))
        put(os.path.join(cls.proj, "index.js"), "exports.add = (a, b) => a + b;\n")
        put(os.path.join(cls.proj, "index.test.js"),
            'const test = require("node:test"); const assert = require("node:assert");\n'
            'test("add", () => assert.strictEqual(require("./index").add(1, 2), 3));\n')
        with open(os.path.join(cls.proj, ".gitignore"), "a") as f:
            f.write("node_modules/\nreports/\n")
        subprocess.run(["npm", "install", "--package-lock-only", "--no-audit", "--no-fund"], cwd=cls.proj,
                       check=True, capture_output=True)
        git(cls.proj, "init", "-q", "-b", "main")
        git(cls.proj, "add", "-A")
        git(cls.proj, "commit", "-q", "-m", "init")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, True)

    def run_ci(self):
        r = subprocess.run([ACT, "push", "-W", ".github/workflows/ci.yml", "-P", IMAGE,
                            "--artifact-server-path", os.path.join(self.tmp, "artifacts"),
                            "--container-architecture", "linux/amd64"],
                           cwd=self.proj, capture_output=True, text=True, timeout=3000)
        out = r.stdout + r.stderr
        results = {}
        for job, verdict in re.findall(r"^\[CI/([\w-]+)\s*\]\s+\S+\s+Job (succeeded|failed)", out, re.M):
            results[job] = verdict
        return r.returncode, results, out

    def test_green_then_red(self):
        rc, results, out = self.run_ci()
        self.assertEqual(rc, 0, out[-4000:])
        for job in ("build-test", "static-analysis", "sbom-licenses", "ui", "vulnerabilities", "ci-ok"):
            self.assertEqual(results.get(job), "succeeded", (job, results))

        put(os.path.join(self.proj, "index.js"), "exports.add = (a, b) => a - b;\n")
        git(self.proj, "commit", "-q", "-am", "break the sum")
        rc, results, out = self.run_ci()
        self.assertNotEqual(rc, 0, out[-4000:])
        self.assertEqual(results.get("build-test"), "failed", results)
        self.assertEqual(results.get("static-analysis"), "succeeded", results)
        self.assertEqual(results.get("ci-ok"), "failed", results)


if __name__ == "__main__":
    unittest.main()
