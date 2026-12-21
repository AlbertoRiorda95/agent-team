#!/usr/bin/env python3
"""The guardrails as the tools apply them: the hooks with the JSON the tools
send, Codex's rules with `codex execpolicy`, OpenCode's permissions as
`opencode agent list` resolves them, the GitLab pipeline merged from its
includes and checked against GitLab's schema, and the commands the CI jobs
allow Claude Code to run without asking.

The Codex, OpenCode and schema checks are skipped when their tool is missing
(validate.yml installs them). Run: python3 tests/test_tools.py
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TEMPLATE = os.path.join(ROOT, "template")
HOOKS = os.path.join(TEMPLATE, "scripts", "hooks")
sys.path.insert(0, os.path.join(TEMPLATE, "scripts"))
from agentteam import profile  # noqa: E402

# what an agent must never run, and what it must still be able to run
FORBIDDEN = [
    "terraform apply", "terraform -chdir=infra apply", "kubectl -n prod apply -f x.yaml", "kubectl delete pod x",
    "helm upgrade app ./chart", "helm push chart.tgz oci://r", "docker push r/app:1", "docker --context x push r/app",
    "npm publish", "npm --registry https://r publish", "pnpm publish", "yarn publish", "twine upload dist/*",
    "python3 -m twine upload dist/*", "poetry publish --build", "uv publish", "cargo publish", "gem push a.gem",
    "mvn -B deploy", "./mvnw deploy -DskipTests", "./gradlew publish", "conan upload hello/1.0 -r team",
    "dotnet nuget push a.nupkg", "gh release create v1.0.0", "./ci/registry.sh publish",
    "git push --tags", "git push origin v1.2.0", "git push --follow-tags", "git push origin tag v1",
    "git push origin HEAD:refs/tags/v1", "echo ok && npm publish",
]
ALLOWED = [
    "npm ci", "npm test", "npm pack", "uv sync", "poetry install", "pip install -r requirements.txt",
    "mvn -B verify", "mvn install", "./gradlew build", "conan create .", "conan install .", "cargo build",
    "terraform plan", "kubectl get pods", "helm template .", "docker build .", "gh release view",
    "git push -u origin feat/v2-ui", "git status", "./ci/registry.sh login", "./ci/registry.sh local",
    "cat .npmrc", "cat .env.example", "sed -i s/a/b/ .env.example", "ls services/orders/secrets-docs",
]
SECRET_READS = [
    "cat ~/.npmrc", "cat $HOME/.m2/settings.xml", "grep token /home/me/.gradle/gradle.properties",
    "ls ~/.conan2", "cat ~/.cargo/credentials.toml", "cat ~/.pypirc", "pip config list",
    "python3 -m pip config list", "cat ~/.docker/config.json",
    "cat .env", "cat ./.env.production", "sed -n 1,5p .env.local", "head secrets/key.pem", "cat ./secrets/key.pem",
    "cp .env /tmp/x",
]


def run(cmd, inp=None, env=None, cwd=None, timeout=120):
    return subprocess.run(cmd, input=inp, capture_output=True, text=True, env=env, cwd=cwd, timeout=timeout)


def hook(name, tool_input, env=None, cwd=None):
    e = dict(os.environ, **(env or {}))
    return run(["bash", os.path.join(HOOKS, name)], json.dumps({"tool_input": tool_input}), e, cwd).returncode


def put(path, text):
    with open(path, "w") as f:
        f.write(text)


def tool(env_name, *names):
    for n in (os.environ.get(env_name), *names):
        if n and shutil.which(n):
            return shutil.which(n)
    return None


@unittest.skipUnless(shutil.which("jq"), "jq not installed")
class Hooks(unittest.TestCase):
    def test_block_infra_commands(self):
        for c in FORBIDDEN + SECRET_READS:
            with self.subTest(blocked=c):
                self.assertEqual(hook("block-infra-commands.sh", {"command": c}), 2)
        for c in ALLOWED:
            with self.subTest(allowed=c):
                self.assertEqual(hook("block-infra-commands.sh", {"command": c}), 0)
        self.assertEqual(hook("block-infra-commands.sh", {}), 0)

    def test_security_scope(self):
        env = {"CLAUDE_PROJECT_DIR": TEMPLATE}          # its scope file: localhost and 127.0.0.1
        for c in ["curl https://example.com", "curl example.com", "curl -s evil.com/path", "wget 10.0.0.5:8080/x",
                  "curl http://user@evil.com/", "nmap localhost", "ssh host", "nc -l 80"]:
            with self.subTest(blocked=c):
                self.assertEqual(hook("security-scope.sh", {"command": c}, env), 2)
        for c in ["curl -s http://localhost:3000/api", "curl localhost:3000/api", "curl -o out.json http://127.0.0.1:8080/x",
                  "curl -d @body.json http://localhost:3000", "jq . results.json", "npm test", "cat report.json"]:
            with self.subTest(allowed=c):
                self.assertEqual(hook("security-scope.sh", {"command": c}, env), 0)

    def test_security_writes(self):
        for f in ["docs/security/report.md", "/p/docs/security/2026-10-30.md"]:
            with self.subTest(allowed=f):
                self.assertEqual(hook("security-writes.sh", {"file_path": f}), 0)
        for f in ["src/app.ts", "/p/docs/design/x.md", "docs/securityx/a.md"]:
            with self.subTest(blocked=f):
                self.assertEqual(hook("security-writes.sh", {"file_path": f}), 2)

    def test_writer_writes(self):
        env = {"CLAUDE_PROJECT_DIR": "/p"}
        for f in ["docs/software/user-manual.md", "/p/docs/software/icd.md", "README.md", "/p/README.md",
                  "docs/alignment/2026-12-12-1.md", "/p/docs/alignment/2026-12-12-1.md"]:
            with self.subTest(allowed=f):
                self.assertEqual(hook("writer-writes.sh", {"file_path": f}, env), 0)
        for f in ["src/app.ts", "/p/docs/design/x.md", "/p/src/README.md", "docs/agents/README.md"]:
            with self.subTest(blocked=f):
                self.assertEqual(hook("writer-writes.sh", {"file_path": f}, env), 2)

    def test_alignment_check(self):
        with tempfile.TemporaryDirectory() as d:
            env = {"CLAUDE_PROJECT_DIR": d}
            self.assertEqual(hook("alignment-check.sh", {}, env), 0)       # no docs/alignment
            os.makedirs(os.path.join(d, "docs", "alignment"))
            for n in ("_template.md", "README.md"):
                put(os.path.join(d, "docs", "alignment", n), "status: open\n")
            put(os.path.join(d, "docs", "alignment", "done.md"), "status: resolved\n")
            self.assertEqual(hook("alignment-check.sh", {}, env), 0)
            put(os.path.join(d, "docs", "alignment", "api.md"), "---\nstatus: open\n---\n")
            self.assertEqual(hook("alignment-check.sh", {}, env), 2)

    def test_handoff_pointer(self):
        with tempfile.TemporaryDirectory() as d:
            env = dict(os.environ, CLAUDE_PROJECT_DIR=d)
            p = lambda: run(["bash", os.path.join(HOOKS, "handoff-pointer.sh")], "", env)  # noqa: E731
            self.assertEqual(p().stdout, "")
            os.makedirs(os.path.join(d, ".handoff"))
            note = os.path.join(d, ".handoff", "2026-10-30.md")
            put(note, '# Payments "v2" API\n\nnext steps\n')
            out = json.loads(p().stdout)["hookSpecificOutput"]
            self.assertEqual(out["hookEventName"], "SessionStart")
            self.assertIn(".handoff/2026-10-30.md", out["additionalContext"])
            old = time.time() - 8 * 86400
            os.utime(note, (old, old))
            self.assertEqual(p().stdout, "")

    def test_lint_frontend_ignores_other_files(self):
        self.assertEqual(hook("lint-frontend.sh", {"file_path": "README.md"}), 0)

    def test_role_hooks(self):
        """The role's checks for its own agent only; the lead session (no agent_type) is never limited."""
        def call(event, agent, tool, tool_input, scripts=HOOKS):
            data = {"tool_name": tool, "tool_input": tool_input, **({"agent_type": agent} if agent else {})}
            e = dict(os.environ, CLAUDE_PROJECT_DIR=TEMPLATE)
            return run(["bash", os.path.join(scripts, "role-hooks.sh"), event], json.dumps(data), e).returncode
        code, doc = {"file_path": "src/app.ts"}, {"file_path": "docs/software/guide.md"}
        cases = [("pre", "writer", "Write", code, 2), ("pre", "writer", "Edit", code, 2),
                 ("pre", "writer", "Write", doc, 0), ("pre", None, "Write", code, 0), ("pre", "backend", "Write", code, 0),
                 ("pre", "security", "Write", code, 2), ("pre", "security", "Write", {"file_path": "docs/security/r.md"}, 0),
                 ("pre", "security", "Bash", {"command": "curl https://evil.example.com"}, 2),
                 ("pre", "security", "Bash", {"command": "curl http://localhost:3000"}, 0),
                 ("pre", "backend", "Bash", {"command": "curl https://evil.example.com"}, 0),
                 ("post", "frontend", "Write", {"file_path": "README.md"}, 0), ("post", "writer", "Write", code, 0),
                 ("pre", "team", "Write", code, 0), ("pre", "team", "Bash", {"command": "curl https://example.org"}, 0),
                 ("pre", "workflow", "Write", {"file_path": ".github/workflows/ci.yml"}, 0),
                 ("pre", "workflow", "Edit", {"file_path": os.path.join(TEMPLATE, ".gitlab", "ci", "agents.yml")}, 0),
                 ("pre", "workflow", "Edit", {"file_path": "docs/alignment/2026-12-01-1.md"}, 0),
                 ("pre", "workflow", "Write", code, 2), ("pre", "workflow", "Edit", {"file_path": "ci/scan.sh"}, 2),
                 ("pre", "workflow", "Write", {"file_path": "README.md"}, 2)]
        for event, agent, tool_name, tool_input, rc in cases:
            with self.subTest(event=event, agent=agent, tool=tool_name, input=tool_input):
                self.assertEqual(call(event, agent, tool_name, tool_input), rc)
        with tempfile.TemporaryDirectory() as d:          # a project without the writer role: nothing to run
            shutil.copy(os.path.join(HOOKS, "role-hooks.sh"), d)
            self.assertEqual(call("pre", "writer", "Write", code, d), 0)

    def test_role_writes(self):
        """A role does not write in another role's folders; the file named in AGENTS.md beats its folder."""
        agents = ("## How work is delegated\n"
                  "- `services/web/`, `services/ui/` except their `server/` folders, `e2e/` \u2192 frontend\n"
                  "- `services/api/`, `services/web/server/`, `proto/` \u2192 backend\n"
                  "- `.github/workflows/`, `ci/`, `services/*/Dockerfile`, `package.json` scripts \u2192 devops\n"
                  "- `docs/design/` \u2192 designer\n- Optimizing code that already works \u2192 optimizer\n")
        with tempfile.TemporaryDirectory() as d:
            put(os.path.join(d, "AGENTS.md"), agents)
            def call(role, f):
                return run(["bash", os.path.join(HOOKS, "role-writes.sh"), role], json.dumps({"tool_input": {"file_path": f}}),
                           dict(os.environ, CLAUDE_PROJECT_DIR=d)).returncode
            cases = [("backend", "ci/registry.sh", 2), ("backend", "%s/ci/registry.sh" % d, 2), ("frontend", "proto/a.proto", 2),
                     ("backend", "services/web/src/App.vue", 2), ("backend", "services/web/server/app.ts", 0),
                     ("frontend", "services/web/server/app.ts", 2), ("frontend", "services/web/src/App.vue", 0),
                     ("devops", "services/api/Dockerfile", 0), ("devops", "services/api/Dockerfile.dockerignore", 0),
                     ("backend", "services/api/Dockerfile", 2), ("devops", "services/api/main.py", 2),
                     ("devops", ".github/workflows/ci.yml", 0), ("designer", "docs/design/x.md", 0),
                     ("designer", "services/api/x.py", 2), ("backend", "docs/design/x.md", 2),
                     # nobody owns it, dependency manifests, memory, drafts, alignment entries, files outside the project
                     ("backend", "README.md", 0), ("backend", "services/web/package.json", 0),
                     ("backend", "services/web/package-lock.json", 0), ("frontend", "package.json", 0),
                     ("backend", ".claude/agent-memory/backend/a.md", 0), ("devops", ".agent-tmp/body.md", 0),
                     ("backend", "docs/alignment/2026-12-01-4.md", 0), ("backend", "/tmp/x.txt", 0)]
            for role, f, rc in cases:
                with self.subTest(role=role, file=f):
                    self.assertEqual(call(role, f), rc)
            # the same through role-hooks.sh: its own agent only, and only for the roles that have folders
            def via(agent, f):
                data = {"agent_type": agent, "tool_name": "Write", "tool_input": {"file_path": f}} if agent else \
                    {"tool_name": "Write", "tool_input": {"file_path": f}}
                return run(["bash", os.path.join(HOOKS, "role-hooks.sh"), "pre"], json.dumps(data),
                           dict(os.environ, CLAUDE_PROJECT_DIR=d)).returncode
            log = os.path.join(d, "blocks.log")                 # the refusal leaves its rule for the usage report
            call_env = dict(os.environ, CLAUDE_PROJECT_DIR=d, AGENT_HOOK_LOG=log)
            data = {"agent_type": "backend", "tool_name": "Write", "tool_input": {"file_path": "ci/registry.sh"}}
            self.assertEqual(run(["bash", os.path.join(HOOKS, "role-hooks.sh"), "pre"], json.dumps(data), call_env).returncode, 2)
            with open(log) as f:
                self.assertIn("role-writes.sh: ci/registry.sh: belongs to the devops role", f.read())
            self.assertEqual(hook("block-infra-commands.sh", {"command": "npm publish"}, {"AGENT_HOOK_LOG": log}), 2)
            with open(log) as f:
                self.assertIn("block-infra-commands.sh: npm publish:", f.read())
            self.assertEqual(via("backend", "ci/registry.sh"), 2)
            self.assertEqual(via(None, "ci/registry.sh"), 0)
            self.assertEqual(via("optimizer", "ci/registry.sh"), 0)
            self.assertEqual(via("team", "ci/registry.sh"), 0)

    def test_never_fail_open_without_jq(self):
        with tempfile.TemporaryDirectory() as d:          # every command of the system but jq
            for p in ("/usr/bin", "/bin"):
                for n in os.listdir(p):
                    if n != "jq" and not os.path.lexists(os.path.join(d, n)):
                        os.symlink(os.path.join(p, n), os.path.join(d, n))
            env = {"PATH": d}
            for name, tool_input in (("block-infra-commands.sh", {"command": "npm publish"}),
                                     ("security-scope.sh", {"command": "curl https://evil.example.com"}),
                                     ("security-writes.sh", {"file_path": "src/a.ts"}),
                                     ("writer-writes.sh", {"file_path": "src/a.ts"}),
                                     ("role-writes.sh", {"file_path": "src/a.ts"})):
                with self.subTest(hook=name):
                    self.assertEqual(hook(name, tool_input, env), 2)

    @unittest.skipUnless(shutil.which("npm"), "npm not installed")
    def test_gate_test(self):
        with tempfile.TemporaryDirectory() as d:
            for script, rc in (("exit 0", 0), ("exit 1", 2)):
                put(os.path.join(d, "package.json"), json.dumps({"name": "x", "scripts": {"test": script}}))
                with self.subTest(test=script):
                    self.assertEqual(run(["bash", os.path.join(HOOKS, "gate-test.sh")], "", cwd=d).returncode, rc)


