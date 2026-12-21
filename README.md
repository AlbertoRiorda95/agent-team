# Agent team

**Run your software project as the lead of a development team whose
developers are AI agents.** You decide what to build in a design session,
approve the plan, choose what starts, and merge. The team (designer,
frontend, backend, devops; optimizer, security, writer and workflow when you ask) asks the
questions, writes the specs, turns them into issues, implements each task on
its own branch and opens merge requests (pull requests on GitHub) that
explain themselves.

It works with **Claude Code, Codex and OpenCode**, and in three scenarios:

| Scenario | The agents run | You need to be there | Good for |
|---|---|---|---|
| **Local** | in your session, on your computer | yes | starting in minutes, exploring, design work |
| **Remote repository** | in GitHub Actions or GitLab CI, started from issues | no: you come back to merge requests | a backlog, parallel tasks, a full trail |
| **Custom orchestrator** | where your orchestrator runs them, from Jira, Linear, Redmine or your queue | no | your tracker, your infrastructure, your priorities |

The way you work is the same in all three: design a feature with the
designer, turn its spec into issues, split the big ones, start the ready
tasks, review and merge ([What Agent team is](docs/manual/01-what-it-is.md)).

## Get started

```bash
claude plugin marketplace add AlbertoRiorda95/agent-team
claude plugin install agent-team@agent-team
```

