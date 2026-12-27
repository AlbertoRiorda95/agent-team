# 10. Reference

<!-- nav -->
[← 9. Change and upgrade](09-change-and-upgrade.md) · [Manual index](README.md) · [11. Integrations not yet validated →](11-integrations-not-yet-validated.md)
<!-- /nav -->

## Skills

| Plugin skill | Template skill | What it does |
|---|---|---|
| `setup` | | installs and configures the template; first time only; `--to-issues` also creates the issues |
| `design-studio` | `/design-studio` | design session for the project, a feature or a whole milestone (`--milestone M0`), writes the specs; `--to-issues` goes on to the issues and the split |
| `create-issues` | | milestones and issues from the roadmap and the ready specs; turns "Design:" issues into features and tasks |
| `split-issue` | | one or several issues (or a milestone) into one task per role, after your approval of each |
| `dispatch` | | starts the ready tasks with the project's starter |
| `upgrade` | | new plugin version or new profile, keeping your changes |
| `next` | | where the project stands and the command to run next; reads only |
| `ci-watch` | | `start [minutes]`, `stop`, `status`: a background watch over the open pull or merge requests that fixes a failed CI and pushes the fix |
| | `/handoff` | a short note so a fresh session continues the work |
| | `clean-architecture` | layers for a backend with real business rules, preloaded by backend; removed by `setup` when the stack does not fit |
| | `/local-ci` | runs the CI checks on your computer and fixes the failures; for convenience or instead of a missing CI |
| | `/document` | has the `writer` agent write or update the software documentation in `docs/software/` |
| | `design-system` | the project's tokens and visual rules, preloaded by designer and frontend |
| | `anonymize-queries` | before a web search, a fetch or an online tool about the project's code: the query names the technology, never the project, its logic or the machine; `scripts/hooks/web-query.sh` blocks what a program can recognize. |

Claude can propose `next`, `design-studio`, `create-issues`, `split-issue` and
`dispatch` by itself; each shows its plan and asks before changing anything.
`setup`, `upgrade` and `ci-watch` run only when you type them.

**Plugin skills** come with the plugin (or the clone of the repository, for
Codex and OpenCode) and work in every project: in Claude Code they are
`/agent-team:<name>`; in Codex and OpenCode ask for them by name. **Template
skills** are copied into each project (`.claude/skills/`, `.agents/skills/`),
so they work for anyone who opens the project, with or without the plugin.
`design-studio` is both: the two run the same procedure,
`docs/roles/design-studio.md`; use the plugin's when you have it, since only
it has `--to-issues`.

## Scripts

