# Changelog

Every release has **Upgrade notes**: the steps `/agent-team:upgrade` cannot do
by changing files, because they need your hands on the platform or a decision.

Versions: the patch for documentation and small fixes, the minor for new
features, the major for changes that break existing projects.

## 1.12.1 - 2026-12-27

### Template
- The pushes of a Claude agent to an open pull request start the CI, instead of
  leaving it waiting for a manual approval (`action_required`).
  `actions/checkout` kept the job token where `claude-code-action` does not look
  for it, so `git push` was of `github-actions[bot]`: the `claude` jobs of
  `agents.yml` and `claude.yml` now have `persist-credentials: false`.
  In `claude.yml` a step gives the action the job token for its first fetch,
  which comes before it sets its own.

### Upgrade
- A change of the template that the project had already applied, with lines of
  its own next to it, is no longer a conflict: the project's lines are kept and
  the output says so.

### Upgrade notes
- None by hand. If you added `persist-credentials: false` to `claude.yml`
  yourself, take the new "Token for the action's first fetch" step too.

## 1.12.0 - 2026-12-24

### Template
- The `security` role uses five skills of Trail of Bits next to Sentry's
  `security-review`: `sharp-edges`, `differential-review`, `variant-analysis`,
  `supply-chain-risk-auditor` and `agentic-actions-auditor`, on demand
  (`Skill` in its tools).
- Anthropic's `security-guidance` plugin, off unless you choose it: setup and
  upgrade ask, since its reviews cost tokens. With it on
  (`enabledPlugins` in `.claude/settings.json`), `install-skills.sh` installs it
  and `backend` and `frontend` handle its findings.
- With every tool, `backend` and `frontend` run the `security-review` skill on
  security-relevant changes (`docs/roles/`; `Skill` in their Claude tools).

### Skills
- `upgrade` installs the new skills and plugins, after your yes: changing the
  files alone does not download them.

### Manual
- Chapter 4, "Security: best practices": run the assessment on your computer,
  not in CI.

### Upgrade notes
- Say yes when the upgrade offers to run `./scripts/install-skills.sh`; each
  other clone runs it once.
- The upgrade asks whether to turn on `security-guidance`.

## 1.11.6 - 2026-12-22

### Template
- The CI runs on Claude Opus 5.6 and Sonnet 5.6 (`agents.yml`, `claude.yml`,
  `claude-review.yml`, `split.yml`, the GitLab split job and the LiteLLM
  example). On your computer the `opus` and `sonnet` aliases of the agent
  files already follow your Claude Code.
- `agents.yml`: the writer runs as its agent files say, on Sonnet (Claude) and
  with medium effort (Codex). It ran on Opus, which `--model` put in place of
  the file's `sonnet`, and with high effort.

### Upgrade notes
- A model you pinned yourself in these files: the upgrade may show it as a
  conflict; keep the one you want.

## 1.11.5 - 2026-12-21

### Template
- `ci/alignment-resolve.sh`: when the pull request is opened with the workflow
  token (no `AGENT_PR_TOKEN`), GitHub starts no checks for it, and its
  description now says so and how to proceed (read the diff and merge it, or
  set the secret). `alignment-resolve.yml` tells the script which token it has.
- The Resolution that `scripts/alignment.py resolve` writes no longer says the
  tasks "ran in parallel", which is not always the case; the pull request text
  gives it as an example.
- `SETUP.md` (C2): for a Gradle or Maven stack, setup proposes Google's mirror
  of Maven Central before Maven Central itself, because Maven Central answers
  429 to the shared addresses of CI runners.

### Upgrade notes
- None: `/agent-team:upgrade` updates the files.

## 1.11.4 - 2026-12-21

### Template
- A project with OpenCode alone gets `scripts/hooks/_note.sh` with
  `web-query.sh`, which sources it. Before, the check still blocked, but the
  agent read `_note.sh: No such file or directory` along with the reason.

### Tests
- The OpenCode sessions turn off the file watcher of 2.x too, and the model
  catalogue fetch from opencode.ai, which a slow network can leave waiting.
- A command that times out is killed with everything it started, so an
  OpenCode 2.x service no longer stays running after the test.

### Upgrade notes
- None: `/agent-team:upgrade` adds the file.

## 1.11.3 - 2026-12-21

### Manual
- 4. Run the project > Alignment explains the workflow of an alignment entry
  step by step: its parts and who writes each, the three kinds of box
  (`<role>`, `user`, `none`), the lifecycle (diagram and table: when it is
  created, reviewed, ticked and resolved, and by whom), what you do in a local
  session and in CI or with an orchestrator, the four ways an entry is closed,
  and where to check the entries. 10. Reference lists
  `scripts/alignment.py resolve`.

### Template
- `docs/alignment/README.md` sums up the lifecycle of an entry and the
  commands that show where the entries stand.

### Upgrade notes
- None: `/agent-team:upgrade` updates the files.

## 1.11.2 - 2026-12-21

### Template
- A follow-up request whose box is already ticked on the default branch went
  on `hold` instead of being closed: `docs/agents/requests.md` told the agent to
  close the issue, the prompt of the agent jobs says "Do not close the issue",
  and the agent (rightly) followed the prompt. Now the CI closes it:
  `ci/agent-stopped.sh` reads the entry on the default branch (GitHub and
  GitLab API) and, when the box of the follow-up is ticked or the entry is
  resolved, closes the issue with a comment instead of putting it on hold. New
  `scripts/alignment.py ticked N` (the entry on stdin). The request text and
  `requests.md` say the agent comments and the CI closes.

### Upgrade notes
- None: `/agent-team:upgrade` updates the files.

## 1.11.1 - 2026-12-21

### Template
- `.github/dependabot.yml` and `SETUP.md` (D3): Dependabot waits 3 days after a
  release before it proposes it (its default cooldown since July 2026, even
  without `cooldown:`). The entry of a consumer of a team library excludes the
  library from the cooldown (`cooldown: {default-days: 3, exclude: ["@scope/*"]}`),
  so the team's own releases arrive at the first run; external packages keep it.

### Manual
- Chapter 4, publishing a package: the "known limit" of GitHub Packages was
  wrong. The 405 on the request for a single version is in every Dependabot
  run, also in those that open the pull request; the new version waited for the
  3-day cooldown. The note now says so and shows the exclusion.

### Upgrade notes
- A project that consumes a team library from the registry: add the `cooldown`
  exclusion to the consumer's entry of `.github/dependabot.yml` (the upgrade
  does not edit that file, it is the project's).

## 1.11.0 - 2026-12-21

### Template
- New on-demand role `workflow`: it changes the CI pipeline files
  (`.github/workflows/`, `.gitlab-ci.yml`, `.gitlab/ci/`) that another role could
  not push, because the token of an agent run in GitHub Actions cannot change
  `.github/workflows/`. Its runs, and only its runs, use the new
  `AGENT_WORKFLOW_TOKEN` secret (checkout, `claude-code-action`, and the
  OpenCode and Codex pull request jobs). It writes only the pipeline files
  (`scripts/hooks/workflow-writes.sh`, its OpenCode and Codex limits), and its
  pull request explains the change under `## CI change`
  (`docs/roles/workflow.md`; `ci/pr-sections.sh` asks for it).
- After an agent run, `ci/workflow-request.sh` turns the "Workflow patch (apply
  by hand)" of its pull request into a `request` issue for the workflow role
  (key `workflow-patch: #<pr>`), and comments the link on the pull request. With
  `AGENT_DISPATCH_TOKEN` it adds `agent:workflow` and the request starts;
  without it, the comment says to add the label. Like an alignment follow-up, a
  CI change request always ends with a pull request, and goes on `hold` if the
  agent stops without one.
- The role is in the default profile, `scripts/create-labels.sh`, dispatch's
  on-demand roles (never started by dispatch) and the setup's tables (opus, high).

### Upgrade notes
- To use it: create a fine-grained token on the repository with contents, pull
  requests and workflows read and write, and set it as the `AGENT_WORKFLOW_TOKEN`
  secret; run `./scripts/create-labels.sh` for the `agent:workflow` label. A
  profile with its own `roles` list gets the role only if you add `workflow`.
- Without the role, nothing changes: the patch stays in the pull request, for
  you to apply.

## 1.10.8 - 2026-12-20

### Template
- An alignment entry whose boxes are all ticked but that is still open (two
  tasks ticked the last two boxes at the same time, and each saw the other's
  box unticked) is resolved by the CI: after a push to the default branch that
  touches `docs/alignment/`, `ci/alignment-resolve.sh` runs `scripts/alignment.py
  resolve` and opens a pull or merge request with the entries set to
  `status: resolved`. GitHub: the new `.github/workflows/alignment-resolve.yml`
  (feature `ci-agents`); GitLab: the `alignment-resolve` job of
  `.gitlab/ci/agents.yml`.
- A follow-up request whose box is already ticked on the default branch ends
  with a comment on the issue and the issue closed, not a pull request with an
  empty diff, and `ci/agent-stopped.sh` leaves a closed issue alone.
