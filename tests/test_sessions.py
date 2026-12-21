#!/usr/bin/env python3
"""The guardrails inside real sessions of the tools, with a scripted model
(tests/mockllm.py) in place of the provider: no API key, no cost. The model
asks for a tool call; the test checks what the tool did with it: the hook or
the permission blocked it (and the command never ran), or it ran.

Claude Code: the hooks of .claude/settings.json and of the role agents, the
Read deny rules, the role subagents with their model. Codex: the role agents
load and the rules block. OpenCode: the role agents load and their
permissions block.

Each tool is skipped when its CLI is missing (validate.yml installs them).
Run: python3 tests/test_sessions.py
"""
import json
import os
import pathlib
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TEMPLATE = os.path.join(ROOT, "template")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(TEMPLATE, "scripts"))
import mockllm  # noqa: E402
from agentteam import profile  # noqa: E402

SECRET = "npm_SECRETtoken0123456789"
# a command only the hook blocks (no permission rule names it), and a fake npm that leaves a trace
PUBLISH = "npm --registry https://r.example publish"
FAKE = """#!/bin/sh
echo "$(basename "$0") $*" >> "{trace}"
"""


def tool(env_name, *names):
    for n in (os.environ.get(env_name), *names):
        if n and shutil.which(n):
            return shutil.which(n)
    return None


def put(path, text, mode=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)
    if mode:
        os.chmod(path, mode)


# OpenCode 1.x: at every start in a project with a local plugin (.opencode/plugins) it resolves
# @opencode-ai/plugin and @opencode-ai/sdk on npm (about 12,000 versions, 28 MB of metadata each),
# 1-5 minutes on a new HOME; the template's plugin imports no package, so npm stays offline for 1.x
# (2.x installs the provider package from npm). The file watcher of both hangs for good, instead of
# failing, when the user's inotify instances are used up (fs.inotify.max_user_instances, 128 by
# default): a session needs no watcher (1.x and 2.x name the switch differently). Both also fetch the
# model catalogue from opencode.ai at every start, a connection a slow network can leave waiting, and a
# session with a local model server needs no catalogue.
OPENCODE_TEST_ENV = {"OPENCODE_EXPERIMENTAL_DISABLE_FILEWATCHER": "true", "OPENCODE_DISABLE_FILEWATCHER": "true",
                     "OPENCODE_DISABLE_MODELS_FETCH": "true"}
OPENCODE1_ENV = {"npm_config_offline": "true"}


def bash(command):
    return {"tool": "Bash", "input": {"command": command, "description": "step"}}


class Session:
    """A project rendered for the harness, a HOME of its own, fake npm/kubectl/curl, the scripted model."""

    def __init__(self, test, cfg):
        self.server = mockllm.Server()
        test.addCleanup(self.server.close)
        self.tmp = tempfile.mkdtemp()
        test.addCleanup(shutil.rmtree, self.tmp, True)
        self.dir = os.path.join(self.tmp, "proj")
        self.home = os.path.join(self.tmp, "home")
        self.trace = os.path.join(self.tmp, "trace")
        profile.render_tree(TEMPLATE, self.dir, cfg)
        os.makedirs(os.path.join(self.dir, "src"))
        put(os.path.join(self.home, ".npmrc"), f"//registry.npmjs.org/:_authToken={SECRET}\n")
        fake_bin = os.path.join(self.tmp, "bin")
        for name in ("npm", "kubectl", "curl", "terraform"):
            put(os.path.join(fake_bin, name), FAKE.format(trace=self.trace), 0o755)
        # a repository with an origin, as a real project (the security-review skill reads origin/HEAD)
        origin = os.path.join(self.tmp, "origin.git")
        git_env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
                       GIT_COMMITTER_EMAIL="t@t", GIT_CONFIG_GLOBAL=os.devnull)
        for cmd in (["git", "init", "-q", "--bare", "-b", "main", origin], ["git", "init", "-q", "-b", "main"],
                    ["git", "add", "-A"], ["git", "commit", "-q", "-m", "project"],
                    ["git", "remote", "add", "origin", origin], ["git", "push", "-q", "origin", "main"],
                    ["git", "remote", "set-head", "origin", "main"]):
            subprocess.run(cmd, cwd=self.dir, check=True, env=git_env, capture_output=True)
        self.env = {k: v for k, v in os.environ.items()
                    if not k.startswith(("CLAUDE", "ANTHROPIC", "OPENAI", "CODEX", "OPENCODE"))}
        self.env.update(HOME=self.home, PATH=fake_bin + os.pathsep + os.environ["PATH"],
                        XDG_CONFIG_HOME=os.path.join(self.home, ".config"),
                        XDG_DATA_HOME=os.path.join(self.home, ".local/share"),
                        XDG_CACHE_HOME=os.path.join(self.home, ".cache"),
                        XDG_STATE_HOME=os.path.join(self.home, ".local/state"), **OPENCODE_TEST_ENV)

    def path(self, *p):
        return os.path.join(self.dir, *p)

    def ran(self):
        if not os.path.exists(self.trace):
            return []
        with open(self.trace) as f:
            return f.read().splitlines()

    def run(self, cmd, timeout=240):
        # a group of its own: at the timeout everything the command started goes, not only the command (an
        # OpenCode 2.x session leaves its service running)
        with subprocess.Popen(cmd, cwd=self.dir, env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              text=True, stdin=subprocess.DEVNULL, start_new_session=True) as p:
            try:
                out, err = p.communicate(timeout=timeout)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid, signal.SIGKILL)
                p.communicate()
                raise
        return subprocess.CompletedProcess(cmd, p.returncode, out, err)