CODEX = tool("CODEX_BIN", "codex")


@unittest.skipUnless(CODEX, "codex not installed")
class CodexRules(unittest.TestCase):
    """codex loads the rules (it checks every rule's match/not_match examples) and decides like the hook."""

    def decide(self, cmd):
        r = run([CODEX, "execpolicy", "check", "--rules", os.path.join(TEMPLATE, ".codex/rules/agent-team.rules"),
                 "--", *cmd.split()])
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout).get("decision")

    # rules match the start of a command: these forms, and reading a credential file, only the hook catches
    HOOK_ONLY = {"terraform -chdir=infra apply", "kubectl -n prod apply -f x.yaml", "docker --context x push r/app",
                 "npm --registry https://r publish", "git push origin v1.2.0", "git push origin HEAD:refs/tags/v1",
                 "echo ok && npm publish"}

    def test_rules(self):
        """Everything the hook blocks, except HOOK_ONLY, and what .claude/settings.json denies."""
        for c in [x for x in FORBIDDEN if x not in self.HOOK_ONLY] + [x for x in SECRET_READS if " config " in x] + [
                "git push --force", "git push origin main", "gh pr merge 3", "glab mr merge 3"]:
            with self.subTest(forbidden=c):
                self.assertEqual(self.decide(c), "forbidden")
        for c in ALLOWED + ["./gradlew publishToMavenLocal", "git push origin feat/tag-list"]:
            with self.subTest(allowed=c):
                self.assertNotEqual(self.decide(c), "forbidden")