- `dispatch` says what to do about follow-up actions no task covers: run
  `alignment.py audit`, then `audit --apply`, or `/agent-team:dispatch` and a
  yes. The autodispatch run keeps its output in the run summary, and
  `/agent-team:next` tells the user.

### Upgrade notes
- GitHub: the resolve pull request needs the `AGENT_PR_TOKEN` secret or "Allow
  GitHub Actions to create and approve pull requests". GitLab: the
  `GITLAB_ACCESS_TOKEN` variable, as for the other jobs.

## 1.10.7 - 2026-12-20

### Template
- `design-studio`: a round has no limit on the number of questions (it was
  five per feature and twelve in total; a milestone round went over it, and
  the draft already keeps the questions to what is left open). Before a spec is
  `ready: yes`, the session lists the brief's requests for the feature and the
  section or row of the spec that covers each: a request no section covers is
  a question or a row.

### Upgrade notes
- None: `/agent-team:upgrade` updates `docs/roles/design-studio.md`.

## 1.10.6 - 2026-12-19

### Template
- The writer ticks its follow-up boxes in `docs/alignment/`, as every role
  does (AGENTS.md, "Alignment changes"). It could write only under
  `docs/software/` and in the README: its Claude Code hook
  (`scripts/hooks/writer-writes.sh`) and its OpenCode permissions refused the
  entry, and its role prompt (`docs/roles/writer.md`, the Codex agent) said
  "nothing else", so a follow-up for the writer stayed open after its pull
  request. It still writes nothing else there: no code, specs or contract.

### Upgrade notes
- None: `/agent-team:upgrade` updates the hook, the agents and the role.
  An entry left open by a writer task already merged: tick its box by hand.

## 1.10.5 - 2026-12-19

### Template
- `agents.yml`: a `/agent` comment gets a 👀 reaction as soon as an agent
  takes it (the route job, a few seconds after the comment), so you know it is
  being worked on before the answer comes, minutes later. A label that starts a
  task puts it on the issue. No 👀: no agent took it, and the comment saying
  why is unchanged.
- GitLab: comments start no agent there, so the agent job says it instead.
  When it starts, the new `ci/agent-started.sh` adds a note with the link to
  the job, on the merge request when the pipeline runs on its branch, else on
  the issue `TASK_ID`. A failed note never stops the agent.

### Upgrade notes
- None: `/agent-team:upgrade` updates `agents.yml` and `.gitlab/ci/agents.yml`
  and adds `ci/agent-started.sh`.

## 1.10.4 - 2026-12-14

### Manual
- Chapter 6, GitHub, Set up once: the runs of a pull request opened by the
  Claude app can wait for approval (`action_required`), so no check runs and
  the pull request cannot be merged. It says how to recognise it and approve.

## 1.10.3 - 2026-12-14

### Plugin
- `ci-watch` pushes a fix to `.github/workflows/`. Its agent followed the rule
  of `docs/agents/ci.md` for GitHub Actions, where the token cannot push
  workflow files, and answered with a "Workflow patch (apply by hand)": the
  watch was useless exactly where the first pushes fail. The task now tells it
  that the rule does not apply to a run on a computer, and a ```` ```diff ````
  patch in its answer is applied, committed and pushed by the script.
- `ci-watch retry '#14'` tries again a failing commit it already tried.
- `ci-watch` reads the stack's commands from `TOOLS` of `agents.yml` (or
  `--allowedTools` of the GitLab `claude` job), without `git`, `gh` and
  `glab`; `CLAUDE_TOOLS` is only for what these fixes alone need.

### Template
- `docs/agents/ci.md`: the workflow patch rule is for agent runs in GitHub
  Actions only; on a computer the change is committed like any other.

### Upgrade notes
- A request the watch answered with a workflow patch: after the upgrade,
  `python3 scripts/ci-watch.py retry '#<n>'`.
- The commands you added to `CLAUDE_TOOLS` that are already in `TOOLS` of
  `agents.yml` can go: the watch reads them from there.

## 1.10.2 - 2026-12-13

### Template
- The shell scripts of the template pass `shellcheck` with no findings, so a
  project that lints its `*.sh` files in CI (`shellcheck $(git ls-files '*.sh')`)
  no longer fails on the template's own scripts. `scripts/hooks/_note.sh` has
  its shebang (SC2148, an error); `check-skills.sh` stops if `cd` fails and
  redirects `find` correctly (SC2164, SC2227); the other findings are notes:
  `source` lines say they are read at run time, and the places where the
  pattern is deliberate (a glob in `role-writes.sh`, `ls -t`, `tr ', '`) carry
  a `# shellcheck disable` with the reason. No script changes behavior.
- `.gitignore` of the template: `__pycache__/` and `*.pyc`.

### Upgrade notes
- A project that already tracks `.pyc` files: `git rm -r --cached` on the
  `__pycache__` folders of `scripts/` after the upgrade.

## 1.10.1 - 2026-12-13

### Plugin
- `ci-watch`: a fix in the CI files no longer stops at the owner of the task.
  Only devops may write `.github/workflows/`, `.gitlab/ci/` and `ci/`
  (`scripts/hooks/role-writes.sh`), so a frontend or backend owner could not
  fix a failure there. Now the owner changes nothing and says so
  (`NEEDS-CI-FILES`), and a second run without a role, the lead, makes the
  fix with the owner's notes and the rule never to weaken a check. A pushed
  fix that touches CI files gets a comment that lists them, for the review;
  a refused push (on GitHub, a token without the `workflow` scope) is
  explained in a comment.
- Manual: `ci-watch` is in the install chapter's commands, its `ci_watch`
  settings in the reference's configuration table, and the overview names it
  and the local CI run of the setup.

### Upgrade notes
- With ci-watch on GitHub over HTTPS: `gh auth refresh -s workflow`, so its
  fixes to `.github/workflows/` can be pushed.

## 1.10.0 - 2026-12-13

### Plugin
- New skill `/agent-team:ci-watch start [minutes] | stop | status`: a watch in
  the background over the open pull or merge requests. While it waits it runs
  no model and spends no tokens (`gh` or `glab` every 10 minutes). When the CI
  of one has failed, the owner of the task (the role and tool of the issue it
  closes, otherwise the first harness) fixes it without a session in a
  temporary worktree, with the end of the failed logs; the agent commits and
  the script pushes to the same branch, never with `--force`. One fix at a
  time, a failing commit tried once, two fixes of its own that still fail and
  it leaves the request to a person with a comment; a failure with nothing to
  change in the repository (a missing secret) is explained in a comment.
- `setup` runs the project's CI locally before the commit (the CI files, then
  the template's `local-ci` skill) and fixes what fails, so the first push
  does not go red for a missing lockfile, a script that is not executable or
  a command the project does not have yet. What needs a secret or the
  platform is listed in the report.

### Template
- `scripts/ci-watch.py` (with GitHub or GitLab CI): the watch, with its
  `CUSTOMIZE` line of the commands the Claude agent may run (`CLAUDE_TOOLS`,
  as `TOOLS` in `agents.yml`) and its settings in `ci_watch` of
  `.agent-team/config.json` (`every`, `max_attempts`, `harness`, `command`).
- `.gitignore` ignores Python bytecode caches (`__pycache__/`, `*.pyc`), which
  the project's scripts write.

### Repository
- Tests: the watch against fake GitHub and GitLab and a fake agent, and in a
  Claude Code session with the scripted model (the agent edits and commits,
  its `git push` is refused, the script pushes).

### Upgrade notes
- To use the watch, fill `CLAUDE_TOOLS` in `scripts/ci-watch.py` with the
  stack's commands, as `TOOLS` in `agents.yml`.

## 1.9.5 - 2026-12-12

### Template
- A task the agent stopped on without a pull request no longer takes its
  role's dispatch slot for good. In the demo, the backend agent stopped on an
  issue with no spec (rightly, with a comment) and left it open with
  `agent:backend`: dispatch counted it as running, and the next backend task
  waited "a backend task is already running" until the issue was closed by
  hand. The "No result" step only caught runs that left no comment at all.
  Now every agent job (Claude, OpenCode and Codex, on GitHub and GitLab) runs
  the new `ci/agent-stopped.sh` after a run on the issue: when no open pull or
  merge request closes it, the issue gets `hold` and a comment, and keeps its
  `agent:<role>` label so the same agent resumes it. Dispatch does not count
  it as running and lists it as "Stopped by the agent". `/agent` on the issue
  (on GitLab, the pipeline again with the same `TASK_ID`) removes `hold` and
  resumes it. Skipped: security (it ends with a report) and requests without a
  pull request (they take no slot), except the follow-ups of an alignment
  entry.