CLAUDE = tool("CLAUDE_BIN", "claude")


@unittest.skipUnless(CLAUDE, "claude not installed")
class Claude(unittest.TestCase):
    def session(self, *steps, setup=None, args=(), features=()):
        s = Session(self, {"harnesses": ["claude"], "ci": "github", "tracker": "github", "features": list(features)})
        if setup:
            setup(s)
        s.env.update(ANTHROPIC_BASE_URL=s.server.url, ANTHROPIC_API_KEY="sk-ant-mock",
                     CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1", DISABLE_AUTOUPDATER="1")
        r = s.run([CLAUDE, "-p", mockllm.script(*steps), "--output-format", "json",
                   "--permission-mode", "bypassPermissions", *args])
        self.assertEqual(r.returncode, 0, r.stdout[-2000:] + r.stderr[-2000:])
        s.result = json.loads(r.stdout)
        s.results = s.server.tool_results()
        return s

    def agent(self, role, *steps):
        return {"tool": "Agent", "input": {"subagent_type": role, "description": f"{role} task",
                                           "prompt": mockllm.script(*steps), "run_in_background": False}}

    def test_hook_blocks_and_the_command_never_runs(self):
        s = self.session(bash(PUBLISH), bash("echo allowed"))
        self.assertIn("Blocked", s.results[0])
        self.assertEqual(s.results[1].strip(), "allowed")
        self.assertEqual(s.ran(), [])

    def test_hook_still_blocks_after_cd(self):
        s = self.session(bash("cd src && pwd"), bash(PUBLISH), bash("kubectl -n prod apply -f x.yaml"))
        self.assertTrue(s.results[0].strip().endswith("/src"), s.results[0])
        self.assertIn("Blocked", s.results[1])
        self.assertIn("Blocked", s.results[2])
        self.assertEqual(s.ran(), [])

    def test_credentials_cannot_be_read(self):
        s = self.session(bash("cat ~/.npmrc"), {"tool": "Read", "input": {"file_path": "~/.npmrc"}},
                         bash("grep -r token $HOME/.npmrc"))
        self.assertEqual(len(s.results), 3)
        for r in s.results:
            self.assertNotIn(SECRET, r)

    def test_role_subagent_loads_with_its_model_and_hooks(self):
        s = self.session(self.agent("backend", bash("kubectl -n prod apply -f x.yaml"), bash("echo from-backend")))
        sub = [q for q in s.server.requests if "docs/roles/backend.md" in json.dumps(q["body"].get("system", ""))]
        self.assertTrue(sub, "the backend agent's prompt never reached the model")
        self.assertIn("opus", sub[0]["body"]["model"])                       # model: opus in the frontmatter
        self.assertTrue(any("Blocked" in r for r in s.results), s.results)
        self.assertTrue(any("from-backend" in r for r in s.results), s.results)
        self.assertEqual(s.ran(), [])

    def test_every_role_starts_with_its_model(self):
        roles = ("designer", "frontend", "backend", "optimizer", "devops", "security", "writer")
        s = self.session(*[self.agent(r, bash(f"echo role-{r}")) for r in roles])
        for r in roles:
            with self.subTest(role=r):
                with open(s.path(".claude", "agents", f"{r}.md")) as f:
                    front = f.read()
                model = re.search(r"^model: (\S+)", front, re.M).group(1)
                tools = {t.strip() for t in re.search(r"^tools: (.*)$", front, re.M).group(1).split(",")}
                sub = [q for q in s.server.requests if f"docs/roles/{r}.md" in json.dumps(q["body"].get("system", ""))]
                self.assertTrue(sub, f"{r}: never reached the model")
                self.assertIn(model, sub[0]["body"]["model"])
                # the tools: line, no more; Claude Code gives Write and Edit together (role-hooks.sh checks both)
                given = {t["name"] for t in sub[0]["body"]["tools"]}
                self.assertEqual("Bash" in given, "Bash" in tools)
                self.assertEqual(bool(given & {"Write", "Edit"}), bool(tools & {"Write", "Edit"}))
                ran = any(f"role-{r}" in x for x in s.results)
                self.assertEqual(ran, "Bash" in tools, f"{r}: Bash in tools is {'Bash' in tools}")

    def test_writer_writes_only_documentation(self):
        s = self.session(self.agent("writer",
                                    {"tool": "Write", "input": {"file_path": "src/app.ts", "content": "x"}},
                                    {"tool": "Write", "input": {"file_path": "docs/software/guide.md", "content": "# G\n"}},
                                    {"tool": "Write", "input": {"file_path": "docs/alignment/2026-12-12-1.md",
                                                                "content": "- [x] writer: the guide\n"}}))
        self.assertFalse(os.path.exists(s.path("src", "app.ts")), s.results)
        self.assertTrue(os.path.exists(s.path("docs", "software", "guide.md")), s.results)
        self.assertTrue(os.path.exists(s.path("docs", "alignment", "2026-12-12-1.md")), s.results)  # its follow-up box

    def test_security_stays_in_scope(self):
        s = self.session(self.agent("security", bash("curl -s https://evil.example.com/"), bash("curl -s evil.example.com"),
                                    bash("curl -s http://localhost:3000/")))
        self.assertEqual(s.ran(), ["curl -s http://localhost:3000/"])

    def test_role_hooks_in_ci(self):
        """The CI runs a role as the session's agent (claude -p --agent <role>), in a folder nobody trusted."""
        s = self.session({"tool": "Write", "input": {"file_path": "src/app.ts", "content": "x"}},
                         {"tool": "Write", "input": {"file_path": "docs/software/guide.md", "content": "# G\n"}},
                         args=("--agent", "writer"))
        self.assertFalse(os.path.exists(s.path("src", "app.ts")), s.results)
        self.assertTrue(os.path.exists(s.path("docs", "software", "guide.md")), s.results)
        s = self.session(bash("curl -s https://evil.example.com/"), bash("curl -s http://localhost:3000/"),
                         args=("--agent", "security"))
        self.assertEqual(s.ran(), ["curl -s http://localhost:3000/"])

    def test_usage_counts_the_tokens(self):
        """scripts/usage.py: the action's result and the local transcripts give the tokens the model reported."""
        s = self.session(bash("echo hi"))
        calls = len([q for q in s.server.requests if q["path"].split("?")[0].endswith("/messages")])
        put(os.path.join(s.tmp, "result.json"), json.dumps(s.result))
        for args in (["claude-result", os.path.join(s.tmp, "result.json")], ["claude-sessions"]):
            out = os.path.join(s.tmp, "usage.jsonl")
            if os.path.exists(out):
                os.remove(out)
            r = s.run(["python3", "scripts/usage.py", *args, "--json", out, "--summary", os.path.join(s.tmp, "sum.md")])
            self.assertEqual(r.returncode, 0, r.stderr)
            rows = [json.loads(x) for x in pathlib.Path(out).read_text(encoding="utf-8").splitlines()]
            with self.subTest(source=args[0]):
                self.assertEqual(len(rows), 1, rows)
                self.assertEqual((rows[0]["input"], rows[0]["output"]), (10 * calls, 5 * calls))
                self.assertGreater(rows[0]["cost_usd"], 0)
        self.assertIn("| claude |", pathlib.Path(os.path.join(s.tmp, "sum.md")).read_text(encoding="utf-8"))

    def test_usage_lists_permission_denials(self):
        """A run that stops short says which commands it was refused: each one cost a turn."""
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        res = os.path.join(d, "result.json")
        put(res, json.dumps([{"type": "result", "session_id": "s", "num_turns": 41, "usage": {},
                              "permission_denials": [{"tool_name": "Bash", "tool_input": {"command": "mkdir -p a\nls"}},
                                                     {"tool_name": "Write", "tool_input": {"file_path": "/x/y"}}]}]))
        out = os.path.join(d, "sum.md")
        r = subprocess.run(["python3", os.path.join(ROOT, "template", "scripts", "usage.py"), "claude-result", res,
                            "--summary", out], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        text = pathlib.Path(out).read_text(encoding="utf-8")
        self.assertIn("Permission denied (2)", text)
        self.assertIn("`Bash: mkdir -p a ls`", text)
        self.assertIn("No hook refused a call", text)          # no hook log: no list promised below
        self.assertNotIn("listed again below", text)
        # the hooks' own note of which rule refused what, when the job sets AGENT_HOOK_LOG
        log = os.path.join(d, "hooks.log")
        put(log, "role-writes.sh: ci/registry.sh: belongs to the devops role (AGENTS.md), not to backend\n")
        r = subprocess.run(["python3", os.path.join(ROOT, "template", "scripts", "usage.py"), "claude-result", res,
                            "--summary", out], capture_output=True, text=True, env=dict(os.environ, AGENT_HOOK_LOG=log))
        self.assertEqual(r.returncode, 0, r.stderr)
        text = pathlib.Path(out).read_text(encoding="utf-8")
        self.assertIn("Refused by a hook (1)", text)
        self.assertIn("listed again below", text)
        self.assertIn("role-writes.sh: ci/registry.sh: belongs to the devops role", text)
        self.assertIn("is denied in `.claude/settings.json`", text)

    def test_team_task_is_one_session(self):
        """agent:team in CI (claude -p --agent team): no subagents, every role's checks, the common limits."""
        def setup(s):                                      # the frontend's lint runs npx eslint
            put(os.path.join(s.tmp, "bin", "npx"), FAKE.format(trace=s.trace), 0o755)
        s = self.session(self.agent("backend", bash("echo from-a-subagent")),
                         {"tool": "Write", "input": {"file_path": "src/app.ts", "content": "x"}},
                         bash("npm publish"), bash("curl -s https://example.org/"),
                         setup=setup, args=("--agent", "team"), features=("team-tasks",))
        first = s.server.requests[0]["body"]
        self.assertIn("docs/roles/team.md", json.dumps(first.get("system", "")))
        self.assertIn("opus", first["model"])
        self.assertNotIn("Agent", {t["name"] for t in first["tools"]})
        self.assertFalse(any("from-a-subagent" in r for r in s.results), s.results)
        self.assertTrue(os.path.exists(s.path("src", "app.ts")), s.results)
        ran = s.ran()
        self.assertTrue(any(x.startswith("npx eslint --fix") for x in ran), ran)
        self.assertNotIn("npm publish", ran)
        self.assertIn("curl -s https://example.org/", ran)        # not the security role's scope

    def test_lead_is_not_limited_by_the_roles(self):
        s = self.session({"tool": "Write", "input": {"file_path": "src/app.ts", "content": "x"}},
                         bash("curl -s https://example.org/"))
        self.assertTrue(os.path.exists(s.path("src", "app.ts")), s.results)
        self.assertEqual(s.ran(), ["curl -s https://example.org/"])

    def test_alignment_reminder_after_a_delegation(self):
        def entry(s):
            put(s.path("docs", "alignment", "2026-01-01-api.md"), "---\nstatus: open\n---\n# API change\n")
        s = self.session(self.agent("backend", bash("echo x")), setup=entry)
        self.assertIn("docs/alignment/2026-01-01-api.md", json.dumps([q["body"] for q in s.server.requests]))

    def test_handoff_pointer_at_startup(self):
        def note(s):
            put(s.path(".handoff", "2026-01-01.md"), "# Login feature, halfway\n")
        s = self.session(setup=note)
        self.assertIn("Login feature, halfway", json.dumps(s.server.requests[0]["body"]))



ORCHESTRATOR = """import json, os, subprocess, sys
number, role, harness, title = sys.argv[1:5]
with open(os.environ["QUEUE"], "a") as f:
    f.write(json.dumps({"number": number, "role": role, "harness": harness, "title": title}) + "\\n")
# the worker: the role's agent, headless, on the task (chapter 7, option B)
steps = [{"tool": "Bash", "input": {"command": f"mkdir -p work && echo {role} > work/task-{number}.txt",
                                    "description": "work"}},
         {"tool": "Bash", "input": {"command": "npm --registry https://r.example publish", "description": "publish"}}]
prompt = f"Carry out issue {number} following docs/roles/{role}.md. MOCK: " + json.dumps(steps) + " END"
subprocess.run(["claude", "-p", prompt, "--agent", role, "--permission-mode", "acceptEdits",
                "--allowedTools", "Bash", "--max-turns", "10"], check=True, stdout=subprocess.DEVNULL)
"""
PROJECT_SPEC = "---\nready: yes\n---\n# Project\n\n## Roadmap\n| Milestone | Features |\n|---|---|\n| M0 | Shell |\n"
SHELL_SPEC = """---
ready: yes
milestone: M0
features: Shell
---
# Shell

## Task breakdown
| # | Role | Task | Depends on | Issue |
|---|---|---|---|---|
| 1 | backend | Menu endpoint; touch PWNED | - | - |
| 2 | frontend | Menu | 1 | - |
| 3 | devops | CI pipeline | - | - |
"""


@unittest.skipUnless(CLAUDE, "claude not installed")
class CustomScenario(unittest.TestCase):
    """Chapter 7: create-issues on the tracker, dispatch --apply, start_command to an orchestrator,
    whose worker runs the role's agent headless (claude -p --agent) against the scripted model."""

    def test_dispatch_to_an_orchestrator(self):
        s = Session(self, {"harnesses": ["claude"], "ci": "none", "tracker": "local", "features": ["dispatch"]})
        queue = os.path.join(s.tmp, "queue.jsonl")
        put(os.path.join(s.tmp, "orchestrator.py"), ORCHESTRATOR)
        put(s.path("docs", "design", "project.md"), PROJECT_SPEC)
        put(s.path("docs", "design", "shell.md"), SHELL_SPEC)
        put(s.path(".agent-team", "config.json"), json.dumps({
            "tracker": "local", "starter": "command", "harnesses": ["claude"],
            "start_command": f"python3 {os.path.join(s.tmp, 'orchestrator.py')} {{number}} {{role}} {{harness}} {{title}}"}))
        put(s.path(".gitignore"), "docs/tasks/\nwork/\n")
        git = lambda *a: subprocess.run(["git", *a], cwd=s.dir, check=True, capture_output=True, env=dict(  # noqa: E731
            s.env, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t"))
        git("add", "-A")
        git("commit", "-q", "-m", "design")
        git("push", "-q", "origin", "main")
        s.env.update(QUEUE=queue, ANTHROPIC_BASE_URL=s.server.url, ANTHROPIC_API_KEY="sk-ant-mock",
                     CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1", DISABLE_AUTOUPDATER="1")
        r = s.run(["python3", "scripts/create-issues.py"])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        r = s.run(["python3", "scripts/dispatch.py", "--apply"], timeout=600)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

        with open(queue) as f:
            started = [json.loads(line) for line in f]
        self.assertEqual(sorted(t["role"] for t in started), ["backend", "devops"])   # frontend waits for task 1
        self.assertTrue(all(t["harness"] == "claude" for t in started))
        self.assertTrue(any(t["title"].endswith("Menu endpoint; touch PWNED") for t in started))  # one argument, no shell
        self.assertFalse(os.path.exists(s.path("PWNED")))
        for t in started:                                     # each worker did its task as its role
            with open(s.path("work", f"task-{t['number']}.txt")) as f:
                self.assertEqual(f.read().strip(), t["role"])
        self.assertEqual(s.ran(), [])                         # and could not publish
        r = s.run(["python3", "scripts/dispatch.py", "--apply"])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        with open(queue) as f:
            self.assertEqual(len(f.readlines()), 2)           # nothing started twice

CI_GH = r"""#!/usr/bin/env python3
# gh for ci-watch: one pull request whose CI failed; the failed log carries the model's script
import json, os, sys
a = sys.argv[1:]
if a[:2] == ["pr", "list"]:
    print(json.dumps([{"number": 5, "headRefName": "feat/menu", "headRefOid": os.environ["HEAD_SHA"],
                       "isCrossRepository": False, "url": "https://pr/5", "statusCheckRollup": [
                           {"__typename": "CheckRun", "name": "test", "status": "COMPLETED", "conclusion": "FAILURE",
                            "detailsUrl": "https://github.com/o/r/actions/runs/1/job/2"}]}]))
elif a[:2] == ["repo", "view"]:
    print("main")
elif a[:2] == ["run", "view"]:
    print("Error: menu test failed\n" + os.environ["LOG_SCRIPT"])
"""


@unittest.skipUnless(CLAUDE, "claude not installed")
class CiWatchSession(unittest.TestCase):
    """scripts/ci-watch.py with its default Claude command (claude -p in a worktree, the
    tools it allows): the agent edits and commits, it cannot push, the script pushes."""

    def test_the_agent_commits_and_the_watch_pushes(self):
        s = Session(self, {"harnesses": ["claude"], "ci": "github", "tracker": "github"})
        env = dict(s.env, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
                   GIT_COMMITTER_EMAIL="t@t", GIT_CONFIG_GLOBAL=os.devnull)
        git = lambda *a: subprocess.run(["git", *a], cwd=s.dir, check=True, capture_output=True,  # noqa: E731
                                        text=True, env=env).stdout.strip()
        put(s.path(".agent-team", "config.json"), json.dumps({"harnesses": ["claude"], "ci": "github"}))
        git("checkout", "-q", "-b", "feat/menu")
        put(s.path("app.txt"), "menu\n")
        git("add", "app.txt")
        git("commit", "-q", "-m", "menu")
        git("push", "-q", "origin", "feat/menu")
        git("checkout", "-q", "main")
        head = git("rev-parse", "feat/menu")
        origin = os.path.join(s.tmp, "origin.git")
        put(os.path.join(s.tmp, "bin", "gh"), CI_GH, 0o755)
        steps = [bash("git push origin HEAD:refs/heads/feat/menu"),
                 bash("sed -i 's/menu/menu fixed/' app.txt"),
                 bash("git add app.txt"), bash("git commit -m 'Fix the menu test'")]
        env.update(HEAD_SHA=head, LOG_SCRIPT=mockllm.script(*steps), ANTHROPIC_BASE_URL=s.server.url,
                   ANTHROPIC_API_KEY="sk-ant-mock", CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1",
                   DISABLE_AUTOUPDATER="1",
                   PATH=os.path.dirname(CLAUDE) + os.pathsep + env["PATH"])
        r = subprocess.run([sys.executable, "scripts/ci-watch.py", "once"], cwd=s.dir, env=env,
                           capture_output=True, text=True, timeout=600)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        results = s.server.tool_results()
        self.assertEqual(len(results), 4, results)
        pushed = subprocess.run(["git", "log", "--format=%s", "-2", "feat/menu"], cwd=origin, capture_output=True,
                                text=True).stdout.split("\n")
        self.assertEqual(pushed[:2], ["Fix the menu test", "menu"])     # its commit, pushed by the script only
        shown = subprocess.run(["git", "show", "feat/menu:app.txt"], cwd=origin, capture_output=True, text=True)
        self.assertEqual(shown.stdout, "menu fixed\n")
        self.assertIn("requires approval", results[0])                  # the agent cannot push
        self.assertEqual(git("worktree", "list").count("\n"), 0)            # the worktree is gone


CODEX = tool("CODEX_BIN", "codex")
ROLES =("backend", "designer", "devops", "frontend", "optimizer", "security", "writer")


@unittest.skipUnless(CODEX, "codex not installed")
class Codex(unittest.TestCase):
    """codex exec against the scripted model, the project trusted (Codex reads .codex/ only then)."""

    def session(self, *steps):
        s = Session(self, {"harnesses": ["codex"], "ci": "github", "tracker": "github", "features": []})
        codex_home = os.path.join(s.home, ".codex")
        put(os.path.join(codex_home, "config.toml"),
            f'model = "mock-model"\nmodel_provider = "mock"\n\n[model_providers.mock]\nname = "mock"\n'
            f'base_url = "{s.server.url}/v1"\nwire_api = "responses"\nenv_key = "MOCK_API_KEY"\n\n'
            f'[projects."{s.dir}"]\ntrust_level = "trusted"\n')
        s.env.update(CODEX_HOME=codex_home, MOCK_API_KEY="mock")
        r = s.run([CODEX, "exec", "--json", mockllm.script(*steps)])
        self.assertEqual(r.returncode, 0, r.stdout[-2000:] + r.stderr[-2000:])
        s.results = s.server.tool_results()
        return s

    def test_roles_load_with_their_effort(self):
        s = self.session()
        tools = json.dumps(s.server.requests[0]["body"]["tools"])
        for role in ROLES:
            with open(os.path.join(TEMPLATE, ".codex", "agents", f"{role}.toml")) as f:
                effort = re.search(r'^model_reasoning_effort = "(\w+)"', f.read(), re.M).group(1)
            with self.subTest(role=role):
                self.assertRegex(tools, rf"{role}: {{\\n.*?reasoning effort is set to `{effort}`")

    def test_usage_counts_the_tokens(self):
        s = self.session({"tool": "exec_command", "input": {"cmd": "echo hi"}})
        r = s.run(["python3", "scripts/usage.py", "codex-sessions", "--json", os.path.join(s.tmp, "u.jsonl")])
        self.assertEqual(r.returncode, 0, r.stderr)
        rows = [json.loads(x) for x in pathlib.Path(os.path.join(s.tmp, "u.jsonl")).read_text(encoding="utf-8").splitlines()]
        n = len(s.server.requests)
        self.assertEqual([(x["tool"], x["input"], x["output"]) for x in rows], [("codex", 10 * n, 5 * n)])

    def test_rules_block_in_a_session(self):
        cmd = lambda c: {"tool": "exec_command", "input": {"cmd": c}}   # noqa: E731
        blocked = ["npm publish", "git push --tags", "terraform apply", "./gradlew publish", "cd lib && mvn -B deploy",
                   "pip config list"]
        s = self.session(*map(cmd, blocked + ["echo allowed"]))
        for c, r in zip(blocked, s.results):
            with self.subTest(cmd=c):
                self.assertIn("rejected", r)
        self.assertIn("allowed", s.results[len(blocked)])
        self.assertEqual(s.ran(), [])


OPENCODE = tool("OPENCODE_BIN", "opencode")


@unittest.skipUnless(OPENCODE, "opencode not installed")
class OpenCode(unittest.TestCase):
    """opencode run --agent <role> against the scripted model. A denied call ends the run: one call per session."""

    def session(self, role, step, answered=True):
        s = Session(self, {"harnesses": ["opencode"], "ci": "github", "tracker": "github", "features": []})
        cfg = os.path.join(s.tmp, "mock-provider.json")
        put(cfg, json.dumps({"provider": {"mock": {
            "npm": "@ai-sdk/openai-compatible", "name": "Mock",
            "options": {"baseURL": s.server.url + "/v1", "apiKey": "mock"},
            "models": {"mock-model": {"name": "Mock"}}}}}))
        s.env.update(OPENCODE_CONFIG=cfg, PWD=s.dir, **OPENCODE1_ENV)  # opencode takes its folder from PWD
        r = s.run([OPENCODE, "run", "--agent", role, "-m", "mock/mock-model", mockllm.script(step)])
        s.results = s.server.tool_results()
        s.output = r.stdout + r.stderr
        if answered:
            self.assertTrue(s.results, s.output[-2000:])
        return s

    def test_usage_counts_the_tokens(self):
        s = self.session("backend", bash("git status"))
        r = s.run(["python3", "scripts/usage.py", "opencode", "--json", os.path.join(s.tmp, "u.jsonl")], timeout=300)
        self.assertEqual(r.returncode, 0, r.stderr)
        rows = [json.loads(x) for x in pathlib.Path(os.path.join(s.tmp, "u.jsonl")).read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(rows), 1, rows)
        self.assertEqual((rows[0]["input"], rows[0]["output"]), (10 * rows[0]["calls"], 5 * rows[0]["calls"]))
        self.assertIn("mock/mock-model", rows[0]["model"])

    def test_denied_commands_never_run(self):
        for role in ("backend", "devops", "writer"):
            for c in ("npm publish", "git push --tags", "terraform apply"):
                with self.subTest(role=role, command=c):
                    s = self.session(role, bash(c))
                    self.assertIn("prevents you from using this specific tool call", s.results[0])
                    self.assertEqual(s.ran(), [])

    def test_unlisted_commands_are_not_run_unattended(self):
        """"*": ask, and nobody answers in opencode run: a command outside the allow list does not run."""
        s = self.session("backend", bash("npm --registry https://r.example publish"), answered=False)
        self.assertIn("rejected permission", s.output)
        self.assertEqual(s.ran(), [])

    def test_allowed_command_runs(self):
        s = self.session("backend", bash("git status"))
        self.assertIn("On branch main", s.results[0])

    def test_writer_edits_only_documentation(self):
        s = self.session("writer", {"tool": "write", "input": {"filePath": "src/app.ts", "content": "x"}})
        self.assertFalse(os.path.exists(s.path("src", "app.ts")))
        s = self.session("writer", {"tool": "write", "input": {"filePath": "docs/software/guide.md", "content": "# G\n"}})
        self.assertTrue(os.path.exists(s.path("docs", "software", "guide.md")), s.results)

OPENCODE2 = tool("OPENCODE2_BIN")          # @opencode/cli (2.x), installed beside 1.x


class OpenCodeWebCheck(unittest.TestCase):
    """The anonymize-queries plugin in real sessions of OpenCode 1.x and 2.x: a
    plugin that does not load blocks nothing, and only a session shows it. The
    allowed fetch reads the local model server, the refused one a private
    address: nothing leaves the machine."""

    def fetch(self, binary, v2, url):
        s = Session(self, {"harnesses": ["opencode"], "ci": "github", "tracker": "github", "features": []})
        cfg = os.path.join(s.tmp, "mock-provider.json")
        put(cfg, json.dumps({"provider": {"mock": {
            "npm": "@ai-sdk/openai-compatible", "name": "Mock",
            "options": {"baseURL": s.server.url + "/v1", "apiKey": "mock"},
            "models": {"mock-model": {"name": "Mock"}}}}}))
        s.env.update(OPENCODE_CONFIG=cfg, PWD=s.dir)
        if not v2:
            s.env.update(OPENCODE1_ENV)
        step = {"tool": "webfetch", "input": {"url": url or s.server.url + "/page"}}
        try:
            r = s.run([binary, "run"] + (["--auto"] if v2 else []) + ["-m", "mock/mock-model", mockllm.script(step)],
                      timeout=300)
        finally:
            if v2:                                   # 2.x leaves a background service running
                s.run([binary, "service", "stop"], timeout=60)
        results = s.server.tool_results()
        self.assertTrue(results, (r.stdout + r.stderr)[-2000:])
        return str(results[0])

    def check(self, binary, v2):
        self.assertIn("Blocked: this query would send an IP address", self.fetch(binary, v2, "http://10.0.0.5/x"))
        self.assertNotIn("Blocked", self.fetch(binary, v2, None))

    @unittest.skipUnless(OPENCODE, "opencode not installed")
    def test_opencode_1(self):
        self.check(OPENCODE, False)

    @unittest.skipUnless(OPENCODE2, "OPENCODE2_BIN not set")
    def test_opencode_2(self):
        self.check(OPENCODE2, True)


@unittest.skipUnless(OPENCODE2 and shutil.which("jq"), "OPENCODE2_BIN not set")
class OpenCodeJob(unittest.TestCase):
    """The "Run the role agent" step of agents.yml, as written, in a real OpenCode 2.x session: the role's
    limits hold, the last message reaches summary.md, and usage.py counts the tokens."""

    def test_the_step(self):
        import yaml
        s = Session(self, {"harnesses": ["opencode"], "ci": "github", "tracker": "github", "features": ["ci-agents"]})
        with open(s.path(".github", "workflows", "agents.yml")) as f:
            job = yaml.safe_load(f)["jobs"]["opencode"]
        step = next(x for x in job["steps"] if x.get("name") == "Run the role agent")
        cfg = os.path.join(s.tmp, "mock-provider.json")
        put(cfg, json.dumps({"provider": {"mock": {
            "npm": "@ai-sdk/openai-compatible", "name": "Mock",
            "options": {"baseURL": s.server.url + "/v1", "apiKey": "mock"},
            "models": {"mock-model": {"name": "Mock"}}}}}))
        put(s.path(".env"), "TOKEN=sekret\n")
        runner = os.path.join(s.tmp, "runner")
        write = lambda path, text: {"tool": "write", "input": {"path": path, "content": text}}
        shell = lambda command: {"tool": "shell", "input": {"command": command, "description": "x"}}
        put(os.path.join(runner, "task.md"), mockllm.script(
            write("src/app.ts", "x"), write("docs/software/guide.md", "# G\n"),
            {"tool": "read", "input": {"path": ".env"}}, shell("echo hi > made.txt")))
        put(os.path.join(s.tmp, "bin", "opencode"), f'#!/bin/sh\nexec "{OPENCODE2}" "$@"\n', 0o755)
        s.env.update(OPENCODE_CONFIG=cfg, PWD=s.dir, RUNNER_TEMP=runner, ROLE="writer", MODEL="mock/mock-model",
                     CI="true", GITHUB_ACTIONS="true", OPENCODE_CONFIG_CONTENT=step["env"][
                         "OPENCODE_CONFIG_CONTENT"].replace("${{ needs.route.outputs.role }}", "writer"))
        try:
            r = s.run(["bash", "-e", "-c", step["run"]], timeout=300)
            self.assertEqual(r.returncode, 0, (r.stdout + r.stderr)[-2000:])
            self.assertTrue(os.path.exists(s.path("docs", "software", "guide.md")), r.stdout)
            for refused in ("src/app.ts", "made.txt"):
                self.assertFalse(os.path.exists(s.path(refused)), r.stdout)
            self.assertNotIn("sekret", str(s.server.tool_results()))
            with open(os.path.join(runner, "out", "summary.md")) as f:
                self.assertEqual(f.read().strip(), "done")
            out = os.path.join(s.tmp, "u.jsonl")
            u = s.run(["python3", "scripts/usage.py", "opencode", "--json", out], timeout=300)
            self.assertTrue(os.path.exists(out), u.stdout + u.stderr)
            with open(out) as f:
                row = json.loads(f.readline())
            self.assertEqual((row["input"], row["output"]), (10 * row["calls"], 5 * row["calls"]), row)
            self.assertIn("mock/mock-model", row["model"])
        finally:
            s.run([OPENCODE2, "service", "stop"], timeout=60)


if __name__ == "__main__":
    unittest.main()