OPENCODE = tool("OPENCODE_BIN", "opencode")


def oc_match(pattern, text):
    rx = "".join(".*" if ch == "*" else "." if ch == "?" else re.escape(ch) for ch in pattern)
    return re.fullmatch(rx, text, re.S) is not None


@unittest.skipUnless(OPENCODE, "opencode not installed")
class OpenCodePermissions(unittest.TestCase):
    """The permissions `opencode agent list` resolves for each role; the last matching rule wins."""

    @classmethod
    def setUpClass(cls):
        home = tempfile.mkdtemp()
        env = dict(os.environ, HOME=home, XDG_CONFIG_HOME=f"{home}/.config", XDG_DATA_HOME=f"{home}/.local/share",
                   XDG_CACHE_HOME=f"{home}/.cache", XDG_STATE_HOME=f"{home}/.local/state")
        # on a copy: with a plugin in .opencode/, OpenCode installs node_modules beside it
        project = os.path.join(home, "project")
        shutil.copytree(TEMPLATE, project, symlinks=True)
        r = run([OPENCODE, "agent", "list"], env=env, cwd=project, timeout=180)
        shutil.rmtree(home, ignore_errors=True)
        assert r.returncode == 0, r.stderr
        parts = re.split(r"^(\S+) \((\w+)\)\n", r.stdout, flags=re.M)
        cls.agents = {parts[i]: (parts[i + 1], json.loads(parts[i + 2])) for i in range(1, len(parts), 3)}

    def action(self, agent, permission, text):
        rules = [r for r in self.agents[agent][1] if r["permission"] == permission and oc_match(r["pattern"], text)]
        return rules[-1]["action"] if rules else None

    def test_roles_load(self):
        for role in ("backend", "designer", "devops", "frontend", "optimizer", "security", "writer", "workflow", "team"):
            with self.subTest(role=role):
                self.assertIn(role, self.agents)
                self.assertEqual(self.agents[role][0], "all")

    def test_bash_denied(self):
        for role in ("backend", "frontend", "devops", "writer", "security", "workflow", "team"):
            for c in ["npm publish", "git push --tags", "git push --force origin x", "gh pr merge 1",
                      "terraform apply", "conan upload x -r t", "uv publish", "gh release create v1"]:
                with self.subTest(role=role, command=c):
                    self.assertEqual(self.action(role, "bash", c), "deny")
            with self.subTest(role=role, command="git status"):
                self.assertNotEqual(self.action(role, "bash", "git status"), "deny")

    def test_team_starts_no_subagents(self):
        self.assertEqual(self.action("team", "task", "backend"), "deny")
        self.assertNotEqual(self.action("backend", "task", "frontend"), "deny")

    def test_writer_edits(self):
        for f in ["docs/software/user-manual.md", "README.md"]:
            with self.subTest(allowed=f):
                self.assertEqual(self.action("writer", "edit", f), "allow")
        for f in ["src/app.ts", "docs/design/x.md"]:
            with self.subTest(denied=f):
                self.assertEqual(self.action("writer", "edit", f), "deny")

    def test_workflow_edits(self):
        for f in [".github/workflows/ci.yml", ".gitlab-ci.yml", ".gitlab/ci/agents.yml", "docs/alignment/2026-12-01-1.md"]:
            with self.subTest(allowed=f):
                self.assertEqual(self.action("workflow", "edit", f), "allow")
        for f in ["src/app.ts", "ci/scan.sh", "README.md", "Dockerfile"]:
            with self.subTest(denied=f):
                self.assertEqual(self.action("workflow", "edit", f), "deny")

    def test_secrets_not_read(self):
        for f in [".env", ".env.local", "secrets/key.pem"]:
            with self.subTest(file=f):
                self.assertNotEqual(self.action("backend", "read", f), "allow")

    def test_env_example_is_not_a_secret(self):
        """.env.example holds placeholders: an agent reads it and updates it (a write needs a read first)."""
        self.assertEqual(self.action("backend", "read", ".env.example"), "allow")
        self.assertNotEqual(self.action("backend", "read", ".env.production"), "allow")