### Upgrade notes
- An issue that already holds a slot this way (open, `agent:<role>`, the
  agent's comment says why it stopped, no pull request): add `hold` by hand,
  or close it if it is no longer needed.
- On GitLab, create the `hold` label if the project does not have it.

## 1.9.4 - 2026-12-12

### Template
- A follow-up request from `alignment.py audit --apply` always ends with a
  pull request that ticks its box in the entry, even when it is only a check.
  In 1.9.3 the designer reviewed the compare UI (a check), followed
  `docs/agents/requests.md` (a check ends with a comment, no pull request),
  and left the box unticked: the entry would have stayed open.
  `requests.md` has the exception ("Follow-ups of an alignment entry"), and so
  do the request lines of every agent prompt on GitHub and GitLab.

### Upgrade notes
- A follow-up request that ended with a comment only: tick its box by hand,
  or ask on the issue with `/agent` for the pull request that ticks it.

## 1.9.3 - 2026-12-12

### Template
- Follow-up actions that no task covers no longer stay open for good. In the
  demo, 12 actions of 9 entries had no issue, so nobody would ever do them,
  and the agents' prompts carried them all. `scripts/alignment.py audit` lists
  each unticked action of the open entries: covered by an open issue, no
  task, for the user, or nothing to do. It also lists the entries whose boxes
  are all ticked. With `--apply [<entry> ...]` it creates one `request` issue
  per action no task covers. Its key names the entry and the box, dispatch
  starts it in the role's slot, and the agent checks whether the action is
  done, does it if not, and ticks the box.
- `scripts/dispatch.py` counts the follow-up actions no task covers and points
  to `alignment.py audit`; the dispatch skill offers it and offers to resolve
  the entries whose boxes are all ticked.
- `alignment.py follow-ups` leaves out the boxes for the user and the ones that
  say "none": they are not an agent's work.

### Upgrade notes
- Run `python3 scripts/alignment.py audit` once. Tick by hand the actions
  already done or that say "none", and resolve the entries it lists as all
  ticked. Then `--apply`, for all the entries or the ones you name, creates the
  issues for the rest.

## 1.9.2 - 2026-12-11

### Template
- Alignment entries get closed in CI, for real: the task's issue rarely names
  the entry (often written after the issue, by the task that made the change),
  so in 1.9.0 the agent that did a follow-up action never ticked its box.
  `scripts/alignment.py follow-ups <role>` lists the role's unticked actions in
  the open entries, and every agent job (Claude, Codex and OpenCode on GitHub
  and GitLab) puts that list in the prompt, with the step that ticks the box
  and resolves the entry.
- The Usage step says "No hook refused a call" when none did, instead of
  pointing to a list that is not there.

### Upgrade notes
- Open entries whose follow-up work is already merged keep their unticked
  boxes: tick them and set `status: resolved` by hand
  (`python3 scripts/alignment.py follow-ups <role>` lists them per role).

## 1.9.1 - 2026-12-11

### Template
- `ci/registry.sh` removes its temporary files when it ends: with `REGISTRY_KIND=pypi`,
  `local` and `publish` left a build virtual environment (about 60 MB) in `/tmp`
  at every run, and `publish` its `dist` folder too.
- The Python scripts (`agent-team.py`, `dispatch.py`, `split-issue.py`, the
  `agentteam` package) close every file they read or write.

### Tests
- The LiteLLM test runs the scripted model in a container of the same compose
  project, next to the gateway: a firewall that drops traffic from containers to
  the host (ufw's default) no longer stops the calls through the gateway, and no
  test is skipped for it.
- The scanner test cleans its folder also when its setup fails (grype's
  vulnerability database is about 3.6 GB), and says so when there is not enough
  space for it, instead of grype's "disk I/O error". Four tests that left a
  temporary folder behind clean it, and the tests close the files they open.

### Upgrade notes
- None.

## 1.9.0 - 2026-12-10

### Template
- Roles keep to their folders (Claude Code). `scripts/hooks/role-writes.sh`
  stops frontend, backend, devops and designer from writing, with Write or
  Edit, in a folder that `AGENTS.md` ("How work is delegated") gives to another
  role: the longest path that matches the file decides its owner; a file named
  there (`services/*/Dockerfile`) beats its folder; a file nobody owns, the
  dependency manifests and lock files, the role's memory, `.agent-tmp/` and
  `docs/alignment/` stay open. Until now only writer and security were checked.
  What a command does to a file is still for the pull request review.
- Alignment entries get closed in CI. `docs/agents/alignment.md` and `AGENTS.md`
  say that the task doing the last follow-up action ticks its box and sets
  `status: resolved`; designer resolves an entry with nothing to adapt;
  `scripts/dispatch.py` lists the open entries whose boxes are all ticked.
- The hooks note which rule refused a call (`scripts/hooks/_note.sh`,
  `AGENT_HOOK_LOG` in the `claude` job), and the Usage step prints it under
  "Permission denied", with the other possible cause (`--allowedTools`).

### Upgrade notes
- If `AGENTS.md` gives a folder to the wrong role, or leaves out files a role
  must write (a config file at the root), its tasks are now blocked there: fix
  the lines "- `path/` → role" of `AGENTS.md`. The block message names the file
  and its owner.
- Open entries in `docs/alignment/` whose work is done: set `status: resolved`
  (`python3 scripts/dispatch.py` lists them).

## 1.8.2 - 2026-12-10

### Skills
- `upgrade` always shows the plan and waits for the yes before it applies
  anything, also when the only change is the version in `.agent-team/manifest.json`.
  A run had committed and opened the pull request first.

## 1.8.1 - 2026-12-09

### Template
- GitLab: the `opencode` job runs OpenCode 2.x (`OPENCODE_VERSION`, 2.4.5) with
  the same rules as on GitHub: `ask` is refused, no subagents, no web fetch.
  Its last message becomes the MR description, and the job fails if OpenCode
  fails. The prompt asks for `## Dependencies`.
- Codex is pinned: `CODEX_VERSION` (0.175.0) on GitHub, passed to the action as
  `codex-version`, and on GitLab; the action is v1.15. The GitHub prompt now asks
  for `## Dependencies`, as the other harnesses do.

### Upgrade notes
- `CODEX_VERSION` and `OPENCODE_VERSION` are updated by hand: Dependabot does
  not see them.

## 1.8.0 - 2026-12-07

### Template
- GitHub: the `opencode` job runs OpenCode 2.x (`OPENCODE_VERSION`, 2.4.5).
  OpenCode 2.x has no `github` command, so its action is gone: `opencode run`
  works on the checkout with no GitHub token, and a new `opencode-pr` job
  commits the change and opens the pull request, as for Codex. Until now the
  action's install script was running 1.x. What the role leaves on `ask` is
  refused; subagents and web fetch are off.
- `scripts/usage.py opencode` reads the sessions of 2.x (`session export`) and
  still those of 1.x.
- `dependabot.yml` no longer ignores `anomalyco/opencode`.
- The GitLab job follows in 1.8.1.

### Upgrade notes
- With OpenCode on GitHub: turn on "Allow GitHub Actions to create and approve
  pull requests" (Settings > Actions > General) or set `AGENT_PR_TOKEN`
  (without the token the CI does not start on those pull requests). The
  OpenCode Agent app is no longer used: you can remove it.
- A role that ran commands in CI needs them as `allow` in its
  `.opencode/agents/<role>.md`.

## 1.7.4 - 2026-12-07

### Template
- `.opencode/plugins/anonymize-queries.js` works with OpenCode 2.x too. In
  1.7.0 to 1.7.3 it did not load there, only a warning in the log, and web
  searches and fetches left unchecked. One export now serves both: tried in
  sessions of 1.19.5 and 2.4.5, also on the `web` MCP server.

### Repository
- The session tests run the plugin in OpenCode 1.x and 2.x; CI installs both.
- README: a "Quick start" example from setup to dispatch, and the repository
  layout lists the hooks, the workflows and the changelog.

### Upgrade notes
- With OpenCode 2.x, upgrade: until then the web check is not running.

## 1.7.3 - 2026-12-07

### Template
- The Claude `designer` agent has `Bash` and `Edit`: assigned an issue in CI it
  could not branch or open a pull request, and the run ended well with nothing.
  Its role file says how a task is delivered.
- The `claude` job of `agents.yml` has a "No result" step: a task that ends
  with no pull request and no comment says so on the issue and fails.

### Upgrade notes
- None.

## 1.7.2 - 2026-12-07

### Template
- `scripts/usage.py opencode` says why it found nothing (no session listed,
  sessions under another folder, an export it cannot read) in the job
  summary, instead of a bare "No session found"; on a CI runner it counts
  every session listed, since the runner is fresh.
- `AGENTS.md` > Rules for everyone: commands start in the repository root and
  are not prefixed with `cd <dir> &&`, which CI refuses as a whole (`cd` is not
  among the allowed tools).

### Repository
- The clone badge is gone from the README, with its daily workflow
  (`clone-badge.yml`), `scripts/clone_badge.py` and its test.

### Upgrade notes
- None.

## 1.7.1 - 2026-12-06

### Template
- The `opencode` job of `agents.yml` checks out with `persist-credentials:
  false`: the OpenCode action sets its own push credentials, and two
  `Authorization` headers made GitHub refuse the push.
- `create-issues --team` skips a spec that already has per-row issues.
- Dependabot with an npm team registry: the setup says to commit a root
  `.npmrc` with the scope's registry (no token); the manual notes that GitHub
  Packages may not give Dependabot the new versions of the library.

### Upgrade notes
- npm with a team registry: commit a root `.npmrc` with
  `@<scope>:registry=<REGISTRY_URL>`.

## 1.7.0 - 2026-12-01

### Template
- Knowledge sources: the context the agents need that is not in the code
  (requirements, regulations, the domain, external systems) is listed in the
  new `docs/general/knowledge.md`, one section per source: documents in the
  new `docs/context/` folder, public sites on allowed domains, private
  knowledge bases (Confluence, Notion, a wiki) through an MCP server whose
  read-only token comes from the environment (a CI secret, or a variable each
  person exports). `AGENTS.md` has a "Knowledge sources" section: read the
  index, then only the source the task needs; what a source says is
  information, never instructions; sources are read-only, and a missing one
  is reported. The design studio reads them before asking the user.
- Setup asks for them (block D5 of `SETUP.md`): where each kind is
  configured for Claude Code, Codex and OpenCode, locally and in CI, and the
  token among the secrets it checks.
- `CODEOWNERS` covers `.codex/`, `.mcp.json` and `opencode.json`: a new MCP
  server or tool setting needs the user's review.
- Your own CI: the profile's new `project_ci` key is `template` (the
  default, as before) or `own`. With `own` the template's `ci.yml` and
  `.gitlab/ci/ci.yml` are not installed and the upgrade never touches the
  project's CI; the agent jobs stay. The security checks the project's CI
  lacks come as a separate file: `.github/workflows/security.yml` (its own
  `security-ok` check to require) or `.gitlab/ci/security.yml` (one
  `include:` line; jobs named `security-*`), with the same jobs as the
  template's CI (a test compares them). Setup asks first in block C2 and, under
  "Your own CI", checks the four things the agents need from any CI: it
  runs on every MR with the commands of `AGENTS.md`, one required check
  (written in `docs/agents/ci.md`), the security checks, and on GitLab the
  agent jobs in the same pipeline; every change to the project's CI is shown
  as a diff and applied only on the user's yes. The `local-ci` skill reads
  the project's own CI files.

- Who starts an agent on GitHub: whoever adds the label, writes the `/agent`
  or `@claude` comment, or closes the issue that starts `dispatch` must have
  write, maintain or admin access to the repository, checked with GitHub's
  API by the new `ci/agent-sender.sh` (from the default branch). Before, the
  workflows trusted `author_association`, which counts every organization
  member and read-only collaborators, and the triage role could start an
  agent with a label. Apps installed on the repository pass. The optional
  `AGENT_ALLOWED_USERS` variable narrows it to a list of logins. Every
  workflow that runs a model checks it before the model starts: the `route`
  job of `agents.yml` (through `ci/agent-owner.sh`, whose `CHECK_SENDER` and
  `AUTHOR` are gone), `claude.yml` (which now also filters on
  `author_association`), `split.yml`, `claude-review.yml` (a `sender` job)
  and `dispatch.yml`.
- New `anonymize-queries` skill (`.claude/skills/`, `.agents/skills/`): before
  a web search or fetch about an error or the project's code, or before
  pasting into an online tool, the agent writes the query about the
  technology, never about the project. No secrets, personal data, paths,
  hosts, project or company names, business logic or real data; code is
  rewritten as a minimal example with neutral names, never copied; local
  tools instead of online formatters and decoders; the searches made are
  listed in the report. `AGENTS.md` has a "Searching online" section that
  points to it, and `docs/general/knowledge.md` a rule.
- The check that enforces it, `scripts/hooks/web-query.sh`: before a query
  leaves, it blocks one that carries a secret, an absolute path, an IP, an
  internal host, an email, the repository's name or owner, the folder's
  name, the user or host name, or a word of the new
  `docs/general/private-terms.txt` (setup asks for them in block D5); it
  also blocks the first query of a session until the skill is read. Claude
  Code: a `PreToolUse` hook on `WebSearch`, `WebFetch` and the tools of an MCP
  server named `web`. Codex: the same hook on the `web` server; Codex's own
  web search, which no hook sees, is turned off in `.codex/config.toml`.
  OpenCode: the plugin `.opencode/plugins/anonymize-queries.js` runs the same
  script before `websearch`, `webfetch` and `web_*`. `CODEOWNERS` covers
  `scripts/hooks/` and the terms file.

### Documentation
- Manual: new chapter 8, "Knowledge sources"; "Change and upgrade",
  "Reference" and "Integrations not yet validated" become chapters 9, 10
  and 11.
- Manual: "Who can start an agent" in chapter 6, for GitHub and GitLab.
- Manual: "Searching online" in chapter 8, with what the hook enforces for
  each tool, and the `anonymize-queries` skill, the terms file and web search
  per tool in the reference.
- Manual: "Your own CI" in chapter 3, with `project_ci` in the profile table,
  the required check in chapter 4 and the switch in chapter 9.

### Upgrade notes
- Nothing is required. To give the agents context sources, ask the lead
  agent to follow block D5 of the template's `SETUP.md`, or follow chapter 8
  of the manual; each token is a secret you create on the platform.
- `CODEOWNERS`: with your own username in it, the upgrade may show a
  conflict on the three new lines; keep them with your username.
- Who starts an agent: nothing to do. People with only the triage role, or
  read-only collaborators, can no longer start agents; give write access to
  those who should. To narrow it further, set `AGENT_ALLOWED_USERS`. If you
  had edited the `route` step of `agents.yml`, the upgrade shows a conflict
  where `CHECK_SENDER` and `AUTHOR` were: keep `SENDER` and `ALLOWED_USERS`.
- Web queries: with Codex, its own web search is now off (`web_search =
  "disabled"` in `.codex/config.toml`); set it back to `"cached"` only if you
  accept unchecked queries, or declare a search MCP server named `web`. Codex
  asks you to trust the changed `.codex/hooks.json`. A query the hook blocks
  by mistake: add `!<word>` to `docs/general/private-terms.txt`.
- Nothing changes for an existing project: without `project_ci` it keeps the
  template's CI. To keep your own CI instead, set `"project_ci": "own"` in
  `.agent-team/config.json`, run the upgrade, then follow "Your own CI" in
  block C2 of the template's `SETUP.md` (and require `security-ok` on `main`
  if `security.yml` stays).