Then, in your repository: `/agent-team:setup`. With Codex or OpenCode, see
[Install](docs/manual/02-install.md#in-codex-or-opencode).

## Quick start

A first feature, from an empty repository to a merge request, in the local
scenario (Claude Code). Lines starting with `>` are what you type; the rest is
an example of what the agent answers, shortened and not literal. Each command
shows its plan and asks before changing anything:

```text
> /agent-team:setup
  Profile: Claude Code, GitHub, no tracker? Stack: TypeScript + Node?
> yes, yes
  (interview: commands, folders per role, models)
  Branch chore/agent-team-setup: 42 files, 3 differ from yours - showing diffs...
  Project design written in docs/design/project.md (roadmap: M0 Foundations, M1 Login).
  Next: merge the setup branch, then /agent-team:design-studio <feature>.

> /agent-team:design-studio login page
  Round 1 of the questions:
  Q1 - email and password only? Recommended: yes
  Q2 - who can sign up: anyone, or invited users? Recommended: anyone
  Q3 - session in a cookie or a token? Recommended: cookie
> 1 yes, 2 yes, 3: cookie
  ...
  docs/design/login.md is ready: yes. Task breakdown: 1 backend, 2 frontend.
  Committed on design/login, merge request "design: login" opened.

> /agent-team:create-issues
  create-issues (dry run):
    create  Login · 1/2 · backend: Auth endpoints and sessions
    create  Login · 2/2 · frontend: Login page          (needs 1/2)
  Go on?
> yes
  Created #12, #13 in milestone M1.

> /agent-team:split-issue 12
  #12 touches one role and fits one merge request: no split needed.

> /agent-team:dispatch
  Would start (1): #12 backend
  Waiting: #13 (needs #12)
> yes
  Started #12 on branch feat/12-auth-endpoints. Merge request opened when done.
  (you review and merge; run dispatch again to start #13)

> /agent-team:next
  State: design ready, 2 issues (1 closed, 1 open), 0 running, 0 merge requests to review.
  Next: /agent-team:dispatch
```

Where to go from here:

- the steps above in detail: [Set up a project](docs/manual/03-set-up-a-project.md)
  and [Run the project](docs/manual/04-run-the-project.md)
- agents on your computer, in CI or in your orchestrator:
  [local](docs/manual/05-scenario-local.md),
  [remote repository](docs/manual/06-scenario-remote.md),
  [custom orchestrator](docs/manual/07-scenario-custom.md)
- docs, designs and tickets the agents read:
  [Knowledge sources](docs/manual/08-knowledge-sources.md)
- new plugin version or profile: [Change and upgrade](docs/manual/09-change-and-upgrade.md)
- every command, file and setting: [Reference](docs/manual/10-reference.md)

## Manual

The user manual is in [`docs/manual/`](docs/manual/README.md), and as a single
page in [`docs/manual.html`](docs/manual.html):

1. [What Agent team is](docs/manual/01-what-it-is.md)
2. [Install](docs/manual/02-install.md)
3. [Set up a project](docs/manual/03-set-up-a-project.md)
4. [Run the project](docs/manual/04-run-the-project.md)
5. [Scenario: local](docs/manual/05-scenario-local.md)
6. [Scenario: remote repository](docs/manual/06-scenario-remote.md)
7. [Scenario: custom orchestrator](docs/manual/07-scenario-custom.md)
8. [Knowledge sources](docs/manual/08-knowledge-sources.md)
9. [Change and upgrade](docs/manual/09-change-and-upgrade.md)
10. [Reference](docs/manual/10-reference.md)

## Commands

| Command | What it does |
|---|---|
| `/agent-team:setup` | installs the template for your profile (tools, CI, tracker, roles, features) and configures it |
| `/agent-team:design-studio <feature>` | a design session with the designer: questions in rounds, a ready spec with its task breakdown |
| `/agent-team:create-issues` | milestones and issues from the roadmap and the ready specs, after a dry run |
| `/agent-team:split-issue <n>` | one issue into one task per role, created only after your yes |
| `/agent-team:dispatch` | starts the tasks whose dependencies are done (merged and their issues closed) |
| `/agent-team:upgrade` | a new plugin version, or a new profile, merged with your changes |
| `/agent-team:next` | where the project stands and which command to run next; read-only |
| `/agent-team:ci-watch start` | in the background, fixes the failed CI of the open pull or merge requests and pushes the fix; no tokens while it waits; `stop` and `status` |

You can also just say what you want: the agent proposes `next`, `design-studio`,
`create-issues`, `split-issue` or `dispatch` when one fits, and runs it only
after you agree; each shows its plan and asks before changing anything.
`setup` and `upgrade` change many files at once, and `ci-watch` pushes on its
own, so they run only when you type them.

## Repository layout

```
.claude-plugin/     plugin manifest and marketplace (plugin "agent-team")
.githooks/          git hooks for this repository
.github/            CI workflows for this repository
skills/             the eight skills above (also usable from Codex and OpenCode)
scripts/            template_sync.py (install and upgrade), build_manual.py (the HTML manual)
template/           the project template the plugin installs
docs/manual/        the user manual, one Markdown file per chapter
docs/manual.html    the same manual as one page, generated
tests/              template install and upgrade, profiles, trackers, guardrails, registry,
                    CI scripts, sessions, tools
CHANGELOG.md        release history
```

## Develop

```bash
claude plugin validate . --strict          # manifest, marketplace, skills
bash tests/test_template_sync.sh           # install and upgrade scenarios
python3 tests/test_profiles.py             # every sample profile renders, loads and lints; switching profiles
python3 tests/test_trackers.py             # issue scripts on the six trackers (fakes), and a real Redmine (Docker)
python3 tests/test_upgrade.py              # upgrade from the released version (main) to this tree
python3 tests/test_tools.py                # hooks, Codex rules, OpenCode permissions, GitLab pipeline schema
python3 tests/test_registry.py             # ci/registry.sh offline, and live with Docker (REGISTRY_LIVE=0 to skip)
python3 tests/test_pins.py                 # every pinned action SHA is the release its comment names (network)
python3 tests/test_scripts.py              # labels, spec-sync hook, skills scripts, Dependabot and workflow schemas
python3 tests/test_sessions.py             # Claude Code, Codex, OpenCode sessions against a scripted model; custom scenario
python3 tests/test_install.py              # the plugin installed from a marketplace and updated (claude CLI)
python3 tests/test_ci_scripts.py           # install-scanners, scan, reference on sample projects (network, venv)
python3 tests/test_project_ci.py           # a project's own ci.yml, run by act in Docker (ACT_BIN; network)
python3 tests/test_litellm.py              # the LiteLLM gateway with Docker (LITELLM_LIVE=0 to skip)
python3 tests/test_links.py                # external links of the documentation (network)
python3 scripts/build_manual.py            # after editing docs/manual/*.md
git config core.hooksPath .githooks        # refuse commits with a stale docs/manual.html
```

The `Validate` workflow runs these checks on every pull request, plus
`actionlint` on the template's workflows and `build_manual.py --check`; it
installs the Codex and OpenCode CLIs, check-jsonschema and Conan so that no
test is skipped, and runs the hooks, the registry script and the profiles on
macOS too. The tests that drive a tool skip when it is missing locally: to
skip none, install what that workflow installs at its versions (Codex, OpenCode
1.x and, with `OPENCODE2_BIN`, 2.x, check-jsonschema, Conan, actionlint, act as
`ACT_BIN`), plus a JDK, Maven and Gradle; the scanner test needs about 4 GB free
in `TMPDIR` for grype's database. The sessions use `tests/mockllm.py`, a scripted model, so they need no API key. For
every release, bump `version` in `.claude-plugin/plugin.json` and add a
`CHANGELOG.md` entry with its upgrade notes: projects stay on the version they
installed until they upgrade.

## Credits and license

MIT, see `LICENSE`. Some rules in the template adapt ideas from
[mattpocock/skills](https://github.com/mattpocock/skills) (MIT): see `NOTICE.md`.