def load_yaml():
    try:
        import yaml
        return yaml
    except ImportError:
        return None


YAML = load_yaml()
SCHEMA = tool("CHECK_JSONSCHEMA_BIN", "check-jsonschema")


@unittest.skipUnless(YAML, "PyYAML not installed")
class AllowedTools(unittest.TestCase):
    """No CI job allows a command that runs anything (a shell, an interpreter,
    a download): one such entry makes the rest of the list pointless. A
    command allowed with every argument (`Bash(npm:*)`) is in WIDE_OK, with
    the reason it is needed; anything else names what it runs
    (`Bash(python3 -m pytest:*)`, `Bash(python3 scripts/split-issue.py check:*)`)."""
    RUNS_ANYTHING = {"bash", "sh", "zsh", "python", "python3", "perl", "ruby", "curl", "wget", "eval", "exec",
                     "env", "sudo", "xargs", "source", "timeout", "nohup", "ssh", "nc", "docker", "uv", "uvx",
                     "pipx", "deno", "bun"}
    WIDE_OK = {
        "git": "branches, commits, rebase and push are the task; the hooks block tags and force",
        "npm": "the stack's install, build and test (CUSTOMIZE per stack)",
        "npx": "the stack's tools (tsc, eslint, playwright) (CUSTOMIZE per stack)",
        "node": "running the project's own scripts (CUSTOMIZE per stack)",
        "ls": "reading the tree", "cat": "reading files (the hooks block .env and secrets/)",
        "sed": "reading a range of lines", "mkdir": "new folders",
        "head": "reading the start of a file or of an output", "tail": "reading the end of a log",
        "grep": "searching files and outputs (the hooks block .env and secrets/)", "wc": "counting lines",
        "echo": "printing text: it runs nothing",
    }

    def grants(self):
        files = [os.path.join(d, f) for d in (os.path.join(TEMPLATE, ".github", "workflows"),
                                              os.path.join(TEMPLATE, ".gitlab", "ci"))
                 for f in sorted(os.listdir(d)) if f.endswith(".yml")]
        files.append(os.path.join(TEMPLATE, ".gitlab-ci.yml.example"))
        for path in files:
            text = pathlib.Path(path).read_text(encoding="utf-8")
            for m in re.finditer(r'(?:--allowedTools|TOOLS:)\s+["\']+([^"\']+)', text):
                for entry in re.findall(r"[A-Za-z_]\w*(?:\([^)]*\))?", m.group(1).replace("${{ env.TOOLS }}", "")):
                    yield os.path.relpath(path, TEMPLATE), entry

    def test_the_lists_are_found(self):
        self.assertGreater(len({f for f, _ in self.grants()}), 4)

    def test_no_command_that_runs_anything(self):
        for path, entry in self.grants():
            with self.subTest(path=path, entry=entry):
                self.assertNotEqual(entry, "Bash", "every command allowed: list them")
                m = re.fullmatch(r"Bash\((.*)\)", entry)
                if not m:
                    continue
                words = m.group(1).removesuffix("*").removesuffix(":").split()
                if words[0] in self.RUNS_ANYTHING:
                    self.assertTrue([w for w in words[1:] if not w.startswith("-")],
                                    f"{entry} runs anything: allow what it runs, e.g. Bash({words[0]} -m pytest:*)")
                if len(words) == 1:
                    self.assertIn(words[0], self.WIDE_OK, f"{entry} allows every argument: name the subcommand, "
                                  "or add it to WIDE_OK with the reason")