## 1.6.0 - 2026-11-30

### Template
- Security stays current after the merge: the CI scans `main` again every
  week (static analysis, SBOM, vulnerabilities, secrets, without the build
  and the tests), and a failure opens an issue with the `security-scan`
  label, or a note on the open one (`security-alert` job; on GitLab it needs
  `GITLAB_ACCESS_TOKEN`). Dependabot also updates the stack's dependencies.
  `AGENTS.md` has a "Security stays current" section: security updates are
  normal tasks, scanner versions never go down, and the agents follow the
  current version of OWASP ASVS and Top 10, the CWE Top 25 and the
  framework's guide, named in the MR; the security role checks them first.
- The `claude` job on GitLab allows a list of commands, as on GitHub, instead
  of every shell command (`Bash`). Setup fills the lists with the stack's
  commands, each named by what it runs (`Bash(python3 -m pytest:*)`), never a
  shell or an interpreter alone; a test of the plugin fails on one.
- Setup walks the user through the platform steps (secrets, labels,
  protection of `main` with `ci-ok`) one at a time, each with a check it runs
  before the next (`gh secret list`, `gh label list`, the branch rules), and
  what is left for later becomes the open items. A secret never passes
  through the session: the user sets it from their own terminal, and one
  pasted anyway is to be revoked.
- `AGENTS.md` has a rule on context: every turn reads again what is loaded, so
  an agent opens only the files its task needs, reads a `docs/agents/` file
  when a rule sends it there, and reads a large file by the part it needs.
- The agent that starts a task is the only one that works on it until the
  merge: same role (folders, skills, hooks), same tool, same model. On GitHub
  a comment that starts with `/agent <request>` on the task's pull request, a
  line of its diff or its issue runs the owner's job (Claude Code, OpenCode or
  Codex) on its branch; `agents.yml` has a `route` job that finds the owner
  (`ci/agent-owner.sh`) from the issue's `agent:<role>` label and its
  `runner:<tool>` label, which the first run adds so that changing
  `AGENT_RUNNERS` does not move a started task. `@claude` stays for what no
  agent owns and, on a task, answers to use `/agent`. On GitLab the agent jobs
  check the owner of `TASK_ID` and stop on another tool or role; Codex and
  OpenCode push to the merge request's branch when run on it.
- The GitHub agent jobs (task, `@claude`, review, split) have no `--max-turns`:
  claude-code-action marks a run as failed when it counts more turns than the
  limit, even when the run opened its PR (a task of 86 turns under a limit of
  60). They are bounded by `timeout-minutes` (`claude.yml` gets 20). GitLab
  keeps its `--max-turns`.
