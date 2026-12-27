#!/usr/bin/env python3
"""The project's helper scripts in a rendered project, with Git and fake CLIs:
create-labels.sh (a fake gh records the labels), the spec-sync Git hook
(a merge on main that changes a spec creates the issues of the local
tracker), check-skills.sh and install-skills.sh (a fake npx records the
skills.sh calls), and the GitHub files the workflows do not cover
(dependabot.yml) against the schemas GitHub publishes.

Run: python3 tests/test_scripts.py
"""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

try:
    import yaml  # noqa: F401  (the workflow checks; macOS runners have no PyYAML)
    HAS_YAML = True
except ImportError:
    HAS_YAML = False

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TEMPLATE = os.path.join(ROOT, "template")
sys.path.insert(0, os.path.join(TEMPLATE, "scripts"))
from agentteam import profile  # noqa: E402

GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@t", "GIT_CONFIG_GLOBAL": os.devnull}
RECORDER = """#!/bin/sh
printf '%s\\n' "$*" >> "$RECORD"
"""
SPEC = """---
ready: yes
---
# Shell

## Task breakdown
| # | Role | Task | Depends on | Issue |
|---|---|---|---|---|
| 1 | backend | Menu endpoint | - | - |
| 2 | frontend | Menu | 1 | - |
"""


def put(path, text, mode=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)
    if mode:
        os.chmod(path, mode)


class Project:
    """A project rendered from the template for a profile, a Git repository on main."""

    def __init__(self, test, cfg):
        self.dir = tempfile.mkdtemp()
        test.addCleanup(shutil.rmtree, self.dir, True)
        profile.render_tree(TEMPLATE, self.dir, cfg)
        self.bin = os.path.join(self.dir, ".fake-bin")
        self.record = os.path.join(self.dir, ".record")
        self.env = dict(os.environ, **GIT_ENV, RECORD=self.record, PATH=self.bin + os.pathsep + os.environ["PATH"])
        self.git("init", "-q", "-b", "main")

    def path(self, *p):
        return os.path.join(self.dir, *p)

    def fake(self, name):
        put(os.path.join(self.bin, name), RECORDER, 0o755)

    def calls(self):
        if not os.path.exists(self.record):
            return []
        with open(self.record) as f:
            return f.read().splitlines()

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.dir, env=getattr(self, "env", dict(os.environ, **GIT_ENV)),
                              check=True, capture_output=True, text=True)

    def run(self, *cmd):
        r = subprocess.run(list(cmd), cwd=self.dir, env=self.env, capture_output=True, text=True, timeout=300)
        return r.returncode, r.stdout + r.stderr