| Command | What it does |
|---|---|
| `python3 scripts/agent-team.py profile` | the profile, and what is outside it |
| `python3 scripts/agent-team.py prune [--dry-run]` | removes files and sections outside the profile |
| `python3 scripts/tracker.py check \| config \| list \| show N` | the tracker: connection, settings, open issues, one issue |
| `python3 scripts/create-issues.py [--dry-run] [--team] [--migrate]` | milestones and issues; a "Design:" issue whose spec is ready becomes the task (one row) or the feature with the tasks as sub-issues; `--migrate` moves old "M0 · ..." parent issues to milestones |
| `python3 scripts/split-issue.py check \| propose \| create` | the split of one issue: validate a plan, post it, create it; `"depends_on": ["12:api"]` waits for a task of issue 12's plan, which must be created first |
| `python3 scripts/dispatch.py [--apply] [--per-role N] [--max N] [--milestone M1 \| --all]` | the ready tasks of the first milestone, checked against their spec row on the main branch; stops at a milestone that still has "Design:" issues; with `--apply` rewrites the changed ones, starts them and closes the feature issues whose sub-issues are all closed (GitHub) |
| `python3 scripts/alignment.py follow-ups <role>` | the unticked follow-up actions of a role in the open entries of `docs/alignment/`; the agent jobs put them in the prompt |
| `python3 scripts/alignment.py audit [--apply [<entry> ...]]` | each unticked action of the open entries: covered by an open issue, no task, for the user, or nothing to do; the entries to resolve; with `--apply` one `request` issue per action no task covers |
| `python3 scripts/alignment.py resolve` | sets `status: resolved` and a Resolution on the open entries whose boxes are all ticked (what `ci/alignment-resolve.sh` runs) |
| `scripts/git-hooks/spec-sync.sh` | feature `spec-sync`, local: Git hook (`post-merge`, `post-commit`) that runs create-issues after a spec change on the main branch |
| `./scripts/create-labels.sh` | GitHub labels |
| `python3 scripts/usage.py [--since DATE]` | tokens and cost of this project's agent sessions, local or in CI ([Measure it](#measure-it)) |
| `./scripts/install-skills.sh`, `./scripts/check-skills.sh` | recommended skills for your stack, the `security-guidance` plugin if you turned it on, and a check that the agents find the skills |
| `ci/agent-started.sh HARNESS` | GitLab: at the start of an agent job, a note with the link to the job, on the merge request of the branch or on the issue `TASK_ID` |
| `ci/workflow-request.sh PR` (or `--issue ISSUE`) | after an agent run, turns the "Workflow patch (apply by hand)" of the pull request into a `request` issue for the workflow role (key `workflow-patch: #PR`), labelled `agent:workflow` when `AGENT_DISPATCH_TOKEN` is set |
| `ci/alignment-resolve.sh TRACKER` (TRACKER: `github` or `gitlab`) | after a push to the default branch that touches `docs/alignment/`, resolves the entries whose boxes are all ticked and that are still open, in a pull or merge request of its own |
| `ci/agent-stopped.sh check TRACKER ISSUE [RUN]` (TRACKER: `github` or `gitlab`) | after an agent run on an issue with no open pull request closing it, puts the issue on `hold` (the agent label stays) so it frees its role's dispatch slot; `resume` removes `hold` when the agent starts again |
| `python3 scripts/ci-watch.py start [--every MIN] \| stop \| status \| check \| once \| retry REF` | the CI watch of `/agent-team:ci-watch`: every few minutes reads the open requests' CI with `gh` or `glab`; on a failed one, the owner of the task (or the first harness) fixes it in a temporary worktree, the lead when the fix is in the CI files the owner's role cannot change, and the script pushes; a ```` ```diff ```` patch in the agent's answer is applied; `check` shows what it would fix; `retry '#14'` tries a commit again; state and log in `.git/agent-team-ci-watch/`; settings in `ci_watch` of `.agent-team/config.json` |
| `ci/pr-sections.sh BODY [ISSUE]` | the sections of `docs/agents/merge-requests.md` a description lacks, and `Closes #ISSUE`; the agent job runs it after a task |
| `bash ci/npm-workspaces.sh <script>` | an npm script in every workspace, succeeding while there is none yet (the root scripts of an npm monorepo) |

## Files the agents read by situation

| File | When |
|---|---|
| `docs/agents/dependencies.md` | before adding a dependency or writing something generic |
| `docs/general/libraries.md` | the team's libraries: what they do, how to get them |
| `docs/general/knowledge.md` | the task needs context that is not in the code: the knowledge sources and how to reach them ([8. Knowledge sources](08-knowledge-sources.md)) |
| `docs/general/private-terms.txt` | read by the hook, not the agents: the project's words a web search must never carry ([8. Searching online](08-knowledge-sources.md#searching-online)) |
| `docs/context/` | the documents listed there as sources |
| `docs/agents/merge-requests.md` | opening or updating a merge request |
| `docs/agents/ci.md` | a check fails, or tests, UI, workflows or CI change |

## Configuration

`.agent-team/config.json`, every key optional:

| Key | Meaning |
|---|---|
| `harnesses`, `runners`, `ci`, `project_ci`, `roles`, `features` | the profile ([3. Set up a project](03-set-up-a-project.md#the-profile)) |
| `tracker` | `auto` (GitHub or GitLab from the remote, `local` without one), `github`, `gitlab`, `local`, `jira`, `linear`, `redmine`, `none` |
| `starter`, `start_command` | how a task starts (below) |
| `local` | `{"dir": "docs/tasks"}` |
| `jira` | `{"url", "project", "issue_type", "subtask_type"}` |
| `linear` | `{"team", "project"}`: milestones need a project |
| `redmine` | `{"url", "project", "started_status", "hold_status"}` |
| `ci_watch` | `{"every": 10, "max_attempts": 2, "harness", "command"}`: minutes between two checks, own fixes still failing before it leaves a request to a person, the tool that fixes when the task has no `runner:` label, a whole command in its place (`{prompt}`, otherwise the task on stdin) ([4. Red CI](04-run-the-project.md#red-ci-on-the-open-requests)) |

Environment variables `AGENT_TEAM_TRACKER`, `AGENT_TEAM_STARTER` and
`AGENT_TEAM_START_COMMAND` override the file. Secrets only in the environment:
`JIRA_EMAIL` + `JIRA_API_TOKEN` or `JIRA_PAT`, `LINEAR_API_KEY`, `REDMINE_API_KEY`.

## Starters

| Starter | What "start" does | Default for |
|---|---|---|
| `label` | adds `agent:<role>`; on GitHub that starts the agent workflow | GitHub |
| `gitlab-pipeline` | adds `agent:<role>` and runs the agent pipeline | GitLab |
| `command` | marks the task, runs `start_command` with `{number} {id} {ref} {role} {title} {url} {tracker} {harness}` | any tracker, when `start_command` is set |
| `print` | marks the task and prints how to start it in a session | the other trackers |

## Labels

| Label | Meaning |
|---|---|
| `agent:<role>` | the task runs on that role; on GitHub adding it starts the agent |
| `runner:<tool>` | the tool that owns the task, added by its first run; remove it to move the task to another tool |
| `agent:team` | the whole task by one agent, every role it touches, without subagents (GitLab: `AI_FLOW_ROLE=team`) |
| `agent:split` | GitHub: Claude proposes a split in a comment (GitLab: `SPLIT_ISSUE`) |
| `hold` | dispatch never starts this task; with an `agent:` label, the agent stopped without a pull request and the task takes no slot |
| `alignment-needed` | the merge request changes something other roles rely on |
| `request` | a check or small change with no spec: the agent follows `docs/agents/requests.md` |
| `ai-review` | two reviews of the pull request, rules and spec |

## CI secrets and variables

| Name | Where | Used by |
|---|---|---|
| `ANTHROPIC_API_KEY` or `CLAUDE_CODE_OAUTH_TOKEN` | GitHub secret, GitLab variable | Claude Code jobs |
| `OPENAI_API_KEY` | secret / variable | Codex jobs |
| `CODEX_MODEL` | GitHub variable | Codex model (empty: Codex's default) |
| `AGENT_PR_TOKEN` | GitHub secret | Codex and OpenCode pull requests that start the CI |
| `AGENT_WORKFLOW_TOKEN` | GitHub secret | the workflow role's runs only: a token with the workflows permission, to push `.github/workflows/` |
| `OPENCODE_MODEL`, provider keys | variable, secrets | OpenCode jobs |
| `AGENT_RUNNERS`, `AGENT_DEFAULT_RUNNER` | GitHub variables | which tool runs which role |
| `AGENT_ALLOWED_USERS` | GitHub variable, optional | the logins that may start agents, among those with write access ([6. Who can start an agent](06-scenario-remote.md#who-can-start-an-agent)) |
| `AGENT_AUTODISPATCH`, `AGENT_DISPATCH_TOKEN` | GitHub variable, secret | dispatch at every merge |
| `AGENT_DISPATCH_PER_ROLE`, `AGENT_DISPATCH_MAX` | GitHub variables | its limits (1 and 3) |
| `GITLAB_ACCESS_TOKEN` | GitLab variable | splits; `spec-sync`; Codex and OpenCode merge requests |
| `JIRA_EMAIL` + `JIRA_API_TOKEN` or `JIRA_PAT`, `LINEAR_API_KEY`, `REDMINE_API_KEY` | GitHub secrets, GitLab variables | `spec-sync` and dispatch in CI with those trackers |
| `REGISTRY_TOKEN` | GitHub secret, GitLab masked variable | read access to the team's registry, when the job token is not enough (`ci/registry.sh`) |
| `REGISTRY_PUBLISH_TOKEN` | secret of the `release` environment (GitHub), protected variable of `release` (GitLab); on your computer, exported only for the command | publishing this project's package on a `v*` tag (`ci/registry.sh publish`) |
| `DEPENDABOT_REGISTRY_TOKEN` | Dependabot secret | Dependabot updates of the team's packages |
| the token of each knowledge base (`CONFLUENCE_TOKEN`, ...) | GitHub secret, GitLab masked variable; on your computer, exported by each person | the MCP servers of `docs/general/knowledge.md`, in the agent jobs only ([8. Knowledge sources](08-knowledge-sources.md#credentials)) |
| `AI_FLOW_*`, `TASK_ID`, `SPLIT_*` | GitLab pipeline variables | starting a job ([6. Scenario: remote](06-scenario-remote.md#gitlab)) |

## Where the tools find things

| | Claude Code | Codex | OpenCode |
|---|---|---|---|
| Project rules | `CLAUDE.md` → `AGENTS.md` | `AGENTS.md` | `AGENTS.md` |
| Roles | `.claude/agents/*.md` | `.codex/agents/*.toml` | `.opencode/agents/*.md` |
| Skills | `.claude/skills/` | `.agents/skills/` | `.claude/skills/` or `.agents/skills/` |
| Forbidden commands | `.claude/settings.json` | `.codex/rules/agent-team.rules` | `permission` in `opencode.json` and agents |
| Hooks | `.claude/settings.json` → `scripts/hooks/` (the roles' own: `role-hooks.sh`; frontend, backend, devops and designer cannot Write or Edit in another role's folders, the ones in `AGENTS.md`: `role-writes.sh`; what a command does to a file is for the review) | `.codex/hooks.json` → `scripts/hooks/`, once you trust them | `.opencode/plugins/` (only the check of web queries) |
| Web search | `WebSearch`, `WebFetch`, checked by `web-query.sh` | its own search off (`web_search` in `.codex/config.toml`: no hook sees it); a `web` MCP server, checked | `websearch`, `webfetch`, checked by the plugin |
| Settings | `.claude/settings.json` | `.codex/config.toml` | `opencode.json` |

## What a run costs

Agent team adds no fees: you pay the model provider (an API key, billed per
token) or use your subscription's quota, plus CI minutes for runs in CI. A
run's cost depends on the model, the size of the task and of the code it
reads, so the template bounds each run instead. On GitHub the bound is time,
not turns: claude-code-action marks a run as failed when it counts more turns
than `--max-turns`, even if the run opened its pull request.


| Run | Limit |
|---|---|
| a task, Claude Code on GitHub | 60 minutes |
| a task, Claude Code on GitLab | 30 turns |
| an `@claude` mention, an `ai-review` review, a split | 20 minutes each |
| a `/agent` request | as the owner's task job |
| Codex or OpenCode jobs | 60 minutes |

A turn is one model response, with its tool calls. Every run compacts its
context at 200,000 tokens. Start with low dispatch limits (one task per role,
three in total) and raise them once you know your numbers.

### Measure it

Every agent run in CI reports what it used: the input, cache and output
tokens, the calls, the time and, for Claude Code and OpenCode, the cost at
list price. On GitHub the table is in the run's summary page and in the
`usage-<job>` artifact; on GitLab it is at the end of the job log and in the
`usage.jsonl` artifact. With a subscription the tokens count against your
plan's limits, and the cost is what they would cost through the API.

When a run stops short, the same table lists the commands the agent was
refused (`Permission denied`): each one cost a turn, and a command that is
right for the task goes into `--allowedTools` of the workflow.

For the work you do locally (setup, a design session, `create-issues`, a
split, a task run by hand), run `python3 scripts/usage.py`. It reads what
Claude Code, Codex and OpenCode record on your computer and shows one row per
session of this project; `--since 2026-11-01` keeps the recent ones. With
LiteLLM, `key-spend.sh` also gives the spend of each role's key.

## Token costs

What every agent reads on every turn costs on every request: `AGENTS.md`
(about 1,200 tokens after setup), `CLAUDE.md`, the descriptions of the agents
and skills of the tool in use, and the tools of active MCP servers. Role
prompts, specs and `docs/agents/` cost only when an agent opens them. Files
of other tools, trackers and workflows cost nothing unless an agent searches
or opens them: the profile removes them anyway, so no agent stumbles on
instructions for tools you do not have.

To keep costs down: one task per session, handoff notes instead of long
sessions, MCP servers only on the agents that need them, and few skills per
role.

### The plugin's commands

A command such as `/agent-team:dispatch` costs little to load (its skill is
under 1,000 words). What costs is the model calls that follow. The skill does
not choose what the model reads: every call re-reads the whole conversation
(system prompt, tools, `AGENTS.md`, `CLAUDE.md`, everything said before), in
Claude Code, Codex and OpenCode alike. Measured on the demo project, the plan
of a dispatch took about 63,000 tokens in a fresh session and 105,000 to
276,000 in sessions already under way, for the same two calls and little output:
the context is the cost.

Inside a session, the mechanical commands (`dispatch`, `create-issues`) take
four model calls, the fewest a plan with your yes can take: run the plan,
summarize it, apply it after your yes, report. The scripts read the tracker
themselves, and `dispatch.py --apply --expect <id>` starts only the plan you
saw, so nothing is run again to confirm it.

What saves the context:

- **No session at all.** In a terminal, `python3 scripts/dispatch.py --ask`
  and `python3 scripts/create-issues.py --ask` show the plan and ask y/N.
  No tokens, whatever tool and model you use.
- **A shell command from inside the tool**, without a model call:

  | Tool | Shell command | Does the output reach the model? |
  |---|---|---|
  | Claude Code | `! python3 scripts/dispatch.py` | yes: it is added to the conversation and read at the next call |
  | Codex | `!python3 scripts/dispatch.py` (on an empty prompt) | no, it is only shown in the terminal |
  | OpenCode | `!python3 scripts/dispatch.py` | yes: it is added to the conversation as a tool result |

  Use the forms without `--ask` there (`dispatch.py`, then `dispatch.py
  --apply --expect <id>`; `create-issues.py --dry-run`, then
  `create-issues.py`): the tools do not pass keyboard input to the command.
- **A short session.** The same command costs about four times as much at the
  end of a long session as at its start. Start a new conversation for it, or
  shrink the one you have:

  | Tool | New conversation | Summarize the current one |
  |---|---|---|
  | Claude Code | `/clear` | `/compact` |
  | Codex | `/new` | `/compact` |
  | OpenCode | `/new` (or `/clear`) | `/compact` |

`design-studio`, `split-issue` and `setup` need the model's judgment (an
interview, a proposal, a review): their cost is the work itself.

## This manual

For people who change the manual itself, in the plugin's repository; nothing
to do in your projects. The manual is written in Markdown, one file per chapter in `docs/manual/`.
`docs/manual.html` is generated from those files and never edited by hand:

```bash
pip install markdown==3.11.2
python3 scripts/build_manual.py           # regenerate docs/manual.html
python3 scripts/build_manual.py --check   # fails if the HTML is not built from the current Markdown
```

The HTML records a hash of the Markdown it was built from; `--check` compares
it with the files, and the repository's CI runs it on every pull request. To
check before every commit: `git config core.hooksPath .githooks`.

---

<!-- nav -->
[← 9. Change and upgrade](09-change-and-upgrade.md) · [Manual index](README.md) · [11. Integrations not yet validated →](11-integrations-not-yet-validated.md)
<!-- /nav -->