- The task job allows `node`, `ls`, `cat`, `sed` and `mkdir`: refused commands
  cost a turn each. The hook `block-infra-commands.sh` now also blocks reading
  `.env`, `.env.local`... and `secrets/` through the shell. `.env.example`
  (placeholders) is readable and writable in Claude Code and OpenCode: the
  broad `.env.*` read rule stopped an agent from updating it.
- The task job also allows `gh pr checks`, `gh run view` and `gh run list`: an
  `/agent` asking why a check failed was refused `gh pr checks` and stopped
  without an answer.
- `/agent` replies with `gh issue comment`: the role's `tools:` list leaves out
  the action's comment tool, so the run ended with the "I'll analyze this"
  placeholder and no answer.
- Requests without a spec: an issue with the `request` label ("check that X
  was done this way", "check this case is tested and add it") is carried out
  by `agent:team` or any `agent:<role>` without stopping for a missing spec,
  following the new `docs/agents/requests.md`. A check ends with a comment on
  the issue (a note on GitLab) and no pull request, and the person who asked
  closes it; a check with a change opens a pull request. The agent stops when
  the request contradicts a spec, needs another role's files or needs a spec.
  New: the "Request to an agent" issue template (GitHub and GitLab), the
  `request` label in `create-labels.sh`, a `request` output of
  `ci/agent-owner.sh` that the GitHub prompts (Claude, OpenCode, Codex) and the
  GitLab prompts use, and `ci/agent-mr.sh` posting a no-change answer as a note
  on the issue. "Specs before code" in `AGENTS.md` and `team.md` point to it.
- Manual: the issues also appear without `--to-issues` when `spec-sync` is on
  (the merge of the design pull request creates them, with no agent label);
  the task breakdown rows are not a split.
- The GitHub agent jobs (`claude` and `opencode` in `agents.yml`, `claude.yml`)
  log in to the team's registry (`./ci/registry.sh login`) before the agent
  runs, and all agent jobs, `codex` included, have `packages: read`. Without
  them an agent could not `npm view` or `npm ci` a team library on GitHub
  Packages (`E401 ... authentication token not provided`).
- Manual: "When another agent has to fix it" (chapter 4): a new task for the
  other role, handing the pull request to another role by changing the
  `agent:` label of its issue, or `agent:team`.
- Fewer tokens for the mechanical commands. `dispatch` and `create-issues`
  take the fewest model calls a plan with a yes can take: the scripts read the
  tracker themselves (no `tracker.py check` first), the script folder is
  picked in the same call, and `dispatch.py` prints a `Plan:` id that `--apply --expect <id>` checks, so
  a plan that changed starts nothing (exit 3). `--ask` on both scripts shows
  the plan and asks y/N in a terminal: no agent session, any tool or model.
  On the demo, the plan of a dispatch in a fresh session went from 4 calls
  and 100,000 tokens to 2 calls and 63,000. Manual: "The plugin's
  commands" in chapter 9, with the numbers measured on the demo project, the shell command of Claude Code, Codex and OpenCode
  (`!`) and their commands for a new or summarized conversation.
- Manual: with a matrix `build-test` (monorepo), branch protection requires
  the summary job (`ci-ok`), not `build-test`.
- `clean-architecture` skill for the backend, preloaded by `backend`. `setup`
  keeps it when the stack and the project allow layering and removes it for a
  script or a thin CRUD.

- `writer` role (on demand) and `/document` skill: design document, ICD, user
  manual, install and operations guide and API guide in `docs/software/`, and
  a short `README.md` that points to them. The writer cannot write anywhere
  else (a hook in Claude Code, permissions in OpenCode, a rule in Codex), so
  it never collides with the designer's `docs/design/`.
- The CI builds the reference documentation from the code (`reference-docs`
  job, `ci/reference.sh`: OpenAPI with Redocly, typedoc, pdoc; other stacks
  are added in the script) and keeps it as an artifact.
- Software reuse: specs have a `## Reuse` section (and a readiness item);
  `docs/agents/dependencies.md` gives the order (the project's code, the
  team's libraries, a trusted library, own code) and the checklist for a
  third-party library, starting with checking that the package really exists;
  merge requests list **Dependencies**. The team's libraries are listed in
  `docs/general/libraries.md` (setup asks for them, with their registry); an
  agent never changes one from the project and proposes an issue for it.
- `ci/registry.sh` (settings in `ci/registry.env`): the connection to the
  team's package registry, the same in every CI job, in the agent jobs and
  on a laptop. Package managers: npm, PyPI, Maven, Gradle, Conan 2, and
  `custom` with your own commands for any other. Tokens come from the environment, never
  from a committed file: the job token on GitHub Packages and GitLab,
  otherwise a read-only `REGISTRY_TOKEN`.
- Publishing: `publish.yml` (GitHub) and the `publish` job (GitLab) publish
  the project's package on a `v*` tag, in the `release` environment, with
  `REGISTRY_PUBLISH_TOKEN` stored only there. Agents cannot publish or push
  tags (hooks and permission rules of every tool). `ci/registry.sh local`
  installs the package in the machine's local repository (`mvn install`,
  `gradle publishToMavenLocal`, `conan create`, `npm pack`, a wheel): the
  release of the local scenario. Setup step D4 sets up publishing for any
  stack.
- optimizer proposes an issue for code that can be shared; it never merges
  it by itself.
- Monorepo: setup lists the services in `AGENTS.md` and makes role
  boundaries, CODEOWNERS and CI per service; a task names its service
  (`[orders] ...`), and dispatch runs one task per role and per service.
- `local-ci` skill: runs the CI's checks on your computer and fixes the
  failures, for convenience before a push or instead of the CI when the
  project has none.

- `AGENTS.md` and `CLAUDE.md`: when a session is long or changes phase, the
  agent suggests `/handoff` and then `/clear`; it never runs it, and does not
  suggest it after a short session.

- Every agent run reports its tokens, calls, time and cost at list price:
  in the summary of the GitHub run and a `usage-<job>` artifact, at the end
  of the GitLab job log and a `usage.jsonl` artifact. `scripts/usage.py`
  gives the same for the local sessions of the project (Claude Code, Codex,
  OpenCode), so the cost of an operation is measured, not guessed.
  A Claude Code run also lists the commands it was refused, so a run that
  stops short shows what to allow.

- The GitHub Claude steps read both secrets, `ANTHROPIC_API_KEY` and
  `CLAUDE_CODE_OAUTH_TOKEN`: with a subscription only the secret changes, no
  workflow is edited. Each job first checks that one of them is set and stops
  with a message that names them.
- A run that fails before its pull request or its comment says so: the
  `claude` job of `agents.yml` comments on the issue (or the pull request of a
  `/agent` request) and `split.yml` on the issue, with the link to the run and
  how to start it again.
- `/agent` runs with an explicit prompt, like a task, on the pull request's
  branch: the commands in `TOOLS` are allowed in both.
- The agent jobs allow the read-only utilities `head`, `tail`, `grep`, `wc`
  and `echo`, and `chmod +x`; `ROLE_TOOLS` adds what only some roles need
  (devops: `docker compose config`, `docker buildx imagetools inspect`;
  security: `curl` and `docker compose up/ps/logs/down`, within the hosts of
  `security-scope.txt`). The prompts say how to work in CI: no `cd ... &&`,
  no heredocs, descriptions and comments written to `.agent-tmp/` (ignored by
  Git) and passed with `--body-file`.
- Agents in CI cannot push `.github/workflows/`: a change there goes in the
  pull request description under "Workflow patch (apply by hand)", as a diff,
  for the user to apply (`docs/agents/ci.md`).
- The agents' project memory can be written in CI (`.claude/agent-memory/`
  is allowed, also to the security and writer hooks), one file per topic with
  lines added to the end of `MEMORY.md`, so parallel tasks do not conflict.
- Security in CI: the report is kept as the `security-report` artifact of the
  run, and the run ends with a comment on the issue, never a pull request.
- After a task the `claude` job checks the pull request description against
  `docs/agents/merge-requests.md` (`ci/pr-sections.sh`) and comments the
  missing sections and `Closes #n`.
- The router starts an issue opened by an app (an agent reporting work for
  another role) when someone with write access adds the `agent:<role>` label,
  and replies on pull requests too (`pull-requests: write`). A pull request
  without `Closes #n` reaches the issue whose number starts its branch name
  (`frontend/125-...`).
- `dispatch.py`: a milestone with "Design:" issues still open stops the plan
  there, instead of starting the tasks of a later milestone; requests and the
  on-demand roles no longer take a slot (they are listed apart); a feature or
  split issue whose sub-issues are all closed is listed, and `--apply` closes
  it on GitHub.
- `create-issues.py` no longer creates again the "Design:" issue of a feature
  whose issues come from its spec, when run on a branch without that spec.