class CreateLabels(unittest.TestCase):
    def labels(self, cfg):
        p = Project(self, cfg)
        p.fake("gh")
        rc, out = p.run("bash", "scripts/create-labels.sh")
        self.assertEqual(rc, 0, out)
        for call in p.calls():
            self.assertTrue(call.startswith("label create ") and call.endswith(" --force"), call)
        return {c.split()[2] for c in p.calls()}

    def test_opencode_job_checkout_keeps_no_credentials(self):
        """The OpenCode action sets its own push credentials; a kept checkout header makes GitHub refuse the push."""
        wf = pathlib.Path(os.path.join(os.path.dirname(__file__), "..", "template/.github/workflows/agents.yml")).read_text(encoding="utf-8")
        job = wf[wf.index("\n  opencode:\n"):]
        step = job[job.index("actions/checkout"):]
        self.assertIn("persist-credentials: false", step[:step.index("- name:")])

    def test_opencode_usage_in_ci_says_why_or_counts_the_runner(self):
        """usage.py opencode: a session listed under another folder is counted on a CI runner (fresh, so it is
        this job's), and when nothing is counted the summary says why instead of a bare 'No session found'."""
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        sessions = json.dumps([{"id": "ses_1", "directory": "/elsewhere", "created": 1000, "updated": 5000}])
        export = json.dumps({"messages": [{"info": {"providerID": "p", "modelID": "m"}, "parts": [
            {"type": "step-finish", "tokens": {"input": 7, "output": 3, "cache": {"read": 2}}, "cost": 0.01}]}]})
        fake = os.path.join(d, "bin", "opencode")
        os.makedirs(os.path.dirname(fake))
        with open(fake, "w") as f:
            f.write(f"#!/bin/sh\n[ \"$1\" = export ] && echo 'Exporting...' && cat <<'E'\n{export}\nE\n"
                    f"[ \"$1\" = session ] && cat \"$LISTED\"\nexit 0\n")
        os.chmod(fake, 0o755)
        listed = os.path.join(d, "listed.json")
        script = os.path.join(TEMPLATE, "scripts", "usage.py")

        def run(ci, sessions_json):
            with open(listed, "w") as f:
                f.write(sessions_json)
            env = {k: v for k, v in os.environ.items() if k not in ("CI", "GITHUB_ACTIONS", "GITHUB_STEP_SUMMARY")}
            env.update(PATH=os.path.dirname(fake) + os.pathsep + env["PATH"], LISTED=listed, HOME=d)
            if ci:
                env["GITHUB_ACTIONS"] = "true"
            out = os.path.join(d, "u.jsonl")
            if os.path.exists(out):
                os.remove(out)
            r = subprocess.run([sys.executable, script, "opencode", "--json", out], capture_output=True, text=True,
                               cwd=d, env=env)
            self.assertEqual(r.returncode, 0, r.stderr)
            rows = []
            if os.path.exists(out):
                with open(out) as f:
                    rows = [json.loads(x) for x in f]
            return r.stdout, rows

        text, rows = run(True, sessions)
        self.assertEqual([(x["input"], x["output"], x["cost_usd"]) for x in rows], [(7, 3, 0.01)], text)
        text, rows = run(False, sessions)
        self.assertEqual(rows, [])
        self.assertIn("sessions are in /elsewhere", text)
        text, rows = run(True, "[]")
        self.assertIn("listed no session", text)

    def test_every_claude_role_can_deliver_a_task(self):
        """A role started in CI runs with the tools of its agent file: without Bash it cannot branch or open a
        pull request, and the run ends well with nothing."""
        folder = os.path.join(TEMPLATE, ".claude", "agents")
        for name in sorted(os.listdir(folder)):
            with self.subTest(agent=name), open(os.path.join(folder, name)) as f:
                tools = {t.strip() for t in f.read().split("\ntools:", 1)[1].split("\n", 1)[0].split(",")}
                self.assertIn("Bash", tools)
                self.assertTrue(tools & {"Write", "Edit"})

    def test_ci_runs_each_role_as_its_file_says(self):
        """agents.yml picks the Claude model (--model wins over the agent file) and the Codex effort from the
        label: both must agree with the role's files."""
        with open(os.path.join(TEMPLATE, ".github", "workflows", "agents.yml")) as f:
            lines = [x.strip() for x in f if x.strip().startswith(("MODEL: ${{ contains(", "effort: ${{ contains("))]
        self.assertEqual(len(lines), 2, lines)
        model, effort = (set(json.loads(x.split("fromJSON('", 1)[1].split("'", 1)[0])) for x in lines)
        folder = os.path.join(TEMPLATE, ".claude", "agents")
        for name in sorted(os.listdir(folder)):
            role = name[:-3]
            with self.subTest(agent=role):
                with open(os.path.join(folder, name)) as f:
                    family = f.read().split("\nmodel:", 1)[1].split("\n", 1)[0].strip()
                with open(os.path.join(TEMPLATE, ".codex", "agents", role + ".toml")) as f:
                    codex = f.read().split("model_reasoning_effort =", 1)[1].split("\n", 1)[0].strip().strip('"')
                self.assertEqual(f"agent:{role}" in model, family == "sonnet")
                self.assertEqual(f"agent:{role}" in effort, codex == "medium")

    @unittest.skipUnless(HAS_YAML, "needs PyYAML")
    def test_the_route_reacts_to_what_it_takes(self):
        """The "Seen" step of the route job: 👀 on the comment, or on the issue for a label, only when an agent
        owns the task, and a failed reaction never stops the agent."""
        with open(os.path.join(TEMPLATE, ".github", "workflows", "agents.yml")) as f:
            steps = yaml.safe_load(f)["jobs"]["route"]["steps"]
        step = next(s for s in steps if s.get("name") == "Seen")
        self.assertEqual(step["if"], "steps.owner.outputs.role != ''")
        self.assertTrue(step["continue-on-error"])
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        record = os.path.join(d, "record")
        put(os.path.join(d, "gh"), '#!/bin/bash\necho "$*" >> "$RECORD"\n', 0o755)
        for event, want in (("issues", "api repos/o/r/issues/5/reactions -f content=eyes --silent"),
                            ("issue_comment", "api repos/o/r/issues/comments/77/reactions -f content=eyes --silent"),
                            ("pull_request_review_comment",
                             "api repos/o/r/pulls/comments/77/reactions -f content=eyes --silent")):
            with self.subTest(event=event):
                if os.path.exists(record):
                    os.remove(record)
                env = dict(os.environ, PATH=d + os.pathsep + os.environ["PATH"], RECORD=record, GH_REPO="o/r",
                           EVENT=event, NUMBER="5", COMMENT="" if event == "issues" else "77")
                r = subprocess.run(["bash", "-e", "-c", step["run"]], capture_output=True, text=True, env=env)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                with open(record) as f:
                    self.assertEqual(f.read().strip(), want)

    @unittest.skipUnless(HAS_YAML and shutil.which("jq"), "needs PyYAML and jq")
    def test_a_task_with_no_result_is_said_on_the_issue(self):
        """The "No result" step of the claude job: no pull request and no new comment -> comment and fail."""
        with open(os.path.join(TEMPLATE, ".github", "workflows", "agents.yml")) as f:
            steps = yaml.safe_load(f)["jobs"]["claude"]["steps"]
        script = next(s for s in steps if s.get("name") == "No result")["run"]
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        with open(os.path.join(d, "gh"), "w") as f:
            f.write('''#!/bin/bash
jq_arg() { while [ $# -gt 0 ]; do [ "$1" = --jq ] && { echo "$2"; return; }; shift; done; }
case "$1 $2" in
  "api "*) echo 2026-01-02T00:00:00Z ;;
  "pr list") echo "$PRS" | jq -r "$(jq_arg "$@")" ;;
  "issue view") echo "$ISSUE_JSON" | jq -r "$(jq_arg "$@")" ;;
  "issue comment") echo said >> "$RECORD" ;;
esac
''')
        os.chmod(os.path.join(d, "gh"), 0o755)
        record = os.path.join(d, "record")
        closing = '[{"number": 9, "closingIssuesReferences": [{"number": 5}]}]'
        new = '{"comments": [{"createdAt": "2026-01-02T00:01:00Z"}]}'
        old = '{"comments": [{"createdAt": "2026-01-01T00:00:00Z"}]}'
        for prs, issue, silent in (("[]", old, True), (closing, old, False), ("[]", new, False)):
            with self.subTest(prs=prs, comments=issue):
                if os.path.exists(record):
                    os.remove(record)
                env = dict(os.environ, PATH=d + os.pathsep + os.environ["PATH"], PRS=prs, ISSUE_JSON=issue,
                           RECORD=record, ISSUE="5", GH_REPO="o/r", GITHUB_RUN_ID="1", RUN="url")
                r = subprocess.run(["bash", "-e", "-c", script], capture_output=True, text=True, env=env, cwd=d)
                self.assertEqual(r.returncode, 1 if silent else 0, r.stdout + r.stderr)
                self.assertEqual(os.path.exists(record), silent)

    @unittest.skipUnless(HAS_YAML, "needs PyYAML")
    def test_the_opencode_pr_job(self):
        """opencode-pr: the patch goes on a branch with a pull request that closes the issue; no change posts the
        message; neither says so and fails; a pull request GitHub refuses is said on the issue."""
        with open(os.path.join(TEMPLATE, ".github", "workflows", "agents.yml")) as f:
            steps = yaml.safe_load(f)["jobs"]["opencode-pr"]["steps"]
        script = next(x for x in steps if x.get("name") == "Open the pull request, or add to it")["run"]
        env = dict(os.environ, **GIT_ENV)

        def run(summary, change, refuse=False):
            d = tempfile.mkdtemp()
            self.addCleanup(shutil.rmtree, d, True)
            repo, origin, out = (os.path.join(d, x) for x in ("repo", "origin.git", "out"))
            os.makedirs(out)
            git = lambda *a, cwd=repo: subprocess.run(["git", *a], cwd=cwd, env=env, check=True,
                                                      capture_output=True, text=True).stdout
            git("init", "-q", "--bare", "-b", "main", origin, cwd=d)
            git("init", "-q", "-b", "main", repo, cwd=d)
            with open(os.path.join(repo, "a.md"), "w") as f:
                f.write("one\n")
            git("add", "-A")
            git("commit", "-q", "-m", "x")
            git("remote", "add", "origin", origin)
            patch = ""
            if change:
                with open(os.path.join(repo, "a.md"), "w") as f:
                    f.write("two\n")
                patch = git("diff", "--binary")
                git("checkout", "-q", "a.md")
            for name, text in (("change.patch", patch), ("summary.md", summary)):
                with open(os.path.join(out, name), "w") as f:
                    f.write(text)
            record = os.path.join(d, "record")
            with open(os.path.join(d, "gh"), "w") as f:
                f.write('#!/bin/sh\necho "$*" >> "$RECORD"\n[ "$1 $2" = "pr create" ] && { [ -z "$REFUSE" ] || exit 1; '
                        'echo https://example/pr/1; }\nexit 0\n')
            os.chmod(os.path.join(d, "gh"), 0o755)
            r = subprocess.run(["bash", "-e", "-c", script], cwd=repo, capture_output=True, text=True, env=dict(
                env, PATH=d + os.pathsep + env["PATH"], RECORD=record, RUNNER_TEMP=d, ROLE="writer", ISSUE="5",
                PR="", BRANCH="", GITHUB_RUN_ID="9", RUN="url", REFUSE="1" if refuse else ""))
            with open(record) as f:
                calls = f.read()
            branches = git("branch", "--list", cwd=origin)
            return r, calls, branches

        r, calls, branches = run("## Summary\ndone\n", True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("agent/writer-5-9", branches)
        self.assertIn("pr create --head agent/writer-5-9", calls)
        r, calls, branches = run("Checked, nothing to change.\n", False)
        self.assertEqual((r.returncode, branches), (0, ""), r.stderr)
        self.assertIn("issue comment 5 --body-file", calls)
        r, calls, _ = run("\n", False)
        self.assertEqual(r.returncode, 1)
        self.assertIn("without a change or a message", calls)
        r, calls, branches = run("done\n", True, refuse=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("could not be opened", calls)
        self.assertIn("agent/writer-5-9", branches)

    def test_full_profile(self):
        got = self.labels({"ci": "github", "tracker": "github",
                           "features": ["ci-agents", "dispatch", "split", "team-tasks"]})
        roles = {f"agent:{r}" for r in ("designer", "frontend", "backend", "optimizer", "devops", "security", "writer",
                                        "workflow")}
        self.assertEqual(got, roles | {"agent:team", "agent:split", "hold", "alignment-needed", "request", "ai-review", "security-scan",
                                       "runner:claude", "runner:opencode", "runner:codex"})

    def test_only_the_roles_of_the_project(self):
        got = self.labels({"ci": "github", "tracker": "github", "features": ["ci-agents"],
                           "roles": ["backend", "devops"]})
        self.assertEqual({g for g in got if g.startswith("agent:")}, {"agent:backend", "agent:devops"})
        self.assertNotIn("hold", got)                           # no dispatch feature


class SpecSyncHook(unittest.TestCase):
    """The local spec-sync: a merge on main that changes docs/design/ creates the issues."""

    def setUp(self):
        self.p = Project(self, {"ci": "none", "tracker": "local", "features": ["spec-sync"]})
        put(self.p.path(".agent-team", "config.json"), json.dumps({"tracker": "local", "starter": "print"}))
        put(self.p.path(".gitignore"), "docs/tasks/\n.fake-bin/\n.record\n")
        self.p.git("add", "-A")
        self.p.git("commit", "-q", "-m", "project")
        for name in ("post-merge", "post-commit"):            # as scripts/git-hooks/spec-sync.sh says
            os.symlink("../../scripts/git-hooks/spec-sync.sh", self.p.path(".git", "hooks", name))

    def tasks(self):
        d = self.p.path("docs", "tasks")
        return sorted(os.listdir(d)) if os.path.isdir(d) else []

    def test_merge_on_main_creates_the_issues(self):
        self.p.git("checkout", "-q", "-b", "design/shell")
        put(self.p.path("docs", "design", "shell.md"), SPEC)
        self.p.git("add", "-A")
        self.p.git("commit", "-q", "-m", "design: shell")
        self.assertEqual(self.tasks(), [])                     # not on main: nothing
        self.p.git("checkout", "-q", "main")
        r = self.p.git("merge", "-q", "--no-ff", "-m", "merge design", "design/shell")
        self.assertIn("spec-sync: docs/design/ changed on main", r.stdout + r.stderr)
        self.assertEqual(len(self.tasks()), 2, r.stdout + r.stderr)
        r = self.p.git("commit", "-q", "--allow-empty", "-m", "unrelated")
        self.assertNotIn("spec-sync", r.stdout + r.stderr)     # docs/design/ unchanged

    def test_failure_never_blocks_git(self):
        put(self.p.path(".agent-team", "config.json"), "{not json")
        put(self.p.path("docs", "design", "shell.md"), SPEC)
        self.p.git("add", "-A")
        r = self.p.git("commit", "-q", "-m", "design: shell")   # check=True: the commit succeeds
        self.assertIn("spec-sync", r.stderr)


class Skills(unittest.TestCase):
    def test_upgrade_shows_the_plan_before_it_applies(self):
        """Even when only the manifest version changes: the plan, the user's yes, then the changes."""
        with open(os.path.join(ROOT, "skills", "upgrade", "SKILL.md")) as f:
            text = f.read()
        plan, apply_ = text.index("## 3. Explain the plan"), text.index("## 4. Apply")
        section = text[plan:apply_]
        self.assertIn("wait for the yes before step 4", section)
        self.assertIn("the only change is the version", section)
        self.assertIn("apply, commit or push on your own", " ".join(section.split()))

    def test_install_skills_for_each_harness(self):
        p = Project(self, {"harnesses": ["claude", "codex", "opencode"], "ci": "none", "tracker": "local"})
        p.fake("npx")
        rc, out = p.run("bash", "scripts/install-skills.sh")
        self.assertEqual(rc, 0, out)
        calls = p.calls()
        self.assertTrue(calls)
        for c in calls:
            with self.subTest(call=c):
                self.assertTrue(c.startswith("skills add "), c)
                self.assertIn("-a claude-code -a codex -a opencode", c)
                self.assertTrue(c.endswith(" -y"), c)

    def test_install_skills_claude_only(self):
        p = Project(self, {"harnesses": ["claude"], "ci": "none", "tracker": "local"})
        p.fake("npx")
        self.assertEqual(p.run("bash", "scripts/install-skills.sh")[0], 0)
        self.assertTrue(all(" -a claude-code -y" in c and "codex" not in c for c in p.calls()))

    def test_check_skills(self):
        p = Project(self, {"harnesses": ["claude"], "ci": "none", "tracker": "local"})
        rc, out = p.run("bash", "scripts/check-skills.sh")
        self.assertEqual(rc, 1, out)                          # nothing installed yet: the preloaded skills are missing
        missing = sorted({line.split("'")[1] for line in out.splitlines() if line.startswith("MISSING")})
        self.assertTrue(missing)
        for s in missing:                                     # what install-skills.sh would add
            put(p.path(".claude", "skills", s, "SKILL.md"), f"---\nname: {s}\n---\n")
        put(p.path(".claude", "skills", missing[0], "scripts", "run.sh"), "echo\n")
        rc, out = p.run("bash", "scripts/check-skills.sh")
        self.assertEqual(rc, 0, out)
        self.assertIn("OK: every preloaded skill is installed", out)
        self.assertIn(f".claude/skills/{missing[0]}/scripts/run.sh", out)

    def test_install_skills_installs_what_the_agents_preload(self):
        """Every skill an agent preloads is one install-skills.sh installs, or one the template ships."""
        p = Project(self, {"harnesses": ["claude"], "ci": "none", "tracker": "local"})
        p.fake("npx")
        p.fake("claude")
        p.run("bash", "scripts/install-skills.sh")
        self.assertFalse([c for c in p.calls() if c.startswith("plugin ")])     # nobody chose a paid plugin
        with open(p.path(".claude", "settings.json")) as f:
            settings = json.load(f)
        self.assertNotIn("enabledPlugins", settings)
        settings["enabledPlugins"] = {"security-guidance@claude-plugins-official": True}
        put(p.path(".claude", "settings.json"), json.dumps(settings, indent=2))
        p.run("bash", "scripts/install-skills.sh")
        installed = set()
        for c in p.calls():
            args = c.split()
            installed |= {args[i + 1] for i, a in enumerate(args) if a == "-s"}
        rc, out = p.run("bash", "scripts/check-skills.sh")
        missing = {line.split("'")[1] for line in out.splitlines() if line.startswith("MISSING")}
        self.assertEqual(missing - installed, set())
        # the security role's on-demand skills, and the plugin the settings enable
        with open(os.path.join(TEMPLATE, "docs", "roles", "security.md")) as f:
            role = f.read()
        for skill in ("sharp-edges", "differential-review", "variant-analysis", "supply-chain-risk-auditor",
                      "agentic-actions-auditor"):
            self.assertIn(f"`{skill}`", role)
            self.assertIn(skill, installed)
        self.assertIn("plugin install security-guidance@claude-plugins-official --scope project", p.calls())


SCHEMA = shutil.which(os.environ.get("CHECK_JSONSCHEMA_BIN") or "check-jsonschema")


FAKE_FORGE = r"""#!/usr/bin/env python3
# gh and glab, answering from $STATE and recording every call in $RECORD
import json, os, re, sys
a = sys.argv[1:]
st = json.load(open(os.environ["STATE"]))
open(os.environ["RECORD"], "a").write(os.path.basename(sys.argv[0]) + " " + " ".join(a) + "\n")
def labels(n):
    return st["issues"].get(str(n), [])
if a[:2] == ["pr", "view"]:
    print(json.dumps(st["prs"][a[2]]))
elif a[:2] == ["pr", "list"]:
    n = int(re.search(r"\.number == (\d+)", a[a.index("--jq") + 1]).group(1))
    for num, p in st["prs"].items():
        if any(c["number"] == n for c in p["closingIssuesReferences"]):
            print(num, p["headRefName"]); break
elif a[:2] == ["mr", "list"]:
    print(json.dumps(st.get("branches", {}).get(a[a.index("--source-branch") + 1], [])))
elif a[0] == "api" and "/contents/" in a[1]:
    print(st.get("files", {}).get(a[1].split("/contents/")[1], ""), end="")
    sys.exit(0 if a[1].split("/contents/")[1] in st.get("files", {}) else 1)
elif a[0] == "api" and "/repository/files/" in a[1]:
    import urllib.parse
    f = urllib.parse.unquote(a[1].split("/repository/files/")[1].split("/raw")[0])
    print(st.get("files", {}).get(f, ""), end="")
elif a[0] == "api" and a[1].endswith("/closed_by"):
    print(json.dumps(st.get("mrs", {}).get(a[1].split("/")[-2], [])))
elif a[0] == "api" and "/collaborators/" in a[1]:
    print(st.get("perm", {}).get(a[1].split("/collaborators/")[1].split("/")[0], "read"))
elif a[:2] == ["issue", "view"] and "--output" in a:
    print(json.dumps({"labels": labels(a[2]), "description": st.get("bodies", {}).get(a[2], ""),
                      "state": "closed" if a[2] in st.get("closed", []) else "opened"}))
elif a[:2] == ["issue", "view"] and "state" in a:
    print("closed" if a[2] in st.get("closed", []) else "open")
elif a[:2] == ["issue", "view"] and "body" in a:
    print(st.get("bodies", {}).get(a[2], ""))
elif a[:2] == ["issue", "view"]:
    print("\n".join(labels(a[2])))
"""


class AgentOwner(unittest.TestCase):
    """ci/agent-owner.sh: the agent that starts a task is the only one that works on it."""

    def owner(self, state, *args, **env):
        p = Project(self, {"ci": "github", "tracker": "github", "features": ["ci-agents"]})
        for name in ("gh", "glab"):
            put(os.path.join(p.bin, name), FAKE_FORGE, 0o755)
        put(p.path(".state.json"), json.dumps(state))
        e = dict(p.env, STATE=p.path(".state.json"), DEFAULT_RUNNER="claude", **env)
        r = subprocess.run(["bash", "ci/agent-owner.sh", *args], cwd=p.dir, env=e, capture_output=True, text=True)
        out = dict(line.split("=", 1) for line in r.stdout.splitlines() if "=" in line)
        return r.returncode, out, r.stdout + r.stderr, p.calls()

    def test_a_task_records_its_tool(self):
        rc, out, log, calls = self.owner({"issues": {"5": ["agent:writer"]}, "prs": {}}, "github",
                                         EVENT="issues", NUMBER="5", LABEL="agent:writer", RECORD_RUNNER="1",
                                         RUNNERS='{"agent:writer":"opencode"}')
        self.assertEqual(rc, 0, log)
        self.assertEqual((out["role"], out["runner"], out["issue"], out["mode"]), ("writer", "opencode", "5", "task"))
        self.assertIn("gh issue edit 5 --add-label runner:opencode", calls)

    def test_a_request_is_flagged(self):
        """An issue with the request label has no spec: the prompts follow docs/agents/requests.md."""
        for labels, want in ((["agent:team", "request"], "true"), (["agent:team"], "false")):
            with self.subTest(labels=labels):
                rc, out, log, _ = self.owner({"issues": {"5": labels}, "prs": {}}, "github",
                                             EVENT="issues", NUMBER="5", LABEL="agent:team")
                self.assertEqual((rc, out["role"], out["request"]), (0, "team", want), log)

    def test_the_recorded_tool_wins(self):
        """Changing AGENT_RUNNERS does not move a task that has started."""
        rc, out, log, calls = self.owner({"issues": {"5": ["agent:writer", "runner:claude"]}, "prs": {}}, "github",
                                         EVENT="issues", NUMBER="5", LABEL="agent:writer", RECORD_RUNNER="1",
                                         RUNNERS='{"agent:writer":"opencode"}')
        self.assertEqual(out["runner"], "claude", log)
        self.assertFalse([c for c in calls if "edit" in c], calls)

    def test_a_comment_on_the_pull_request_reaches_its_owner(self):
        state = {"issues": {"5": ["agent:writer", "runner:opencode"]},
                 "prs": {"9": {"headRefName": "feat/5-guide", "isCrossRepository": False,
                               "closingIssuesReferences": [{"number": 5}]}}}
        rc, out, log, _ = self.owner(state, "github", EVENT="issue_comment", NUMBER="9", IS_PR="true")
        self.assertEqual(rc, 0, log)
        self.assertEqual((out["role"], out["runner"], out["issue"], out["pr"], out["branch"], out["mode"]),
                         ("writer", "opencode", "5", "9", "feat/5-guide", "iterate"))
        rc, out, log, _ = self.owner(state, "github", EVENT="issue_comment", NUMBER="5", IS_PR="false")
        self.assertEqual((out["pr"], out["branch"]), ("9", "feat/5-guide"), log)

    def test_a_pull_request_without_closes_reaches_the_issue_of_its_branch(self):
        state = {"issues": {"125": ["agent:frontend", "runner:claude"]},
                 "prs": {"131": {"headRefName": "frontend/125-config-form", "isCrossRepository": False,
                                 "closingIssuesReferences": []}}}
        rc, out, log, _ = self.owner(state, "github", EVENT="issue_comment", NUMBER="131", IS_PR="true")
        self.assertEqual((rc, out.get("role"), out.get("issue")), (0, "frontend", "125"), log)

    def test_only_writers_start_an_agent(self):
        """Whoever adds the label or writes the comment needs write access: a read-only
        collaborator, an organization member without access or triage start nothing."""
        state = {"issues": {"62": ["agent:devops"]}, "prs": {},
                 "perm": {"alberto": "admin", "dev": "write", "lead": "maintain", "reader": "read",
                          "triager": "triage"}}
        for sender, allowed in (("alberto", True), ("dev", True), ("lead", True), ("reader", False),
                                ("triager", False), ("stranger", False), ("dispatcher[bot]", True)):
            for event in ("issues", "issue_comment"):
                with self.subTest(sender=sender, event=event):
                    env = dict(EVENT=event, NUMBER="62", GH_REPO="o/r", SENDER=sender)
                    if event == "issues":
                        env["LABEL"] = "agent:devops"
                    else:
                        env["IS_PR"] = "false"
                    if sender == "stranger":
                        state["perm"]["stranger"] = "none"
                    rc, out, log, _ = self.owner(state, "github", **env)
                    self.assertEqual(rc, 0, log)
                    if allowed:
                        self.assertEqual(out.get("role"), "devops", log)
                    else:
                        self.assertNotIn("role", out, log)
                        self.assertIn("cannot write to the repository", out["why"])

    def test_the_allowed_users_narrow_it(self):
        state = {"issues": {"62": ["agent:devops"]}, "prs": {}, "perm": {"alberto": "admin", "dev": "write"}}
        env = dict(EVENT="issues", NUMBER="62", LABEL="agent:devops", GH_REPO="o/r",
                   ALLOWED_USERS="Alberto, someone-else")
        rc, out, log, _ = self.owner(state, "github", SENDER="alberto", **env)    # logins ignore case
        self.assertEqual(out.get("role"), "devops", log)
        rc, out, log, calls = self.owner(state, "github", SENDER="dev", **env)
        self.assertNotIn("role", out, log)
        self.assertIn("AGENT_ALLOWED_USERS", out["why"])
        self.assertFalse([c for c in calls if "collaborators" in c], calls)       # no API call needed
        rc, out, log, _ = self.owner(state, "github", SENDER="dispatcher[bot]", **env)
        self.assertEqual(out.get("role"), "devops", log)                         # an installed app

    def test_nobody_owns_it(self):
        prs = {"9": {"headRefName": "fix", "isCrossRepository": False, "closingIssuesReferences": []},
               "10": {"headRefName": "x", "isCrossRepository": True, "closingIssuesReferences": [{"number": 5}]}}
        state = {"issues": {"5": ["agent:backend"], "6": ["bug"]}, "prs": prs}
        for number, is_pr, why in (("9", "true", "closes no issue"), ("10", "true", "fork"),
                                   ("6", "false", "no agent:<role> label")):
            with self.subTest(number=number):
                rc, out, log, _ = self.owner(state, "github", EVENT="issue_comment", NUMBER=number, IS_PR=is_pr)
                self.assertEqual(rc, 0, log)
                self.assertNotIn("role", out)
                self.assertIn(why, out["why"])

    def test_gitlab_stops_another_tool_or_role(self):
        state = {"issues": {"5": ["agent:writer", "runner:opencode"], "6": ["agent:backend"]}, "prs": {}}
        rc, _, log, _ = self.owner(state, "gitlab", "claude", TASK_ID="5")
        self.assertEqual(rc, 1, log)
        self.assertIn("AI_FLOW_HARNESS=opencode", log)
        rc, _, log, _ = self.owner(state, "gitlab", "opencode", TASK_ID="5", AI_FLOW_ROLE="backend")
        self.assertEqual(rc, 1, log)
        rc, _, log, calls = self.owner(state, "gitlab", "codex", TASK_ID="6")
        self.assertEqual((rc, log.strip()), (0, "backend"))
        self.assertIn("glab issue update 6 --label runner:codex", calls)


class AgentStarted(unittest.TestCase):
    """ci/agent-started.sh: a GitLab agent job says it started, with the link to the job."""

    def started(self, state, **env):
        p = Project(self, {"ci": "gitlab", "tracker": "gitlab", "features": ["ci-agents"]})
        put(os.path.join(p.bin, "glab"), FAKE_FORGE, 0o755)
        put(p.path(".state.json"), json.dumps(state))
        e = dict(p.env, STATE=p.path(".state.json"), CI_DEFAULT_BRANCH="main", CI_JOB_URL="https://gl/job/3",
                 AI_FLOW_ROLE="frontend", **env)
        r = subprocess.run(["bash", "ci/agent-started.sh", "codex"], cwd=p.dir, env=e, capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr, [c for c in p.calls() if " note " in c]

    def test_a_task_says_it_on_the_issue(self):
        rc, log, notes = self.started({"issues": {}, "prs": {}}, TASK_ID="7", CI_COMMIT_REF_NAME="main")
        self.assertEqual(rc, 0, log)
        self.assertEqual(notes, ["glab issue note 7 --message The frontend agent (codex) started on this: "
                                 "https://gl/job/3. Its result comes when the job ends."])

    def test_iterating_says_it_on_the_merge_request(self):
        state = {"issues": {}, "prs": {}, "branches": {"agent/frontend-7": [{"iid": 12}]}}
        rc, log, notes = self.started(state, TASK_ID="7", CI_COMMIT_REF_NAME="agent/frontend-7")
        self.assertEqual(rc, 0, log)
        self.assertEqual(len(notes), 1, notes)
        self.assertTrue(notes[0].startswith("glab mr note 12 --message The frontend agent (codex) started"), notes)

    def test_nowhere_to_say_it(self):
        rc, log, notes = self.started({"issues": {}, "prs": {}}, CI_COMMIT_REF_NAME="main")
        self.assertEqual((rc, notes), (0, []), log)

    def test_every_gitlab_agent_job_says_it(self):
        """Each harness's job calls it after the owner check, and its failure never stops the agent."""
        with open(os.path.join(TEMPLATE, ".gitlab", "ci", "agents.yml")) as f:
            text = f.read()
        for h in ("claude", "codex", "opencode"):
            with self.subTest(harness=h):
                owner = text.index(f"./ci/agent-owner.sh gitlab {h})")
                self.assertIn(f"- ./ci/agent-started.sh {h} || true", text[owner:owner + 300])


class AgentStopped(unittest.TestCase):
    """ci/agent-stopped.sh: a task the agent stopped on without a pull request goes on hold."""

    def stopped(self, state, *args):
        p = Project(self, {"ci": "github", "tracker": "github", "features": ["ci-agents"]})
        for name in ("gh", "glab"):
            put(os.path.join(p.bin, name), FAKE_FORGE, 0o755)
        put(p.path(".state.json"), json.dumps(state))
        e = dict(p.env, STATE=p.path(".state.json"), CI_PROJECT_ID="42")
        r = subprocess.run(["bash", "ci/agent-stopped.sh", *args], cwd=p.dir, env=e, capture_output=True, text=True)
        edits = [c for c in p.calls() if " issue edit " in c or " issue update " in c or " issue comment " in c
                 or " issue note " in c]
        return r.returncode, r.stdout + r.stderr, edits

    def test_no_pull_request_puts_it_on_hold(self):
        rc, log, edits = self.stopped({"issues": {"5": ["agent:backend"]}, "prs": {}},
                                      "check", "github", "5", "https://run/1")
        self.assertEqual(rc, 0, log)
        self.assertIn("gh issue edit 5 --add-label hold", edits)
        self.assertTrue([c for c in edits if c.startswith("gh issue comment 5") and "https://run/1" in c], edits)

    def test_what_is_left_alone(self):
        pr = {"9": {"headRefName": "backend/5-x", "isCrossRepository": False, "closingIssuesReferences": [{"number": 5}]}}
        key = "## Task\nx\n<!-- key: docs/alignment/2026-12-12-1.md#1 -->"
        for name, issue, prs, bodies, held in (
                ("a pull request closes it", ["agent:backend"], pr, {}, False),
                ("already on hold", ["agent:backend", "hold"], {}, {}, False),
                ("security ends with a report", ["agent:security"], {}, {}, False),
                ("a request may end with a comment", ["agent:backend", "request"], {}, {}, False),
                ("an alignment follow-up always ends with a pull request", ["agent:backend", "request"], {},
                 {"5": key}, True),
                ("a CI change for the workflow role too", ["agent:workflow", "request"], {},
                 {"5": "## Task\nx\n<!-- workflow-patch: #9 -->"}, True)):
            with self.subTest(name):
                rc, log, edits = self.stopped({"issues": {"5": issue}, "prs": prs, "bodies": bodies},
                                              "check", "github", "5")
                self.assertEqual(rc, 0, log)
                self.assertEqual("gh issue edit 5 --add-label hold" in edits, held, edits)

    def test_a_follow_up_the_agent_closed_is_not_stopped(self):
        key = "## Task\nx\n<!-- key: docs/alignment/2026-12-12-1.md#1 -->"
        for tracker in ("github", "gitlab"):
            with self.subTest(tracker):
                rc, log, edits = self.stopped({"issues": {"5": ["agent:backend", "request"]}, "prs": {},
                                               "bodies": {"5": key}, "closed": ["5"]}, "check", tracker, "5")
                self.assertEqual((rc, edits), (0, []), log)

    def test_a_follow_up_already_ticked_on_the_default_branch_is_closed(self):
        key = "## Task\nx\n<!-- key: docs/alignment/2026-12-12-1.md#2 -->"
        entry = "---\nstatus: %s\n---\n\n## Follow-up actions\n- [ ] writer: a\n- [%s] devops: b\n\n## Resolution\n"
        for tracker in ("github", "gitlab"):
            for name, text, closed in (("ticked", entry % ("open", "x"), True),
                                       ("resolved", entry % ("resolved", "x"), True),
                                       ("not ticked", entry % ("open", " "), False),
                                       ("no such entry", None, False)):
                with self.subTest(tracker=tracker, case=name):
                    files = {} if text is None else {"docs/alignment/2026-12-12-1.md": text}
                    rc, log, edits = self.stopped({"issues": {"5": ["agent:devops", "request"]}, "prs": {},
                                                   "bodies": {"5": key}, "files": files}, "check", tracker, "5")
                    self.assertEqual(rc, 0, log)
                    held = [c for c in edits if "--add-label hold" in c or "--label hold" in c]
                    self.assertEqual(bool(held), not closed, edits)
                    self.assertEqual("closed" in log, closed, log)

    def test_resume_removes_hold(self):
        rc, log, edits = self.stopped({"issues": {"5": ["agent:backend", "hold"]}, "prs": {}}, "resume", "github", "5")
        self.assertEqual((rc, edits), (0, ["gh issue edit 5 --remove-label hold"]), log)
        rc, log, edits = self.stopped({"issues": {"5": ["agent:backend"]}, "prs": {}}, "resume", "github", "5")
        self.assertEqual((rc, edits), (0, []), log)

    def test_gitlab(self):
        mr = {"7": [{"iid": 3, "state": "opened"}]}
        rc, log, edits = self.stopped({"issues": {"7": ["agent:frontend"]}, "prs": {}, "mrs": mr}, "check", "gitlab", "7")
        self.assertEqual((rc, edits), (0, []), log)
        closed = {"7": [{"iid": 3, "state": "closed"}]}
        rc, log, edits = self.stopped({"issues": {"7": ["agent:frontend"]}, "prs": {}, "mrs": closed},
                                      "check", "gitlab", "7")
        self.assertEqual(rc, 0, log)
        self.assertIn("glab issue update 7 --label hold", edits)
        self.assertTrue([c for c in edits if c.startswith("glab issue note 7")], edits)
        rc, log, edits = self.stopped({"issues": {"7": ["agent:frontend", "hold"]}, "prs": {}}, "resume", "gitlab", "7")
        self.assertEqual((rc, edits), (0, ["glab issue update 7 --unlabel hold"]), log)


class AlignmentResolve(unittest.TestCase):
    """scripts/alignment.py resolve and ci/alignment-resolve.sh: an entry whose boxes are all ticked but
    still open (two tasks ticked the last two boxes at once) is resolved in a request of its own."""

    ENTRY = "---\nstatus: open\n---\n\n## Follow-up actions\n- [x] backend: a\n- [%s] frontend: b\n\n## Resolution\n<!-- filled in -->\n"

    def project(self, ticked):
        p = Project(self, {"ci": "github", "tracker": "github", "features": ["ci-agents"]})
        put(p.path("docs/alignment/2026-12-01-1.md"), self.ENTRY % ("x" if ticked else " "))
        return p

    def test_resolves_only_the_complete_entries(self):
        for ticked in (True, False):
            with self.subTest(ticked=ticked):
                p = self.project(ticked)
                r = subprocess.run(["python3", "scripts/alignment.py", "resolve"], cwd=p.dir, env=p.env,
                                   capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stderr)
                text = pathlib.Path(p.path("docs/alignment/2026-12-01-1.md")).read_text(encoding="utf-8")
                self.assertEqual("status: resolved" in text, ticked, text)
                self.assertEqual("Resolved by the CI" in text, ticked, text)
                self.assertNotIn("in parallel", text)
                self.assertEqual("2026-12-01-1.md" in r.stdout, ticked, r.stdout)

    def test_the_ci_calls_it(self):
        for rel in (".github/workflows/alignment-resolve.yml", ".gitlab/ci/agents.yml"):
            with self.subTest(rel):
                with open(os.path.join(TEMPLATE, rel)) as f:
                    self.assertIn("./ci/alignment-resolve.sh", f.read())

    def test_a_request_without_the_pr_token_says_why_it_has_no_checks(self):
        with open(os.path.join(TEMPLATE, ".github/workflows/alignment-resolve.yml")) as f:
            self.assertIn("PR_WITH_WORKFLOW_TOKEN: ${{ secrets.AGENT_PR_TOKEN == '' }}", f.read())
        with open(os.path.join(TEMPLATE, "ci/alignment-resolve.sh")) as f:
            text = f.read()
        self.assertIn('"${PR_WITH_WORKFLOW_TOKEN:-}" = true', text)
        self.assertIn("starts no checks", text)


FAKE_GH_REQUEST = r"""#!/usr/bin/env python3
# gh for ci/workflow-request.sh: answers from $STATE, records every call in $RECORD
import json, os, sys
a = sys.argv[1:]
st = json.load(open(os.environ["STATE"]))
open(os.environ["RECORD"], "a").write(" ".join(a) + "\n")
if a[:2] == ["pr", "view"]:
    print(st["pr"]["body" if "body" in a else "title"])
elif a[:2] == ["pr", "list"]:
    print(st.get("closing", ""))
elif a[:2] == ["issue", "list"]:
    print(st.get("existing", ""))
elif a[:2] == ["issue", "create"]:
    print("https://github.com/o/r/issues/77")
elif a[:2] == ["issue", "edit"] and os.environ.get("GH_TOKEN") != "dispatch":
    sys.exit(1)
"""


class WorkflowRequest(unittest.TestCase):
    """ci/workflow-request.sh: the workflow patch of a pull request becomes a request for the workflow role."""

    PATCH = "## Summary\nx\n## Workflow patch (apply by hand)\n```diff\n+      - run: make proto\n```\n## Not done\nx\n"

    def run_it(self, state, *args, dispatch=""):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        put(os.path.join(d, "gh"), FAKE_GH_REQUEST, 0o755)
        put(os.path.join(d, "state.json"), json.dumps(state))
        record = os.path.join(d, "record")
        env = dict(os.environ, PATH=d + os.pathsep + os.environ["PATH"], STATE=os.path.join(d, "state.json"),
                   RECORD=record, GH_TOKEN="job", DISPATCH_TOKEN=dispatch)
        r = subprocess.run(["bash", os.path.join(TEMPLATE, "ci", "workflow-request.sh"), *args], env=env,
                           capture_output=True, text=True)
        calls = pathlib.Path(record).read_text(encoding="utf-8").splitlines() if os.path.exists(record) else []
        return r, calls

    def test_a_patch_opens_a_request(self):
        r, calls = self.run_it({"pr": {"body": self.PATCH, "title": "[proto] x"}}, "9")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len([c for c in calls if c.startswith("issue create")]), 1, calls)
        text = "\n".join(calls)                     # the body spans several lines of the record
        self.assertIn("make proto", text)
        self.assertIn("<!-- workflow-patch: #9 --> --label request", text)
        comment = [c for c in calls if c.startswith("pr comment 9")]
        self.assertTrue(comment and "Add the `agent:workflow` label to #77" in comment[0], calls)

    def test_with_the_dispatch_token_it_starts(self):
        r, calls = self.run_it({"pr": {"body": self.PATCH, "title": "x"}}, "9", dispatch="dispatch")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("issue edit 77 --add-label agent:workflow", calls)
        self.assertTrue([c for c in calls if c.startswith("pr comment 9") and "starts on it" in c], calls)

    def test_what_opens_nothing(self):
        for name, state, args in (("no patch", {"pr": {"body": "## Summary\nx\n", "title": "x"}}, ["9"]),
                                  ("already requested", {"pr": {"body": self.PATCH, "title": "x"}, "existing": "70"}, ["9"]),
                                  ("no pull request closes the issue", {"pr": {"body": self.PATCH, "title": "x"}},
                                   ["--issue", "5"])):
            with self.subTest(name):
                r, calls = self.run_it(state, *args)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertFalse([c for c in calls if c.startswith("issue create")], calls)

    def test_the_agent_jobs_call_it(self):
        with open(os.path.join(TEMPLATE, ".github", "workflows", "agents.yml")) as f:
            text = f.read()
        self.assertEqual(text.count("./ci/workflow-request.sh"), 6, "claude, opencode-pr and codex-pr: PR or --issue")


class PrSections(unittest.TestCase):
    """ci/pr-sections.sh names the sections of docs/agents/merge-requests.md a description lacks."""

    def run_it(self, body, issue="12"):
        r = subprocess.run(["bash", os.path.join(TEMPLATE, "ci", "pr-sections.sh"), "-", issue], input=body,
                           capture_output=True, text=True)
        return r.returncode, r.stdout.split("\n")[:-1]

    def test_complete(self):
        body = ("## Summary\nx\n## Evidence\nx\n**Merge danger**: two-way\n## Not done\n### Reviewer checks\n"
                "## Alignment impact\nnone\n## Dependencies\nnone\n\nCloses #12\n")
        self.assertEqual(self.run_it(body), (0, []))

    def test_missing(self):
        rc, missing = self.run_it("## Summary\nCloses #3\n")
        self.assertEqual(rc, 1)
        self.assertEqual(missing, ["Evidence", "Merge danger", "Not done", "Reviewer checks", "Alignment impact",
                                   "Dependencies", "Closes #12"])

    def test_the_workflow_role_explains_the_ci_change(self):
        body = ("## Summary\nx\n## Evidence\nx\n## Merge danger\nx\n## Not done\n## Reviewer checks\n"
                "## Alignment impact\nnone\n## Dependencies\nnone\n\nCloses #12\n")
        run = lambda text, role: subprocess.run(["bash", os.path.join(TEMPLATE, "ci", "pr-sections.sh"), "-", "12", role],
                                                input=text, capture_output=True, text=True)
        r = run(body, "workflow")
        self.assertEqual((r.returncode, r.stdout), (1, "CI change\n"))
        self.assertEqual(run(body.replace("## Not done", "## CI change\nci.yml: x\n## Not done"), "workflow").returncode, 0)
        self.assertEqual(run(body, "devops").returncode, 0)

    def test_the_merge_request_sections_are_the_checked_ones(self):
        text = pathlib.Path(os.path.join(TEMPLATE, "docs", "agents", "merge-requests.md")).read_text(encoding="utf-8")
        for s in ("Summary", "Evidence", "Merge danger", "Not done", "Reviewer checks", "Alignment impact", "Dependencies"):
            self.assertIn(f"**{s}**", text)


@unittest.skipUnless(HAS_YAML, "PyYAML not installed")
class CiOk(unittest.TestCase):
    """ci-ok is the check to require on main: it must wait for every job that has to pass."""

    def setUp(self):
        import yaml
        with open(os.path.join(TEMPLATE, ".github", "workflows", "ci.yml")) as f:
            self.jobs = yaml.safe_load(f)["jobs"]

    def test_it_needs_the_jobs_that_gate_a_change(self):
        needs = set(self.jobs["ci-ok"]["needs"])
        self.assertEqual(needs, {"build-test", "static-analysis", "sbom-licenses", "ui", "vulnerabilities"})
        self.assertTrue(needs <= set(self.jobs))

    def test_it_runs_even_when_a_job_fails_and_fails_on_failure_or_cancel(self):
        job = self.jobs["ci-ok"]
        self.assertEqual(job["if"], "always()")
        script = job["steps"][0]["run"]
        for result in ("failure", "cancelled"):
            self.assertIn(f'*" {result} "*', script)
        self.assertNotIn("skipped", script)


@unittest.skipUnless(HAS_YAML, "PyYAML not installed")
class WeeklyScan(unittest.TestCase):
    """Every week the CI scans main again, without the build and the tests, and a
    failure reaches an issue on both platforms."""

    def load(self, *path):
        import yaml
        with open(os.path.join(TEMPLATE, *path)) as f:
            return yaml.safe_load(f)

    def test_github(self):
        wf = self.load(".github", "workflows", "ci.yml")
        self.assertTrue(wf[True]["schedule"][0]["cron"])           # PyYAML reads the key `on` as True
        jobs = wf["jobs"]
        for job in ("build-test", "ui", "reference-docs"):
            self.assertEqual(jobs[job]["if"], "github.event_name != 'schedule'", job)
        for job in ("static-analysis", "sbom-licenses", "vulnerabilities"):
            self.assertNotIn("if", jobs[job], job)
        alert = jobs["security-alert"]
        self.assertEqual(set(alert["needs"]), {"static-analysis", "sbom-licenses", "vulnerabilities"})
        self.assertEqual(alert["if"], "always() && github.event_name == 'schedule'")
        self.assertEqual(alert["permissions"], {"issues": "write"})
        self.assertIn("event_name", wf["concurrency"]["group"])   # a push to main never cancels it

    def test_gitlab(self):
        ci = self.load(".gitlab", "ci", "ci.yml")
        for job in ("build", "test", "reference-docs"):
            self.assertIn(".not-weekly", ci[job]["extends"], job)
        self.assertIn('$CI_PIPELINE_SOURCE == "schedule"', ci["ui"]["rules"][0]["if"])
        alert = ci["security-alert"]
        self.assertEqual(alert["stage"], ".post")
        self.assertEqual(alert["rules"], [{"if": '$CI_PIPELINE_SOURCE == "schedule" && $GITLAB_ACCESS_TOKEN',
                                           "when": "on_failure"}])


@unittest.skipUnless(HAS_YAML, "PyYAML not installed")
class OwnCi(unittest.TestCase):
    """"project_ci": "own" keeps the project's CI: the template's ci.yml is not
    installed, and security.yml runs the same scan jobs next to it."""

    def load(self, *path):
        import yaml
        with open(os.path.join(TEMPLATE, *path)) as f:
            return yaml.safe_load(f)

    def test_the_profile_picks_one_or_the_other(self):
        comps = profile.Components.load(TEMPLATE)
        files = (".github/workflows/ci.yml", ".github/workflows/security.yml",
                 ".gitlab/ci/ci.yml", ".gitlab/ci/security.yml")
        for project_ci, wanted in (("template", (True, False, True, False)), ("own", (False, True, False, True))):
            active, _ = profile.tags({"ci": "both", "project_ci": project_ci})
            self.assertEqual(tuple(comps.wanted(f, active) for f in files), wanted, project_ci)
        self.assertNotIn("own_ci", profile.tags({})[0])              # an existing config keeps the template's CI
        with self.assertRaises(profile.ProfileError):
            profile.resolve({"project_ci": "mine"})

    def test_github_security_jobs_are_the_ci_ones(self):
        ci = self.load(".github", "workflows", "ci.yml")
        sec = self.load(".github", "workflows", "security.yml")
        for job in ("static-analysis", "sbom-licenses", "vulnerabilities", "security-alert"):
            self.assertEqual(sec["jobs"][job], ci["jobs"][job], job)
        self.assertEqual(sec[True], ci[True])                          # same triggers, the weekly scan included
        self.assertEqual(sec["permissions"], ci["permissions"])
        ok = sec["jobs"]["security-ok"]
        self.assertEqual(set(ok["needs"]), {"static-analysis", "sbom-licenses", "vulnerabilities"})
        self.assertEqual(ok["steps"], ci["jobs"]["ci-ok"]["steps"])
        self.assertNotEqual(sec["concurrency"]["group"], ci["concurrency"]["group"])

    def test_gitlab_security_jobs_are_the_ci_ones(self):
        ci = self.load(".gitlab", "ci", "ci.yml")
        sec = self.load(".gitlab", "ci", "security.yml")
        base = {k: v for k, v in sec[".security"].items() if k != "stage"}
        self.assertEqual(base, ci[".ci"])
        for name in ("static-analysis", "sbom-licenses", "vulnerabilities"):
            mine, theirs = dict(sec["security-" + name]), dict(ci[name])
            self.assertEqual(mine.pop("extends"), ".security")
            self.assertEqual(theirs.pop("extends"), ".ci")
            theirs.pop("stage")
            if "needs" in theirs:
                theirs["needs"] = ["security-" + n for n in theirs["needs"]]
            self.assertEqual(mine, theirs, name)
        alert, theirs = dict(sec["security-alert"]), dict(ci["security-alert"])
        self.assertEqual(alert.pop("needs"), ["security-" + n for n in theirs.pop("needs")])
        alert.pop("script"); theirs.pop("script")
        self.assertEqual(alert, theirs)
        # no job name of the project's pipeline is taken
        self.assertTrue(all(k.startswith(("security-", ".security")) for k in sec))


class AnonymizeQueries(unittest.TestCase):
    """The anonymize-queries skill and its check: both copies of the skill are
    the same file, every tool runs the check, and the check
    lets technical queries through and blocks what identifies the project."""
    HOOK = os.path.join(ROOT, "template/scripts/hooks/web-query.sh")
    SENTINEL = "Every query sent outside is stored by someone else"

    def test_the_copies_are_equal(self):
        copies = ["template/.claude/skills/anonymize-queries/SKILL.md", "template/.agents/skills/anonymize-queries/SKILL.md"]
        texts = [pathlib.Path(os.path.join(ROOT, p)).read_text(encoding="utf-8") for p in copies]
        self.assertEqual(texts[1], texts[0], f"{copies[1]} differs from {copies[0]}")
        self.assertTrue(texts[0].startswith("---\nname: anonymize-queries\n"))
        self.assertIn(self.SENTINEL, texts[0])   # what the hook looks for in the transcript
        self.assertTrue(os.access(self.HOOK, os.X_OK))

    def test_every_tool_runs_the_check(self):
        t = os.path.join(ROOT, "template")
        self.assertIn("`anonymize-queries` skill", pathlib.Path(os.path.join(t, "AGENTS.md")).read_text(encoding="utf-8"))
        claude = json.loads(pathlib.Path(os.path.join(t, ".claude/settings.json")).read_text(encoding="utf-8"))["hooks"]["PreToolUse"]
        m = [h for h in claude if any("web-query.sh" in c["command"] for c in h["hooks"])]
        self.assertEqual(len(m), 1)
        for tool in ("WebSearch", "WebFetch", "mcp__web__search"):
            self.assertRegex(tool, "^(" + m[0]["matcher"] + ")$")
        codex = json.loads(pathlib.Path(os.path.join(t, ".codex/hooks.json")).read_text(encoding="utf-8"))["hooks"]["PreToolUse"]
        self.assertTrue(any("web-query.sh" in c["command"] and h["matcher"] == "^mcp__web__" for h in codex for c in h["hooks"]))
        self.assertRegex(pathlib.Path(os.path.join(t, ".codex/config.toml")).read_text(encoding="utf-8"), r'(?m)^web_search = "disabled"$')
        components = json.loads(pathlib.Path(os.path.join(t, "scripts/agentteam/components.json")).read_text(encoding="utf-8"))["files"]
        self.assertLess(components.index(["scripts/hooks/web-query.sh", ""]),
                        components.index(["scripts/hooks/*", "harness_claude or harness_codex"]))
        # web-query.sh sources _note.sh: a project of OpenCode alone has both
        self.assertLess(components.index(["scripts/hooks/_note.sh", ""]),
                        components.index(["scripts/hooks/*", "harness_claude or harness_codex"]))

    def test_a_project_of_opencode_alone_has_what_the_hook_sources(self):
        with tempfile.TemporaryDirectory() as d:
            profile.render_tree(TEMPLATE, d, {"harnesses": ["opencode"], "ci": "github", "tracker": "github", "features": []})
            for f in ("web-query.sh", "_note.sh"):
                self.assertTrue(os.path.exists(os.path.join(d, "scripts", "hooks", f)), f)

    def run_hook(self, tool, text, project, transcript=True, terms=None):
        tr = os.path.join(project, "transcript.jsonl")
        with open(tr, "w", encoding="utf-8") as f:
            f.write(json.dumps({"content": self.SENTINEL}) if transcript else "{}")
        if terms is not None:
            os.makedirs(os.path.join(project, "docs/general"), exist_ok=True)
            with open(os.path.join(project, "docs/general/private-terms.txt"), "w", encoding="utf-8") as f:
                f.write(terms)
        key = "url" if tool in ("WebFetch", "webfetch") else "query"
        payload = {"tool_name": tool, "tool_input": {key: text}, "cwd": project, "transcript_path": tr}
        r = subprocess.run([self.HOOK], input=json.dumps(payload), capture_output=True, text=True)
        return r.returncode, r.stderr

    def test_the_check(self):
        with tempfile.TemporaryDirectory() as d:
            project = os.path.join(d, "acme-billing")
            os.makedirs(project)
            subprocess.run(["git", "init", "-q", project], check=True)
            subprocess.run(["git", "-C", project, "remote", "add", "origin",
                            "git@github.com:acmecorp/acme-billing.git"], check=True)
            passes = [
                ("WebSearch", "TypeError cannot read properties of undefined reading field typescript 5"),
                ("WebSearch", "prisma 5 findMany include duplicate rows"),
                ("WebSearch", "node listen EADDRINUSE 127.0.0.1 port 3000"),
                ("WebSearch", "github actions runner ubuntu cache restore"),
                ("WebFetch", "https://stackoverflow.com/questions/12345678/how-to-fix-typeerror-cannot-read-properties-of-undefined"),
                ("mcp__web__search", "python 3.12.1 asyncio TaskGroup cancel"),
                ("webfetch", "https://docs.python.org/3/library/asyncio-task.html"),
            ]
            blocked = [
                ("WebSearch", "error at /home/anna/src/tax.ts:42", "absolute path"),
                ("WebSearch", "C:\\Users\\anna\\app crash", "absolute path"),
                ("WebSearch", "ECONNREFUSED 10.12.0.7:5432", "IP address"),
                ("WebSearch", "connect db-prod.acme.internal refused", "internal host"),
                ("WebSearch", "mail to anna@example.com bounced", "email"),
                ("WebSearch", "token ghp_abcdefghijklmnopqrstuvwxyz0123 invalid", "secret"),
                ("WebFetch", "https://example.com/api?api_key=abc123", "secret"),
                ("WebSearch", "jwt eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0 invalid", "secret"),
                ("WebSearch", "commit 9a82e18f3c2b4d5e6f708192a3b4c5d6e7f80910 broke the build", "long random string"),
                ("WebSearch", "acme-billing invoices endpoint 500", "acme-billing"),
                ("WebSearch", "Acmecorp deploy fails", "acmecorp"),
                ("mcp__web__search", "falcon importer timeout", "falcon"),
            ]
            terms = "# comment\nfalcon\nabc\n"
            for tool, text in passes:
                code, err = self.run_hook(tool, text, project, terms=terms)
                self.assertEqual(code, 0, f"{text}: {err}")
            for tool, text, why in blocked:
                code, err = self.run_hook(tool, text, project, terms=terms)
                self.assertEqual(code, 2, text)
                self.assertIn(why, err, text)
            # a word under four letters is ignored; "!word" lets a default term through
            self.assertEqual(self.run_hook("WebSearch", "abc framework error", project, terms=terms)[0], 0)
            self.assertEqual(self.run_hook("WebSearch", "Acmecorp deploy fails", project, terms="!acmecorp\n")[0], 0)
            # the first query of a session waits for the skill
            code, err = self.run_hook("WebSearch", "prisma 5 findMany", project, transcript=False)
            self.assertEqual(code, 2)
            self.assertIn("anonymize-queries", err)

    @unittest.skipUnless(shutil.which("node"), "node not installed")
    def test_the_opencode_plugin(self):
        """One default export for OpenCode 1.x (server) and 2.x (id, setup); the
        real sessions are in test_sessions.py."""
        plugin = os.path.join(ROOT, "template/.opencode/plugins/anonymize-queries.js")
        script = """
const plugin = (await import(process.argv[1])).default
const one = (await plugin.server({}))["tool.execute.before"]
let two
await plugin.setup({ tool: { hook: async (name, fn) => { if (name === "execute.before") two = fn } } })
const calls = [["websearch", {query: "vite 5 hmr docker"}], ["websearch", {query: "error in /home/anna/x.ts"}],
               ["webfetch", {url: "http://10.0.0.5/admin"}], ["web_search", {query: "bob@example.com"}],
               ["web.search", {query: "bob@example.com"}], ["read", {filePath: "/home/anna/x"}]]
for (const run of [(tool, args) => one({ tool }, { args }), (tool, input) => two({ tool, input })]) {
  const out = []
  for (const [tool, args] of calls) {
    try { await run(tool, args); out.push("pass") } catch (e) { out.push("block") }
  }
  console.log(plugin.id, out.join(" "))
}
"""
        r = subprocess.run(["node", "--input-type=module", "-e", script, plugin], capture_output=True, text=True)
        self.assertEqual(r.stdout.splitlines(), ["anonymize-queries pass block block block block pass"] * 2, r.stderr)


@unittest.skipUnless(HAS_YAML, "PyYAML not installed")
class WhoStartsAgents(unittest.TestCase):
    """Every GitHub workflow that runs a model checks who asked (ci/agent-sender.sh)
    before the job that spends the subscription."""

    def load(self, name):
        import yaml
        with open(os.path.join(TEMPLATE, ".github", "workflows", name)) as f:
            return yaml.safe_load(f)["jobs"]

    def runs_sender(self, steps):
        return any("agent-sender.sh" in str(st.get("run", "")) and "SENDER" in st.get("env", {}) for st in steps)

    def test_route_passes_the_sender(self):
        env = self.load("agents.yml")["route"]["steps"][1]["env"]
        self.assertEqual(env["SENDER"], "${{ github.event.sender.login }}")
        self.assertEqual(env["ALLOWED_USERS"], "${{ vars.AGENT_ALLOWED_USERS }}")
        self.assertNotIn("CHECK_SENDER", env)
        for job in ("claude", "opencode", "codex"):
            self.assertIn("needs.route.outputs.role != ''", self.load("agents.yml")[job]["if"], job)

    def test_claude_mentions(self):
        jobs = self.load("claude.yml")
        self.assertIn("author_association", jobs["owner"]["if"])
        self.assertTrue(self.runs_sender(jobs["owner"]["steps"]))
        self.assertIn("needs.owner.outputs.allowed == 'true'", jobs["claude"]["if"])

    def test_review_split_and_dispatch(self):
        review = self.load("claude-review.yml")
        self.assertTrue(self.runs_sender(review["sender"]["steps"]))
        self.assertEqual(review["sender"]["steps"][0]["with"]["ref"], "${{ github.event.repository.default_branch }}")
        for job in ("standards", "spec"):
            self.assertEqual(review[job]["needs"], "sender", job)
        for name, job in (("split.yml", "split"), ("dispatch.yml", "dispatch")):
            steps = self.load(name)[job]["steps"]
            i = next(n for n, st in enumerate(steps) if "agent-sender.sh" in str(st.get("run", "")))
            self.assertTrue(self.runs_sender(steps), name)
            later = [str(st.get("run", "")) + str(st.get("uses", "")) for st in steps[i + 1:]]
            self.assertTrue(any("claude-code-action" in x or "dispatch.py" in x for x in later), name)


@unittest.skipUnless(HAS_YAML, "PyYAML not installed")
class PushCredentials(unittest.TestCase):
    """Whose token `git push` uses. actions/checkout keeps the job token where claude-code-action does not look for
    it (includeIf): the agent's push is then of github-actions[bot], and the CI of an open pull request waits for a
    manual approval (action_required)."""

    def jobs(self):
        folder = os.path.join(TEMPLATE, ".github", "workflows")
        for name in sorted(os.listdir(folder)):
            with open(os.path.join(folder, name)) as f:
                wf = yaml.safe_load(f)
            for job, spec in wf["jobs"].items():
                yield f"{name}:{job}", spec, spec.get("permissions", wf.get("permissions")) or {}

    @staticmethod
    def uses(step, action):
        return str(step.get("uses", "")).startswith(action + "@")

    @staticmethod
    def keeps_token(step):
        return step.get("with", {}).get("persist-credentials") is not False

    def test_claude_pushes_with_its_own_token(self):
        pushing = set()
        for name, job, permissions in self.jobs():
            steps = job["steps"]
            actions = [i for i, s in enumerate(steps) if self.uses(s, "anthropics/claude-code-action")]
            if not actions:
                continue
            # without a prompt the action allows git add, commit and push by itself
            mention = any("prompt" not in steps[i]["with"] for i in actions)
            if not (mention or permissions == "write-all" or "write" == dict(permissions).get("contents")
                    or "Bash(git" in str(job)):
                continue
            pushing.add(name)
            with self.subTest(job=name):
                checkouts = [i for i, s in enumerate(steps) if self.uses(s, "actions/checkout")]
                self.assertTrue(checkouts)
                for i in checkouts:
                    self.assertFalse(self.keeps_token(steps[i]), "the checkout needs persist-credentials: false")
                before = "\n".join(s.get("run", "") for s in steps[checkouts[0]:actions[0]])
                self.assertEqual("git remote set-url origin" in before, mention,
                                 "without a prompt, and only then, the action fetches before it sets its token")
                for s in steps:
                    self.assertNotRegex(s.get("run", ""), r"\bgit (push|fetch|pull|ls-remote)\b")
                    self.assertNotIn("alignment-resolve.sh", s.get("run", ""))
        self.assertEqual(pushing, {"agents.yml:claude", "claude.yml:claude"})

    def test_the_jobs_that_push_by_themselves_keep_the_token(self):
        found = set()
        for name, job, _ in self.jobs():
            if any("git push" in s.get("run", "") or "alignment-resolve.sh" in s.get("run", "") for s in job["steps"]):
                found.add(name)
                self.assertTrue(all(self.keeps_token(s) for s in job["steps"] if self.uses(s, "actions/checkout")), name)
        self.assertEqual(found, {"agents.yml:opencode-pr", "agents.yml:codex-pr", "alignment-resolve.yml:resolve"})

    def test_the_first_fetch_of_a_mention(self):
        """The step of claude.yml puts the job token in the origin URL, on GitHub Enterprise too."""
        with open(os.path.join(TEMPLATE, ".github", "workflows", "claude.yml")) as f:
            steps = yaml.safe_load(f)["jobs"]["claude"]["steps"]
        script = next(s["run"] for s in steps if "git remote set-url origin" in s.get("run", ""))
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        subprocess.run(["git", "init", "-q", d], check=True)
        subprocess.run(["git", "-C", d, "remote", "add", "origin", "https://github.com/o/r"], check=True)
        for server in ("github.com", "git.example.com"):
            env = dict(os.environ, TOKEN="t0k", GITHUB_SERVER_URL=f"https://{server}", GITHUB_REPOSITORY="o/r")
            subprocess.run(["bash", "-e", "-c", script], cwd=d, env=env, check=True)
            url = subprocess.run(["git", "-C", d, "remote", "get-url", "origin"], capture_output=True, text=True).stdout
            self.assertEqual(url.strip(), f"https://x-access-token:t0k@{server}/o/r.git")


FAKE_CI_FORGE = r"""#!/usr/bin/env python3
# gh and glab for ci-watch: open requests and logs from $STATE, every call in $RECORD
import json, os, sys
a = sys.argv[1:]
st = json.load(open(os.environ["STATE"]))
with open(os.environ["RECORD"], "a") as f:
    f.write(os.path.basename(sys.argv[0]) + " " + " ".join(a) + "\n")
if a[:2] == ["pr", "list"]:
    print(json.dumps(st["prs"]))
elif a[:2] == ["repo", "view"]:
    print("main")
elif a[:2] == ["run", "view"]:
    print("\n".join(f"line {i}" for i in range(300)) + "\nError: test menu failed")
elif a[:2] == ["pr", "comment"]:
    with open(os.environ["RECORD"], "a") as f:
        f.write("BODY " + sys.stdin.read().replace("\n", " ") + "\n")
elif a[:2] == ["pr", "view"]:
    print("\n".join(str(n) for n in st.get("closes", [])))
elif a[:2] == ["issue", "view"]:
    print("\n".join(st.get("labels", {}).get(a[2], [])))
elif a[0] == "api":
    path = a[1]
    if path.endswith("/trace"):
        print("compiling\nError: lint failed")
    elif "/jobs?" in path:
        print(json.dumps([{"id": 8, "name": "lint", "web_url": "https://gl/j/8"},
                          {"id": 9, "name": "optional", "allow_failure": True}]))
    elif "/merge_requests?" in path:
        print(json.dumps(st["mrs"]))
    elif path.endswith("/closes_issues"):
        print(json.dumps([{"iid": 7, "labels": ["agent:frontend"]}]))
    elif "/merge_requests/" in path and "/notes" in path:
        with open(os.environ["RECORD"], "a") as f:
            f.write("BODY " + " ".join(a) + "\n")
    elif "/merge_requests/" in path:
        iid = path.rsplit("/", 1)[1]
        print(json.dumps({"head_pipeline": st["pipelines"].get(iid)}))
    else:
        print(json.dumps({"default_branch": "main"}))
"""
FAKE_AGENT = """#!/bin/sh
echo "$(basename "$0") $*" > "$PROMPT_FILE.args"
echo "$(basename "$0") $*" | cut -c1-40 >> "$PROMPT_FILE.runs"
cat > "$PROMPT_FILE"
if [ "$MODE" = patch ]; then
  printf 'I cannot push workflow files.\n\n## Workflow patch (apply by hand)\n```diff\n--- a/app.txt\n+++ b/app.txt\n@@ -1,2 +1,2 @@\n app\n-menu\n+menu fixed\n```\n'
  exit 0
fi
if [ "$MODE" = ci ]; then
  case "$*" in
    *--agent*) echo "The job runs node 18, the project needs 20."; echo "NEEDS-CI-FILES .github/workflows/ci.yml"; exit 0 ;;
  esac
  mkdir -p .github/workflows && echo "node: 20" > .github/workflows/ci.yml
  git add -A && git commit -qm "Use node 20 in the CI"; exit 0
fi
[ "$MODE" = fix ] || { echo "The token SECRET_X is not set in the CI"; exit 0; }
echo fixed >> app.txt
git add app.txt && git commit -qm "Fix the menu test"
"""


class CiWatch(unittest.TestCase):
    """scripts/ci-watch.py: an open request whose CI failed gets one agent run per
    commit, and what it commits is pushed to the branch."""

    def setUp(self):
        self.p = p = Project(self, {"ci": "github", "harnesses": ["claude"], "tracker": "github"})
        self.origin = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.origin, True)
        p.git("init", "-q", "--bare", self.origin)
        put(p.path(".gitignore"), ".fake-bin/\n.record\n.state.json\n.prompt\n")
        put(p.path("app.txt"), "app\n")
        p.git("add", "-A")
        p.git("commit", "-qm", "init")
        p.git("remote", "add", "origin", self.origin)
        p.git("push", "-q", "origin", "main")
        p.git("checkout", "-q", "-b", "feat/menu")
        put(p.path("app.txt"), "app\nmenu\n")
        p.git("commit", "-qam", "menu")
        p.git("push", "-q", "origin", "feat/menu")
        p.git("checkout", "-q", "main")
        self.sha = p.git("rev-parse", "feat/menu").stdout.strip()
        for name in ("gh", "glab"):
            put(os.path.join(p.bin, name), FAKE_CI_FORGE, 0o755)
        put(os.path.join(p.bin, "fake-agent"), FAKE_AGENT, 0o755)
        cfg = json.loads(pathlib.Path(p.path(".agent-team", "config.json")).read_text()) if os.path.exists(
            p.path(".agent-team", "config.json")) else {}
        cfg.update(ci="github", ci_watch={"command": ["fake-agent"], "max_attempts": 2})
        put(p.path(".agent-team", "config.json"), json.dumps(cfg))
        p.env.update(STATE=p.path(".state.json"), PROMPT_FILE=p.path(".prompt"), MODE="fix")

    def pr(self, sha=None, checks=None, **kw):
        checks = checks if checks is not None else [
            {"__typename": "CheckRun", "name": "build-test", "status": "COMPLETED", "conclusion": "FAILURE",
             "detailsUrl": "https://github.com/o/r/actions/runs/1/job/77"},
            {"__typename": "CheckRun", "name": "lint", "status": "COMPLETED", "conclusion": "SUCCESS"}]
        return dict({"number": 5, "headRefName": "feat/menu", "headRefOid": sha or self.sha,
                     "isCrossRepository": False, "statusCheckRollup": checks, "url": "https://pr/5"}, **kw)

    def watch(self, prs, action="once", mrs=None, pipelines=None, **more):
        put(self.p.path(".state.json"), json.dumps(dict({"prs": prs, "mrs": mrs or [], "pipelines": pipelines or {}},
                                                        **more)))
        return self.p.run(sys.executable, "scripts/ci-watch.py", action)

    def remote_head(self):
        return subprocess.run(["git", "rev-parse", "feat/menu"], cwd=self.origin, capture_output=True,
                              text=True).stdout.strip()

    def test_a_failed_ci_is_fixed_and_pushed_once_per_commit(self):
        rc, out = self.watch([self.pr()])
        self.assertEqual(rc, 0, out)
        head = self.remote_head()
        self.assertNotEqual(head, self.sha)
        msg = subprocess.run(["git", "log", "-1", "--format=%s", head], cwd=self.origin,
                             capture_output=True, text=True).stdout.strip()
        self.assertEqual(msg, "Fix the menu test")
        prompt = pathlib.Path(self.p.path(".prompt")).read_text()
        self.assertIn("Error: test menu failed", prompt)
        self.assertNotIn("line 100\n", prompt)          # only the end of the log
        self.assertIn("--job 77 --log-failed", "\n".join(self.p.calls()))
        os.remove(self.p.path(".prompt"))
        rc, out = self.watch([self.pr()])               # the same commit: not again
        self.assertEqual(rc, 0, out)
        self.assertFalse(os.path.exists(self.p.path(".prompt")))
        self.assertEqual(self.p.git("worktree", "list").stdout.count("\n"), 1)

    def test_nothing_to_change_is_said_on_the_request(self):
        self.p.env["MODE"] = "none"
        rc, out = self.watch([self.pr()])
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.remote_head(), self.sha)
        body = [c for c in self.p.calls() if c.startswith("BODY")]
        self.assertTrue(body and "SECRET_X is not set" in body[0], self.p.calls())

    def test_what_is_left_alone(self):
        pending = [{"__typename": "CheckRun", "name": "a", "status": "COMPLETED", "conclusion": "FAILURE"},
                   {"__typename": "CheckRun", "name": "b", "status": "IN_PROGRESS", "conclusion": ""}]
        passed = [{"__typename": "StatusContext", "context": "ci", "state": "SUCCESS"}]
        for name, pr in (("still running", self.pr(checks=pending)), ("passed", self.pr(checks=passed)),
                         ("no CI", self.pr(checks=[])), ("from a fork", self.pr(isCrossRepository=True)),
                         ("the default branch", self.pr(headRefName="main"))):
            with self.subTest(name):
                rc, out = self.watch([pr])
                self.assertEqual(rc, 0, out)
                self.assertFalse(os.path.exists(self.p.path(".prompt")), out)
                self.assertEqual(self.remote_head(), self.sha)

    def test_its_own_fixes_still_failing_are_left_to_a_person(self):
        sha = self.sha
        for _ in range(2):
            rc, out = self.watch([self.pr(sha)])
            self.assertEqual(rc, 0, out)
            self.assertNotEqual(self.remote_head(), sha)
            sha = self.remote_head()
        os.remove(self.p.path(".prompt"))
        rc, out = self.watch([self.pr(sha)])
        self.assertEqual((rc, self.remote_head()), (0, sha), out)
        self.assertFalse(os.path.exists(self.p.path(".prompt")))
        self.assertTrue([c for c in self.p.calls() if c.startswith("BODY") and "still fails after 2" in c],
                        self.p.calls())

    def test_the_owner_of_the_task_fixes_it(self):
        cfg = json.loads(pathlib.Path(self.p.path(".agent-team", "config.json")).read_text())
        cfg["ci_watch"] = {}                                    # the harness's own command
        put(self.p.path(".agent-team", "config.json"), json.dumps(cfg))
        for name in ("claude", "codex"):
            put(os.path.join(self.p.bin, name), FAKE_AGENT, 0o755)
        for labels, args, who in ((["agent:backend", "runner:claude"], "claude -p --agent backend", "backend"),
                                  (["agent:backend", "runner:codex"], "codex exec --sandbox", "backend"),
                                  (["bug"], "claude -p --permission-mode", None)):
            with self.subTest(labels):
                self.p.git("push", "-q", "-f", "origin", f"{self.sha}:refs/heads/feat/menu")
                shutil.rmtree(os.path.join(self.p.dir, ".git", "agent-team-ci-watch"), True)
                rc, out = self.watch([self.pr()], closes=[12], labels={"12": labels})
                self.assertEqual(rc, 0, out)
                self.assertTrue(pathlib.Path(self.p.path(".prompt.args")).read_text().startswith(args), out)
                if who:   # codex gets the role in the task, claude also through --agent
                    prompt = pathlib.Path(self.p.path(".prompt.args" if "codex" in args else ".prompt")).read_text()
                    self.assertIn(f"You are the {who} agent", prompt)

    def test_a_fix_in_the_ci_files_is_made_by_the_lead(self):
        cfg = json.loads(pathlib.Path(self.p.path(".agent-team", "config.json")).read_text())
        cfg["ci_watch"] = {}
        put(self.p.path(".agent-team", "config.json"), json.dumps(cfg))
        put(os.path.join(self.p.bin, "claude"), FAKE_AGENT, 0o755)
        self.p.env["MODE"] = "ci"
        rc, out = self.watch([self.pr()], closes=[12], labels={"12": ["agent:frontend"]})
        self.assertEqual(rc, 0, out)
        runs = pathlib.Path(self.p.path(".prompt.runs")).read_text().splitlines()
        self.assertEqual(len(runs), 2, runs)
        self.assertIn("--agent frontend", runs[0])          # the owner first, told its boundary
        self.assertNotIn("--agent", runs[1])                # then the lead, with the owner's notes
        prompt = pathlib.Path(self.p.path(".prompt")).read_text()
        self.assertIn("The frontend agent that owns this task", prompt)
        self.assertIn("node 18", prompt)
        shown = subprocess.run(["git", "show", "feat/menu:.github/workflows/ci.yml"], cwd=self.origin,
                               capture_output=True, text=True)
        self.assertEqual(shown.stdout, "node: 20\n")
        body = [c for c in self.p.calls() if c.startswith("BODY")]
        self.assertTrue(body and "changes CI files" in body[-1] and ".github/workflows/ci.yml" in body[-1], body)

    def test_a_patch_instead_of_a_commit_is_applied(self):
        self.p.env["MODE"] = "patch"
        rc, out = self.watch([self.pr()])
        self.assertEqual(rc, 0, out)
        self.assertIn("Change and commit .github/workflows/", pathlib.Path(self.p.path(".prompt")).read_text())
        shown = subprocess.run(["git", "show", "feat/menu:app.txt"], cwd=self.origin, capture_output=True, text=True)
        self.assertEqual(shown.stdout, "app\nmenu fixed\n")
        msg = subprocess.run(["git", "log", "-1", "--format=%s", "feat/menu"], cwd=self.origin,
                             capture_output=True, text=True).stdout.strip()
        self.assertEqual(msg, "fix(ci): apply the patch the agent proposed for #5")

    def test_the_stack_commands_of_agents_yml_carry_over(self):
        cfg = json.loads(pathlib.Path(self.p.path(".agent-team", "config.json")).read_text())
        cfg["ci_watch"] = {}
        put(self.p.path(".agent-team", "config.json"), json.dumps(cfg))
        put(os.path.join(self.p.bin, "claude"), FAKE_AGENT, 0o755)
        wf = self.p.path(".github", "workflows", "agents.yml")
        text = pathlib.Path(wf).read_text().replace("Bash(npm:*),", "Bash(npm:*),Bash(scripts/ops/gen-secrets.sh),", 1)
        put(wf, text)
        self.p.git("add", "-A")
        self.p.git("commit", "-qm", "tools")
        self.p.git("push", "-q", "-f", "origin", "main:feat/menu")
        sha = self.p.git("rev-parse", "main").stdout.strip()
        rc, out = self.watch([self.pr(sha)])
        self.assertEqual(rc, 0, out)
        args = pathlib.Path(self.p.path(".prompt.args")).read_text()
        self.assertIn("Bash(scripts/ops/gen-secrets.sh)", args)
        self.assertIn("Bash(npm:*)", args)
        self.assertNotIn("Bash(git:*)", args)
        self.assertNotIn("gh pr create", args)

    def test_retry(self):
        self.p.env["MODE"] = "none"
        self.watch([self.pr()])
        os.remove(self.p.path(".prompt"))
        rc, out = self.p.run(sys.executable, "scripts/ci-watch.py", "retry", "#5")
        self.assertEqual(rc, 0, out)
        self.p.env["MODE"] = "fix"
        rc, out = self.watch([self.pr()])
        self.assertEqual(rc, 0, out)
        self.assertNotEqual(self.remote_head(), self.sha)
        rc, out = self.p.run(sys.executable, "scripts/ci-watch.py", "retry", "#99")
        self.assertEqual(rc, 1, out)

    def test_check_changes_nothing(self):
        rc, out = self.watch([self.pr()], action="check")
        self.assertEqual(rc, 0, out)
        self.assertIn("would fix #5", out)
        self.assertFalse(os.path.exists(self.p.path(".prompt")))

    def test_gitlab(self):
        cfg = json.loads(pathlib.Path(self.p.path(".agent-team", "config.json")).read_text())
        cfg["ci"] = "gitlab"
        put(self.p.path(".agent-team", "config.json"), json.dumps(cfg))
        mr = {"iid": 3, "source_branch": "feat/menu", "sha": self.sha, "source_project_id": 1, "target_project_id": 1}
        rc, out = self.watch([], mrs=[mr], pipelines={"3": {"id": 40, "status": "failed"}})
        self.assertEqual(rc, 0, out)
        self.assertNotEqual(self.remote_head(), self.sha)
        prompt = pathlib.Path(self.p.path(".prompt")).read_text()
        self.assertIn("merge request !3", prompt)
        self.assertIn("Error: lint failed", prompt)
        self.assertNotIn("### optional", prompt)
        self.assertIn("You are the frontend agent", prompt)     # the issue the merge request closes

    def test_start_status_stop(self):
        self.watch([])
        rc, out = self.p.run(sys.executable, "scripts/ci-watch.py", "start", "--every", "60")
        self.assertEqual(rc, 0, out)
        self.addCleanup(self.p.run, sys.executable, "scripts/ci-watch.py", "stop")
        rc, out = self.p.run(sys.executable, "scripts/ci-watch.py", "start")
        self.assertEqual(rc, 1, out)
        self.assertIn("already running", out)
        rc, out = self.p.run(sys.executable, "scripts/ci-watch.py", "status")
        self.assertIn("running, pid", out)
        rc, out = self.p.run(sys.executable, "scripts/ci-watch.py", "stop")
        self.assertEqual(rc, 0, out)
        self.assertIn("stopped", out)
        rc, out = self.p.run(sys.executable, "scripts/ci-watch.py", "status")
        self.assertIn("not running", out)


@unittest.skipUnless(SCHEMA, "check-jsonschema not installed")
class GitHubFiles(unittest.TestCase):
    def test_dependabot(self):
        r = subprocess.run([SCHEMA, "--builtin-schema", "vendor.dependabot",
                            os.path.join(TEMPLATE, ".github", "dependabot.yml")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_workflows(self):
        for d in (os.path.join(TEMPLATE, ".github", "workflows"), os.path.join(ROOT, ".github", "workflows")):
            files = [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.endswith(".yml")]
            r = subprocess.run([SCHEMA, "--builtin-schema", "vendor.github-workflows", *files],
                               capture_output=True, text=True)
            with self.subTest(dir=d):
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