class GitLabPipeline(unittest.TestCase):
    """The GitLab pipeline of a full profile, merged from its includes as GitLab does."""

    KEYWORDS = {"default", "include", "stages", "variables", "workflow", "image", "services", "cache",
                "before_script", "after_script"}

    PROFILE = {"ci": "gitlab", "tracker": "gitlab", "features": ["ci-agents", "team-tasks", "split", "spec-sync"]}

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        profile.render_tree(TEMPLATE, cls.tmp, cls.PROFILE)
        def load(rel):
            with open(os.path.join(cls.tmp, rel)) as f:
                return YAML.safe_load(f) or {}
        root = load(".gitlab-ci.yml.example")
        cls.merged = {}
        for inc in root.get("include", []):
            cls.merged.update(load(inc["local"]))
        cls.merged.update({k: v for k, v in root.items() if k != "include"})
        cls.jobs = {k: v for k, v in cls.merged.items() if k not in cls.KEYWORDS}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def test_references(self):
        stages = set(self.merged.get("stages", [])) | {".pre", ".post"}
        for name, job in self.jobs.items():
            if not isinstance(job, dict):
                continue
            ext = job.get("extends", [])
            for e in [ext] if isinstance(ext, str) else ext:
                with self.subTest(job=name, extends=e):
                    self.assertIn(e, self.jobs)
            for n in job.get("needs", []):
                n = n["job"] if isinstance(n, dict) else n
                with self.subTest(job=name, needs=n):
                    self.assertIn(n, self.jobs)
            if not name.startswith(".") and "stage" in job:
                with self.subTest(job=name, stage=job["stage"]):
                    self.assertIn(job["stage"], stages)

    def test_registry_login_before_install(self):
        for name, job in self.jobs.items():
            script = job.get("script", []) if isinstance(job, dict) else []
            script = [script] if isinstance(script, str) else script
            installs = [i for i, s in enumerate(script) if re.match(r"(npm ci|pip install|mvn|conan install)", str(s))]
            if installs and not name.startswith("."):
                before = [s for s in (job.get("before_script") or []) + script[:installs[0]]]
                with self.subTest(job=name):
                    self.assertTrue(any("registry.sh login" in str(s) for s in before), f"{name}: no login before install")

    @unittest.skipUnless(SCHEMA, "check-jsonschema not installed")
    def test_schema(self):
        p = os.path.join(self.tmp, "merged-gitlab-ci.yml")
        put(p, YAML.safe_dump(self.merged, sort_keys=False))
        r = run([SCHEMA, "--builtin-schema", "vendor.gitlab-ci", p])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


class GitLabPipelineOwnCi(GitLabPipeline):
    """The same checks with the project's own CI: security.yml in place of ci.yml."""

    PROFILE = dict(GitLabPipeline.PROFILE, project_ci="own")

    def test_security_jobs_replace_the_ci(self):
        self.assertIn("security-vulnerabilities", self.jobs)
        self.assertNotIn("build", self.jobs)


if __name__ == "__main__":
    unittest.main()