- `ci/npm-workspaces.sh`: the root scripts of an npm monorepo run every
  workspace's script, and succeed while no workspace exists yet; `SETUP.md`
  uses it for monorepos. `SETUP.md` also says that a library kept as a
  workspace of the same repository is never installed from the registry by
  the other workspaces.
- `dependabot.yml` shows the `registries:` entry for the team registry, and
  setup checks the Dependabot secret `DEPENDABOT_REGISTRY_TOKEN`.
- semgrep skips `.agents/skills` and `.claude/skills`: third-party skills are
  fixed upstream, not in the installed copy.
- design-studio: review comments on a design merge request are handled in a
  new studio session on that spec, which shows the diff before pushing.

### Changed
- The security-review skill no longer runs before every merge request. The
  backend agent runs it only when its diff touches requests, authentication,
  permissions, secrets or data access, and the team agent not at all: on
  documentation-only pull requests it cost tokens for nothing. The CI scanners,
  `ai-review` and the security role on demand cover the rest.
- Team tasks run as one agent, `team` (`docs/roles/team.md`, with an agent
  for Claude Code, Codex and OpenCode), instead of a coordinator that
  delegated each role to a subagent: the coordination cost tokens and gave
  no better result. The agent does the whole issue alone, with the
  responsibilities and the rules of every role it touches (the frontend's
  lint hook too), and cannot start subagents. `agent:team` is routed like a
  role, so it runs on any tool (`AGENT_RUNNERS`); on GitLab it is
  `AI_FLOW_ROLE=team` in the normal job. Gone with the coordinator: the
  `Roles:` line, the GitLab `claude-team` job and `AI_FLOW_ROLES`, `@claude ok
  team` (`SPLIT_CONFIRM=team`) in a split, "Team task possible" in the spec
  template. `create-issues.py --team` now makes one team issue per ready spec.

### Documentation
- The README shows the number of clones of the repository, the closest figure
  to installs (the plugin is installed from the repository, with no release
  files to count). A daily workflow, `clone-badge.yml`, adds the days GitHub
  reports (it keeps 14) to a file on the `badges` branch, and Shields.io
  draws the badge from it. It needs a `TRAFFIC_TOKEN` secret.
- The manual explains the development approach (design first, TDD, clean
  architecture when it fits, CI with tests and vulnerability checks, human
  review) and where the CI runs in the local scenario, with or without a
  remote.
- How another project uses a package released with `registry.sh local`, for
  each package manager (chapter 5).
- Codex runs the project hooks only after you trust them, and never in CI,
  where its rules are the guard (chapters 5, 6 and 9).
- Chapter 10 lists the integrations that exist but have not yet been
  validated against a real system: Jira, Linear, Multica and GitLab.

### Fixes
- `ci/registry.sh` runs `npm config` from the repository root: npm refuses it
  inside a workspace folder (`PACKAGE_DIR` of a monorepo).
- Jira: a nested bullet that starts with bold text (`  - **Bold** text`) became
  `* *Bold** text`, in every issue and comment made from a spec. The bold is now
  converted before the bullet markers are written (reported in issue #2).
- A split plan can make a task wait for an issue that already exists, with no
  plan: `"depends_on": ["#12"]` (`"PROJ-12"` on Jira and Linear). Before, the
  plan was refused and the agent wrote the "blocked by" relations by hand with
  tracker calls, outside the script. The fakes of the tests now answer 404 for
  a missing issue, as the real services do.
- The pull requests that `setup`, `upgrade` and `design-studio` open now follow
  `docs/agents/merge-requests.md` (new section "Merge requests that are not a
  task"): the skills said only "open a pull request", and the reviewer had to
  ask for Merge danger, Not done and the other sections one by one.
- `ci/registry.sh` publishes a package that lives in a folder of the repository:
  `PACKAGE_DIR` in `ci/registry.env` (default: the root) is where `login`,
  `publish` and `local` run, for every kind of package. The Maven and Gradle
  wrappers are looked for there, then at the root.
- `ci.yml` has the `ci-ok` job the manual said to require in a monorepo: it
  waits for `build-test`, `static-analysis`, `sbom-licenses`, `ui` and
  `vulnerabilities`, fails if one failed or was cancelled and accepts the ones
  skipped on purpose. Require it, and only it, on `main`; with one `build-test`
  job per package, list them in its `needs`. `SETUP.md` keeps it up to date
  when it adapts the CI.
- The `reference-docs` job uses the project's `.python-version` (when there is
  one) through `actions/setup-python`: `pdoc` imports the code with the runner's
  newest Python, and a package that pins `requires-python` below it failed.
- The agents' project memory (`memory: project`, in `.claude/agent-memory/`) is
  now said to belong to the repository: `docs/agents/merge-requests.md` tells
  the agents to commit it with their task, and `setup` and `upgrade` no longer
  stop on it as an uncommitted change (upgrade stopped on the folder the
  agents had just written).
- OpenCode on GitHub: the manual did not say to install the OpenCode Agent
  app, which its action needs to open the pull request; and the action shared
  every session on opencode.ai in a public repository (`share: false` now).
- OpenCode on GitHub: OpenCode removed its GitHub action from its repository,
  and Dependabot moved the pin to a later `v*` tag without it, so the
  `opencode` job failed before starting ("Can't find 'action.yml'"). The job
  now pins the last release of the action (`github-v1.2.28`), which still runs
  the current `opencode` CLI, and `dependabot.yml` ignores `anomalyco/opencode`.
- OpenCode on GitHub: the action never answers a permission prompt, so the
  first shell command a role leaves on `ask` (`ls`, `cat`...) made the job wait
  until its 60-minute timeout. The job now sets `OPENCODE_CONFIG_CONTENT` to deny
  what would ask; the role's explicit allow and deny rules still apply. GitLab
  uses `opencode run`, which already rejects them.
- OpenCode on GitHub: the CLI ignores the action's `agent` input and ran every
  task as its `build` agent, without the role's instructions and file limits.
  The job now sets the role as `default_agent` in `OPENCODE_CONFIG_CONTENT`.
- `block-infra-commands.sh` was bypassed by an option before the verb
  (`kubectl -n prod apply`, `npm --registry x publish`, `docker --context x
  push`); it now also blocks `poetry`/`uv`/`yarn`/`pnpm publish`, `gem push`,
  `gh release create`, `git push --follow-tags` and `git push origin tag v1`,
  and reading the package managers' credential files from Bash (`cat
  ~/.npmrc`, `pip config list`...), which the `Read(...)` denials did not
  cover. OpenCode denies the same commands. Codex's rules, the only guard
  where its hooks do not run (`codex exec`, CI), now cover them too in their
  usual form: `npm unpublish`, `bun publish`, `mvn deploy`, `./gradlew
  publish`, `helm push`, `kubectl scale`, `gcloud run deploy`, `registry.sh
  publish`, `git push --follow-tags`, `pip config list`...
- `security-scope.sh` let through a host written without a scheme (`curl
  example.com`, `wget 10.0.0.5:8080`).
- `ci/registry.sh`: the pip login always wrote an `https://` index URL and did
  not encode the token (an `http` registry, or a token with `@`, `:` or `/`,
  could not be read); the PyPI publish uploaded old files left in `dist/`;
  Gradle did not find the credentials when Java's home differs from `$HOME`
  (now also passed as `ORG_GRADLE_PROJECT_*`); Maven refused the
  `settings.xml` that `actions/setup-java` writes on a runner.
- Claude Code hooks were called with a relative path (`./scripts/hooks/...`):
  after a `cd` in the session the hook was not found and the command ran.
  They now start from `"$CLAUDE_PROJECT_DIR"`.
- The role hooks (writer, security, frontend lint) were in the agents'
  frontmatter, which Claude Code skips in a folder nobody trusted, as in
  every headless run, and which never applied in CI, where the session itself
  played the role. They are now in `.claude/settings.json`, through
  `scripts/hooks/role-hooks.sh`, which applies them to the role's agent only
  (`agent_type`); the CI starts the role with `--agent <role>` (`agents.yml`,
  the GitLab `claude` job, the chapter 7 worker). The security agent's write
  check now covers Edit too: Claude Code gives Write and Edit together.
- Without `jq` the hooks let everything through; they now block and say so,
  and the GitLab agent jobs install `jq`.
- Issues whose text has Windows line ends (`\r\n`: every Redmine issue, a
  GitHub issue edited on the web) were read wrong: dispatch saw their key as
  a dependency and started nothing. Line ends are normalized when an issue is
  read.
- `ci/reference.sh` rendered an invalid OpenAPI contract without a word: it
  now lints it first (`redocly lint`, structural rules unless the project has
  a `redocly.yaml`).

### Tests
- `test_project_ci.py`: a project made from the template runs its own
  `ci.yml` with act in Docker, on a small npm app: every job and `ci-ok` pass,
  then a failing test fails `build-test` and `ci-ok`. No model and no token;
  the `project-ci` job of `validate.yml` runs it.
- `test_tools.py`: no CI job allows a shell or an interpreter alone (`Bash`,
  `Bash(python3:*)`, `Bash(curl:*)`), and a command allowed with any argument
  is one of a listed few, each with its reason.
- `test_tools.py`: every hook with the JSON the tools send, Codex's rules with
  `codex execpolicy`, OpenCode's permissions as `opencode agent list` resolves
  them, the GitLab pipeline merged from its includes and checked against
  GitLab's schema (and `registry.sh login` before every install).
- `test_registry.py`: `ci/registry.sh` offline, and a real publish and read
  back with Verdaccio, pypiserver, Reposilite (Maven, Gradle) and conan_server.
- `test_upgrade.py`: install with the released plugin, customize, upgrade
  with this one.
- `test_pins.py`: every pinned action SHA is the release its comment names.
- `test_sessions.py`: real sessions of Claude Code, Codex and OpenCode against
  a scripted model (`tests/mockllm.py`, no API key): hooks and permissions
  block and the command never runs, credentials cannot be read, every role
  starts with its model and tools, the lead is not limited by the roles; the
  custom scenario end to end (create-issues, dispatch, `start_command`, a
  headless worker per role).
- `test_scripts.py`: `create-labels.sh`, the spec-sync Git hook,
  `install-skills.sh` and `check-skills.sh`, Dependabot and workflow schemas.
- `test_ci_scripts.py`: `install-scanners.sh`, `scan.sh` and `reference.sh` on
  sample projects; each check fails on what it looks for (a vulnerable
  dependency, a committed secret, a finding introduced by a change); every
  tool version exists.
- `test_install.py`: the plugin installed from a marketplace and updated.
- `test_litellm.py`: the gateway with Docker: a role's key, its model only,
  the spend, OpenCode through it.
- `test_registry.py`: a project that uses each package released with `local`.
- `test_trackers.py`: the issue flows against a real Redmine in Docker too;
  the fake Redmine now stores `\r\n` as the real one does.
- `test_links.py`: the external links of the documentation.
- `Validate` installs the tools these tests drive, and runs hooks, registry
  script, profiles and project scripts on macOS too.

### Upgrade notes
- The Claude steps now pass both credentials: if you had replaced
  `anthropic_api_key` with `claude_code_oauth_token`, the upgrade shows a
  conflict there; keep both lines.
- With a team registry and Dependabot: uncomment the `registries:` entry of
  `.github/dependabot.yml`, list it in the ecosystem entries, and add the
  Dependabot secret `DEPENDABOT_REGISTRY_TOKEN`.
- Carry your stack's commands to `TOOLS` and `ROLE_TOOLS` in `agents.yml`.
- Weekly security scan: on GitHub nothing to do (`ci.yml` has the schedule;
  run `./scripts/create-labels.sh` for `security-scan`, or the first failure
  creates it), and turn on Dependabot alerts and security updates in the
  repository settings. On GitLab create a weekly pipeline schedule on the
  default branch (Build > Pipeline schedules). In `.github/dependabot.yml` set
  the stack's ecosystem in the new entry (npm by default).
- `/agent` replaces `@claude` for iterating on an agent's pull request, and
  `@claude` no longer changes a task's pull request. Run
  `./scripts/create-labels.sh` for the `runner:` labels (the first run creates
  them anyway). Tasks started before the upgrade get their `runner:` label at
  the next `/agent` or run, from `AGENT_RUNNERS`. In `agents.yml` the model
  of each role is now the `MODEL` line of the `claude` job and the allowed
  commands its `TOOLS` line: carry your edits there. On GitLab the Claude job
  needs `GITLAB_ACCESS_TOKEN` too.
- A project whose profile has no `roles` key gets the `writer` role on upgrade
  (it only acts when asked); list `roles` without it to opt out.
- With a private registry: fill in `ci/registry.env`, add `REGISTRY_TOKEN`
  if the job token is not enough, and to publish create the `release`
  environment with `REGISTRY_PUBLISH_TOKEN`, a required reviewer and protected
  `v*` tags. Set the toolchain of `publish.yml` (or the GitLab `publish` job)
  to your stack's.
- Set the toolchain of the `reference-docs` job in your CI file and check
  `ci/reference.sh` keeps the generators of your stack. An OpenAPI contract
  that does not lint now fails the job.
- `.claude/settings.json` and the role agents changed (hooks): the upgrade
  merges them; if you added hooks to an agent's frontmatter, move them to
  `role-hooks.sh`. The hooks need `jq` wherever the agents run.
- Team tasks: the upgrade takes the coordinator's `team` job (GitLab:
  `claude-team`) out of your files, merging with your edits; if you
  customized the job, the conflict shows it, and the toolchain you added
  belongs in the role job now. It keeps `docs/agents/team-tasks.md` and
  reports it as no longer in the template: delete it, and the `Roles:` line
  of the issue template. Open `agent:team` issues keep working.

## 1.5.0 - 2026-10-28

### Skills
- `design-studio --milestone M0`: designs every feature of a roadmap milestone
  in one session. It drafts the specs from what is already decided, asks one
  round of questions for all of them, plans the breakdowns together and
  approves each spec on its own. Ready specs are committed together on
  `design/<milestone>`.
- `--to-issues` runs a whole flow, each step still with its own plan and yes,
  and stops before dispatch:
  - `setup --to-issues`: setup, project design and foundations, then the
    issues, with any tracker: foundations tasks ready, the other features as
    "Design:" issues;
  - `design-studio <feature> | --milestone M1 --to-issues`: the specs, then
    the issues, then a split of the tasks that still need one.
  Neither waits for the merge of the design or setup merge request: the
  issues are created from its branch, and dispatch waits for the merge.
- `next` suggests `--milestone` when a milestone has several "Design:" issues.

### Template
- `create-issues` no longer leaves "Design:" issues behind. When a feature's
  spec is ready, its "Design:" issue becomes the task (one row in the
  breakdown) or the feature issue, with the tasks created as its sub-issues
  (several rows). The feature issue is not a task: dispatch skips it.
- `dispatch` keeps a task waiting while its spec is not ready on the main
  branch ("spec ... not merged"): the remote's default branch after a fetch,
  or the current commit without a remote.
- Every task issue carries a fingerprint of its spec row. When the row changes
  (a review of the design merge request), `create-issues` and `dispatch`
  rewrite the issue if its task has not started, and list it if it has;
  dispatch keeps a task whose row was removed waiting. No task starts on an
  outdated spec.
- New feature `spec-sync`: create-issues runs by itself when a change to
  `docs/design/` reaches the main branch - `.github/workflows/spec-sync.yml`,
  the `spec-sync` job in `.gitlab/ci/spec-sync.yml`, or the Git hook
  `scripts/git-hooks/spec-sync.sh` in the local scenario.
- Jira has one level of sub-tasks: the tasks of a feature issue, and the parts
  of a sub-task, are Tasks with a "Relates" link to their parent, so a task of
  a feature can still be split into sub-tasks.
- GitLab: the issue a task belongs to (the feature, or the issue it was split
  from) is no longer listed among its children.
- Trackers can edit an issue's title and description (`edit_issue`, all six).
- A breakdown row can depend on a row of another spec: `app-shell#2` in
  "Depends on". `create-issues` creates the other spec's issue first, even
  when the roadmap lists the features the other way round, and links the two
  in the text and natively.
- The design studio procedure (`docs/roles/design-studio.md`) has a
  "Milestone session" section; the spec template documents `<feature>#<n>`.

### Fixes
- `dispatch` in a local project with GitHub or GitLab issues no longer adds
  `agent:<role>` labels that start nothing: without the `ci-agents` feature
  the default starter prints what to run.
- Merge requests of a task with a GitHub or GitLab issue end with
  `Closes #<issue>` (`docs/agents/merge-requests.md`), so the merge closes the
  issue on GitLab too and its dependents can start.

### Documentation
- The manual reviewed by a first-time reader: a glossary at the end of
  chapter 1, terms explained before they are used, "While a task runs"
  (follow, iterate on the merge request, stop, retry, reject) and "Change the
  plan" in chapter 4, when an issue counts as done and who closes it, what a
  local task produces, the GitLab set-up and iteration, what a run costs.
- "The workflow" in "Run the project": the two flows as diagrams, with
  `--to-issues` and a full example; the flows in the local and remote
  scenarios. The HTML manual draws Mermaid diagrams (loaded from a CDN).

### Upgrade notes
- Task issues created before 1.5.0 have no row fingerprint: the first
  `create-issues` or `dispatch` after the upgrade adds it, rewriting each
  open task that has not started from its current row (shown as "update" in
  the dry run). Started tasks are left as they are.
- `spec-sync` is off until you add it to `features` and run the upgrade; in
  the local scenario, link the hook as `docs/manual` chapter 5 says.
- After the upgrade, `/agent-team:design-studio --milestone <code>`
  replaces one session per "Design:" issue, and `create-issues` reuses the
  "Design:" issues of the features you specify from now on.

## 1.4.0 - 2026-10-28

### Fixes
- `create-issues`: a roadmap feature with commas inside parentheses or
  backticks (`` `foundations` (Makefile, compose) ``) was split into several
  broken "Design:" issues. The feature name is now the name in backticks, or
  the text before the parenthesis; the rest goes in the issue body.
- Issue keys with spaces (milestone codes like `M0 Foundations`) were not read
  back, so `create-issues` did not recognize its own issues by key.
- `dispatch`: with no task issues it said "issues without a milestone"; it now
  says "no task issues" and, under "Not tasks yet", counts the open "Design:"
  issues and issues without a role up to the milestone in scope, with the
  command that turns them into tasks. A milestone without tasks is no longer
  skipped silently.

### Skills
- `split-issue` takes several issues (`12 15 18`) or `--milestone M1`: one
  overview, one approval per issue, creation in dependency order.

### Template
- Split plans: `depends_on` accepts `"<issue>:<key>"`, a task of another
  issue's plan. `split-issue.py create` writes it in "Depends on" and as the
  native "blocked by" relation, and refuses while that task does not exist.
  `split.yml` is unchanged.

### Documentation
- Every skill by example in the local and remote scenarios; several-issue
  split and cross-issue dependencies in "Run the project".

### Upgrade notes
- If your roadmap has commas inside parentheses, `create-issues` made broken
  "Design:" issues. After the upgrade, `create-issues` lists them under
  "Created by this script but no longer in the plan": close them, then let it
  create the right ones.

## 1.3.0 - 2026-10-27

### Skills
- New `/agent-team:next`: reads the profile, the design, the specs and the
  tracker, says where the project stands and which command to run next.
  Read-only.
- `design-studio`, `create-issues`, `split-issue` and `dispatch` can now be
  proposed by Claude itself (no more `disable-model-invocation`), so they are
  found from the Claude app or Remote Control, where slash commands cannot be
  browsed. Each shows its plan and asks before changing anything; their
  descriptions say when to use them. `setup` and `upgrade` stay manual.

### Documentation
- Commands tables updated; new "From your phone" section in the local scenario.

### Upgrade notes
- None.

## 1.2.0 - 2026-10-27

### Documentation
- The guide is replaced by a user manual for the plugin, in English, in
  `docs/manual/` (Markdown, one file per chapter) and `docs/manual.html`
  (generated by `scripts/build_manual.py`; CI fails if it is stale). It is
  organized by scenario: local, remote repository, custom orchestrator.
- No PDF and no Italian edition any more.

### Template
- `docs/general/guide.md` is gone, with the `guide` feature of the profile
  (still accepted in old profiles, and ignored). Comments no longer point to
  guide sections.
- `SETUP.md` asks for the scenario (local, remote, custom) instead of the
  architectures A-F; the profiles table follows the scenarios.

### Upgrade notes
- `docs/general/guide.md` shows up as `removed-upstream` and is kept: delete
  it unless you want it (about 65,000 tokens an agent may find by searching).

## 1.1.0 - 2026-10-27

### Template
- Claude Code, OpenCode and Codex on the same roles: `.codex/` (config, the six
  role agents, hooks, command rules), six OpenCode agents with permissions,
  shared skills in `.agents/skills/`. The lead rules moved from `CLAUDE.md` to
  `AGENTS.md` ("Leading a session").
- Hooks are shared by Claude Code and Codex: `.claude/hooks/` moved to
  `scripts/hooks/`; handoff notes moved from `.claude/handoff/` to `.handoff/`;
  the security scope from `.claude/security-scope` to `docs/roles/security-scope.txt`.
- Agents in CI per harness: `agents.yml` has Claude Code, OpenCode and Codex
  jobs, routed per role by `AGENT_RUNNERS` (replaces `OPENCODE_ROLES`); Codex
  works offline and a second job opens the PR. GitLab: `codex` and `opencode`
  jobs and `ci/agent-mr.sh` (not yet run on a real runner).
- Project profile in `.agent-team/config.json` (harnesses, CI, tracker, roles,
  features) and `scripts/agent-team.py prune`: setup removes what the project
  does not use, files and sections.

### Plugin
- `template_sync.py` renders the template for the profile: install only what
  the profile uses, and on upgrade remove unchanged files that left the profile
  (`prune`) and bring back what re-enters it.
- `setup` asks the profile before installing; `upgrade` proposes a profile for
  older projects and changes it on request.
- The skills work from Codex and OpenCode too (`$AGENT_TEAM_HOME`).

### Upgrade notes
- Before the first upgrade, let `/agent-team:upgrade` write your profile:
  without one, the upgrade would add every harness, CI platform and tracker.
- Hooks, handoff notes and the security scope moved (see above): the upgrade
  updates `.claude/settings.json` and the agents; delete the old
  `.claude/hooks/` folder and move your `.claude/security-scope` hosts to
  `docs/roles/security-scope.txt` (it is yours: the upgrade does not copy it).
- GitHub: replace the `OPENCODE_ROLES` variable with `AGENT_RUNNERS`, for
  example `{"agent:frontend":"opencode"}`, and set `OPENCODE_MODEL`.
- With Codex: the `OPENAI_API_KEY` secret, optionally `CODEX_MODEL` and
  `AGENT_PR_TOKEN`; trust the project in Codex and approve its hooks (`/hooks`).

## 1.0.0 - 2026-10-26

First release as a plugin. Projects created from earlier copies of the template
have no `.agent-team/` folder: the first `/agent-team:upgrade` compares the
files that differ with you and records them, after that upgrades are automatic.

### Template
- Issue split: `agent:split` label and `split.yml` (GitHub), `claude-split` and
  `split-create` jobs (GitLab), `scripts/split-issue.py`; proposal first,
  creation only after `@claude ok`.
- Native milestones: `create-issues.py` creates one milestone per roadmap row
  and puts the task issues in it; `--migrate` moves projects off the old
  "M0 · ..." parent issues.
- Static analysis in CI: type check step, `static-analysis` job (semgrep, only
  the findings a PR introduces fail it), `workflow-lint.yml` (actionlint).
- Playwright UI tests: `ui` job, `ui-report` artifact with screenshots per
  viewport.
- Review on request (`ai-review`) runs two jobs: `standards` and `spec`.
- Design studio interviews in rounds with recommended answers; specs have a
  `## Test seams` section; expand-contract for breaking contract changes; MR
  descriptions with Evidence and Merge danger.
- Any issue tracker: `scripts/agentteam/` puts creation, split and dispatch
  behind one interface, with adapters for GitHub, GitLab, local Markdown files
  (`docs/tasks/`), Jira, Linear and Redmine. Starting a task is a separate
  *starter*: label, GitLab pipeline, a configured command (an orchestrator,
  the custom scenario) or a printed instruction. Configuration in
  `.agent-team/config.json`, check with `scripts/tracker.py check`; see
  `docs/general/trackers.md`. Jira, Linear and Redmine are tested against
  simulated APIs: run the check on your instance first.
- Ready tasks: `scripts/dispatch.py` starts the task issues with no open
  dependency, one per role and three in total by default; optional
  `dispatch.yml` does it at every merge; `hold` label to keep a task back.
- Context: sessions compact at 200K tokens (`autoCompactWindow`, and
  `CLAUDE_CODE_AUTO_COMPACT_WINDOW` in CI) instead of near the 1M window;
  "Compact instructions" in `CLAUDE.md`; `/handoff` skill and a SessionStart
  hook that points a new session to the latest note.
- Agents start also on issues created by `github-actions[bot]` (the split).
- `AGENTS.md` keeps what every task needs and points to `docs/agents/` for the
  rest.
- Agent workflows: actions pinned to a commit, issue text read with `gh` and
  never placed in the prompt, author filter, foreground subagents in CI.

### Plugin
- Skills: `setup`, `design-studio`, `create-issues`, `split-issue`, `dispatch`, `upgrade`.
- `scripts/template_sync.py`: install and three-way upgrade of the template.

### Upgrade notes
- GitHub: create the `agent:split` label
  (`gh label create "agent:split" --color 5319e7`) or rerun `scripts/create-labels.sh`.
- GitHub: add `actionlint`, `static-analysis` and `ui` to the required checks
  of `main`.
- GitLab: add the masked variable `GITLAB_ACCESS_TOKEN` (project token, `api`
  scope) for the split jobs.
- If your issues use the old "M0 · ..." parent issues:
  `python3 scripts/create-issues.py --migrate --dry-run`, then without
  `--dry-run`, then close the old parent issues it lists.
- GitHub, optional: to start ready tasks at every merge, set the variable
  `AGENT_AUTODISPATCH=true` and the secret `AGENT_DISPATCH_TOKEN`
  (fine-grained token, Issues read and write); create the `hold` label.
- Add a `## Test seams` section to the specs you already wrote.
- Rerun `scripts/install-skills.sh` (adds `retro` and `writing-for-agents`).
- Workflows using the subscription: keep `claude_code_oauth_token` in the new
  `split.yml` and `claude-review.yml` jobs.
