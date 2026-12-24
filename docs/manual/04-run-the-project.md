# 4. Run the project

<!-- nav -->
[← 3. Set up a project](03-set-up-a-project.md) · [Manual index](README.md) · [5. Scenario: local →](05-scenario-local.md)
<!-- /nav -->

This chapter is the same in every scenario: how you design, plan, start,
review and keep the team aligned. The scenario chapters only add how agents
run and how a task starts.

## The workflow

A project goes through two flows. The first runs once, at the start. The
second runs for every feature or milestone, as many times as the roadmap needs.
In the diagrams, solid arrows are steps the command does; dashed arrows,
"by hand", are yours.

**1. Start: setup, project design, issues.**

```mermaid
flowchart TD
  S["/agent-team:setup"] --> P["design studio<br/>project.md: goal, roadmap, milestones<br/>foundations.md: the skeleton"]
  P --> C["create-issues"]
  C --> F["M0: foundations tasks<br/>ready to start"]
  C --> G["M1 ... Mn: one Design: issue<br/>per feature"]
  F -.->|by hand| D["/agent-team:dispatch"]
```

**2. Every feature or milestone: design, issues, split, dispatch.**

```mermaid
flowchart TD
  A["/agent-team:design-studio --milestone M1"] --> M["specs ready on design/m1"]
  M --> C["create-issues:<br/>Design: issues become features and tasks"]
  C --> Q{"a task still too big?"}
  Q -->|yes| X["split-issue"]
  Q -->|no| E["the flow stops here"]
  X --> E
  E -.->|by hand| R["merge design/m1"]
  R -.->|by hand| D["/agent-team:dispatch"]
```

Each step is also a command of its own, and each one shows its plan and waits
for your yes. To run a whole flow in one go, add `--to-issues`:

```text
/agent-team:setup --to-issues                          flow 1, up to the issues
/agent-team:design-studio --milestone M1 --to-issues   flow 2, up to the split
/agent-team:design-studio audit-log --to-issues        flow 2 for one feature
```

Both stop before dispatch: starting agents costs tokens or quota
([10. What a run costs](10-reference.md#what-a-run-costs)), so you start them
yourself. The split step is proposed by the agent only for a task that still
spans several roles or is too big for one merge request, and you approve it
per issue. They do not wait for the merge of the design (or setup)
merge request: the issues are created from its branch, and dispatch keeps a
task waiting, with "spec ... not merged", until its spec is ready on the main
branch, where the agents read it.

**Issues can also appear without `--to-issues`.** With the `spec-sync` feature
the merge of the design pull request is enough: the sync creates the issues of
the new rows by itself, without asking ([When a spec
changes](#when-a-spec-changes-after-its-issues-exist)). They are the rows of the
spec's task breakdown, one per role (`Feature · 1/4 · backend: ...`): the
designer wrote that division, it is not a split. Nobody has started: the issues
have no `agent:<role>` label until you add it or run dispatch. `--to-issues`
only brings the issues forward, to before the merge. If you do not want issues
created on merge, leave `spec-sync` out of the profile and use `create-issues`.

### Example: milestone M1, from Design: issues to running tasks

Milestone M1 (named "Studio") has two "Design:" issues, #82 `projects` and
#83 `providers-and-models`:

```text
> /agent-team:design-studio --milestone M1 --to-issues
  Scope: projects, providers-and-models (no spec yet). Go on?
> yes
  (drafts both specs from project.md, then one round of questions)
  Q1 - projects: clone over HTTPS with a GitHub App token? Recommended: yes
  Q2 - providers-and-models: Anthropic API first, others later? Recommended: yes
  ...
> 1 yes, 2 yes, 3: option B
  ...
> ok projects; ok providers-and-models
  Committed on design/m1, merge request opened.
  create-issues (dry run):
    rename  #82  Design: projects (M1 Studio)  ->  Projects (M1 Studio)
    create        Projects · 1/3 · backend: Repository model and API   (sub-issue of #82)
    create        Projects · 2/3 · frontend: Projects page              (sub-issue of #82)
    create        Projects · 3/3 · devops: GitHub App secrets in CI     (sub-issue of #82)
    rename  #83  Design: providers-and-models (M1 Studio)  ->  Providers and models · 1/1 · backend: Provider settings
> yes
  Split: none of the new tasks needs it.
  No dependencies: #103 backend, #105 devops, #83 backend.
  Merge the design merge request, then /agent-team:dispatch.
> /agent-team:dispatch                (before the merge)
  Waiting: #103, #105, #83 - spec docs/design/projects.md not merged into origin/main yet ...
  (you merge the merge request)
> /agent-team:dispatch
  Would start (2): #103 backend, #105 devops
  Waiting: #104 (needs #103), #83 (a backend task is already running)
```

## Design

Large decisions are made in a design studio session between you and the
designer, never in the middle of a task:

```text
/agent-team:design-studio login        (Claude Code, with the plugin)
/design-studio login                   (Claude Code or OpenCode, in the project)
use the design-studio skill for login  (Codex)
```

The three run the same procedure, `docs/roles/design-studio.md` in your
project. `/agent-team:design-studio` is the plugin's command: use it when you
have the plugin, since only it has `--to-issues`. `/design-studio` is the
project's own copy, there for people who work without the plugin.

The designer asks in rounds of at most five numbered questions, each with a
recommended answer, so you can reply in one line ("1 yes, 2 yes, 3: option B").
Facts it can find in the repository, it looks up instead of asking. The rounds
go from goal and user flows to screens, data and API, **test seams** (the
interfaces the tests go through), the **task breakdown** and a readiness check.

The result is a spec, `docs/design/<feature>.md`, written as the session goes,
so you can stop and resume. The designer sets `ready: yes` in its first lines
only when no question is left open and you agree. Its task breakdown lists one
row per task: role, what, dependencies. The first session of a project writes
`docs/design/project.md`, whose roadmap lists the milestones (`M0`, `M1`...)
and the features in each.

When the spec is ready, the designer commits it on a branch `design/<feature>`
and, if the repository has a remote, opens a merge request `design: <feature>`
for you to review and merge. Without a remote, merge the branch yourself. To
change the spec after your review, run the studio again on that feature: the
session edits the spec as the designer, shows you the diff, and pushes to the
same branch after your yes.

### Reuse

Before planning a part, the designer checks what already exists: the
project's own code, the team's libraries in `docs/general/libraries.md`
(filled by the setup from the links you give: what each does, the registry
or Git tag it comes from, the version, where its documentation is) and, for
generic parts, trusted third-party libraries. It proposes the choice as a
question; your answer goes in the spec's `## Reuse` section, and the
readiness checklist does not pass without it.

The agents follow the same order during a task (`docs/agents/dependencies.md`):

1. what the project already has;
2. a team library, never changed from this repository: if it lacks
   something, the agent proposes an issue for the library's repository and
   the task waits for its release;
3. a third-party library that passes the checklist: the package exists under
   that exact name (agents can invent plausible names, and some are
   registered to catch that mistake), allowed license, maintained, no known
   high vulnerability, few transitive dependencies, pinned in the lockfile;
4. code written here, when nothing fits or the need is a few lines.

**Registry and secrets.** The team's libraries come from a package registry,
reached through one script, `ci/registry.sh` (settings in `ci/registry.env`:
the package manager, the registry's URL). No token is ever committed: the
script takes it from the environment and writes it into the package manager's
user-level configuration, which on a CI runner disappears with the job.

| | Read (install) | Publish (this project is a package) |
|---|---|---|
| When | every CI job that installs dependencies, and the agent jobs | on a `v*` tag you push, in the `release` environment |
| GitHub Packages, GitLab registry | the job token (`GITHUB_TOKEN`, `CI_JOB_TOKEN`): no secret | the job token: no secret |
| Another registry | `REGISTRY_TOKEN`, read-only, repository secret or masked variable | `REGISTRY_PUBLISH_TOKEN`, only in the `release` environment, with a required reviewer and only for `v*` tags |
| On your computer | your own token: `export REGISTRY_TOKEN=...`, then `./ci/registry.sh login` | push the tag; without a registry, `./ci/registry.sh local` |

Agents never publish and never push tags: the commands are blocked by the
hooks and permission rules of every tool, and the publish token exists only in
the `release` environment, which no agent job uses.

**Publishing a package.** When the project is itself a package, setup sets
`PUBLISH_PACKAGE=yes` and makes sure there is a step that uploads it, whatever
the stack. `ci/registry.sh` has three actions: `login`, `publish` (the release
job installs, tests and uploads) and `local` (it installs the package in this
machine's local repository, for the local scenario or when there is no
registry). When the package is in a folder of the repository (a monorepo:
`libs/money`), set `PACKAGE_DIR=libs/money` in `ci/registry.env`: the three
actions run from that folder, and a relative `LOCAL_REPOSITORY` is read from the
repository root. The release job's own steps (install, test) are yours to point
at the same folder. A package kept as a workspace of the same monorepo (npm,
Gradle, Go workspaces) is used by the other packages of the repository from
the workspace, never from the registry: the registry serves the team's other
projects, and Dependabot proposes the new versions only to them. Dependabot
reaches a private registry through the `registries:` entry of
`.github/dependabot.yml` and the Dependabot secret `DEPENDABOT_REGISTRY_TOKEN`. For npm, a root
`.npmrc` names the scope's registry (no token). Dependabot waits 3 days after a
release before it proposes the new version (its default cooldown, even without
`cooldown:` in the file; security updates do not wait): a library released on
Monday reaches its consumers with the first Dependabot run from Thursday on.
The cooldown is there against a compromised external package, and the team's
own library does not need it: the consumer's entry excludes the scope with
`cooldown: {default-days: 3, exclude: ["@scope/*"]}`. In the Dependabot log a
405 from GitHub Packages on `GET /@scope%2fname/<version>` is normal: it
happens in the runs that open the pull request too.

| Stack | `REGISTRY_KIND` | `publish` | `local` |
|---|---|---|---|
| Node | `npm` | `npm publish` | `npm pack` into `LOCAL_REPOSITORY` (`~/.local/share/packages`) |
| Python | `pypi` | `python -m build`, `twine upload` | the wheel into `LOCAL_REPOSITORY` (`pip install --find-links`) |
| Java, Maven | `maven` | `mvn deploy` | `mvn install` (`~/.m2`) |
| Java/Kotlin, Gradle | `gradle` | `gradle publish` | `gradle publishToMavenLocal` |
| C/C++, Conan 2 | `conan` | `conan create`, `conan upload` | `conan create` (Conan's cache) |
| anything else | `custom` | `PUBLISH_COMMAND` | `LOCAL_COMMAND` |

Conan needs a registry that serves it (Artifactory, Nexus, GitLab's package
registry): GitHub Packages does not. With `custom`, setup writes the commands
of your tool (cargo, Go, NuGet, Helm...) in `ci/registry.env`, adds its
publish command to the blocked ones and its credential file to the files the
agents cannot read. Without a registry, `./ci/registry.sh publish` stops and
points you to `local`.

A new runtime dependency the spec did not plan needs your yes; every merge
request lists its dependency changes under **Dependencies**, and the CI checks
licenses and vulnerabilities anyway. When the optimizer finds the same logic
in several places, it does not merge it: it proposes an issue (where, what
the shared version would be, the risk), created only on your yes.

### Several services in one repository

In a monorepo (`services/orders/`, `services/billing/`...) the setup lists
the services in `AGENTS.md` (folder and contract of each) and makes the role
boundaries per service. Each row of a breakdown touches one service, named
at the start of its task:

```text
| 1 | backend  | [orders] Add the refund endpoint      | —  | - |
| 2 | backend  | [billing] Issue the credit note       | 1  | - |
| 3 | frontend | [web] Refund button on the order page | 1  | - |
```

Dispatch then runs one task per role **and per service**: rows 1 and 2 can
run at the same time, since they touch different folders; a backend task
without a service waits until no other backend task runs. A change to the
contract of a service that another service calls is an alignment change: the
callers are the affected roles. The CI builds and tests only the services a
merge request changes (path filters or the monorepo tool), and scans the
whole repository. With npm workspaces, the root scripts run each workspace's
script through `ci/npm-workspaces.sh`, which succeeds while no workspace
exists yet, so the first task's merge request can pass the CI.

### A whole milestone at once

The project session writes only `project.md`: the goal, the decisions and a
roadmap of features. Every feature still needs its own spec, and until it has
one `create-issues` makes a `Design: <feature>` issue for it, which dispatch
never starts. To design all the features of a milestone in one session:

```text
/agent-team:design-studio --milestone M0
```

- It lists the features of M0 without a ready spec and asks for a yes.
- Before asking anything, it drafts every spec from what is already decided:
  the roadmap, `project.md`, earlier specs, the code. It asks only about what
  is left open.
- Each round covers all the features, with no limit on the questions, prefixed by
  feature ("Q3 - auth-and-users: session length"). A decision that concerns
  several features is asked once. Before a spec is ready, it lists the
  brief's requests for the feature and the part of the spec that covers each.
- The breakdowns are planned together: the API contract or a shared
  component is a row of one spec only, and a row that needs a row of another
  spec says `app-shell#2` in "Depends on". `create-issues` creates that issue
  first and links the two.
- You approve each spec on its own ("ok app-shell; auth-and-users: two
  roles"). The ready specs are committed together on `design/m0`.

Then `/agent-team:create-issues` turns the "Design:" issues of M0 into
features and tasks ([Issues](#issues)), and `/agent-team:dispatch` starts
them once the specs are merged. With `--to-issues` the design studio runs
those steps itself, up to dispatch ([The workflow](#the-workflow)).

### Specs and hand-written issues

Agents implement only what a ready spec covers. A task whose spec is missing,
not ready, or silent on what it is asked to do stops: it writes what is
missing in the issue (in CI) or tells the main session (locally), and invents
nothing. This does not mean every issue comes from `create-issues`: a bug fix
or a small change to a feature that already has a spec is covered by it, and
a hand-written issue that names the spec is a fine task. New behavior needs a
design first.

Run the design studio again to revise a spec: past decisions are kept, and
rows that already have an issue are not rewritten; new work becomes new rows.

## Issues

With a tracker, the roadmap and the ready specs become issues. Without one
(`"tracker": "none"`) there are no issues: the rows of the task breakdown are
the tasks, and you ask the main session for them ("implement task 2 of
docs/design/login.md").

```text
/agent-team:create-issues       or      python3 scripts/create-issues.py --dry-run
                                         python3 scripts/create-issues.py
```

- one **milestone** per roadmap milestone (a version in Jira and Redmine, a
  project milestone in Linear);
- in it, one **issue per row** of every ready spec's breakdown, with the
  role, the spec, the acceptance criteria and the dependencies;
- one **`Design: <feature>`** issue for every feature that has no spec yet.

When a feature that has a "Design:" issue gets its ready spec, that issue is
not left behind:

```mermaid
flowchart TD
  D["issue 82<br/>Design: projects (M1 Studio)"] -->|spec with one row| T["issue 82<br/>Projects · 1/1 · backend: ..."]
  D -->|spec with several rows| F["issue 82<br/>Projects (M1 Studio)"]
  F --> T1["sub-issue<br/>1/3 backend"]
  F --> T2["sub-issue<br/>2/3 frontend"]
  F --> T3["sub-issue<br/>3/3 devops"]
```

- one row: the issue is renamed and rewritten as that task, ready to start;
- several rows: it becomes the feature issue, and the tasks are created as its
  sub-issues (GitLab: linked issues; Jira: Tasks with a "Relates" link, so that
  each can still be split into sub-tasks). The feature issue is
  not a task: dispatch never starts it.

A task that is still too big for one merge request is split afterwards
([Split](#split)).

`create-issues` shows the plan first and creates only on your yes. It adds no
labels, so nothing starts on its own. Running it again creates only what is
missing, so run it after every design session. With `--team`, each ready
spec becomes one [team task](#team-tasks) instead of one issue per row. A
spec that already has per-row issues is skipped: `--team` is for specs with no
issues yet.

### When a spec changes after its issues exist

Issues can be created before the design merge request is merged
([The workflow](#the-workflow)), so the spec can still change: a reviewer asks
to merge two tasks, drops the devops row, fixes a dependency, or you reread it
and correct a row. Every task issue carries a fingerprint of its row
(`spec-row: ...`, in a hidden marker), so the change is never missed:

| The row... | Task not started yet | Task already started |
|---|---|---|
| changed | the issue is rewritten from the row: title, text, dependencies | left alone and listed: check the work against the spec, or stop it |
| removed | the task waits, and the issue is listed to close (never closed for you) | listed |
| added | a new issue | - |

Who applies it:

- **dispatch, always.** Before starting anything it compares each task with
  its row on the main branch. A changed row rewrites the issue first ("Would
  update", applied with your yes), then the task is judged on its new
  dependencies; a removed row keeps it waiting. So no task ever starts on an
  outdated spec, with any tracker and in any scenario.
- **create-issues**, whenever you run it: new rows, and the same rewrites.
- **The `spec-sync` feature**, if you want it automatic: create-issues runs by
  itself, without asking, every time a change to `docs/design/` reaches the
  main branch, so the merge of a design pull request is enough to get the
  issues of its new rows, with or without `--to-issues`. It only creates and
  rewrites issues of tasks not started; it never closes or starts one, and the
  issues it creates have no `agent:<role>` label.

```mermaid
flowchart TD
  R["review changes the spec"] --> M["merge into main"]
  M -->|spec-sync| C["create-issues:<br/>new rows, rewrites"]
  M --> D["/agent-team:dispatch"]
  C --> D
  D -->|row changed, not started| U["rewrite, then start"]
  D -->|row removed| W["wait: close it"]
```

| Where | spec-sync runs as |
|---|---|
| GitHub | `.github/workflows/spec-sync.yml`, on every push to the default branch that touches `docs/design/` |
| GitLab | the `spec-sync` job in `.gitlab/ci/spec-sync.yml` (included by `.gitlab-ci.yml`), same rule; needs `GITLAB_ACCESS_TOKEN` ([6. GitLab](06-scenario-remote.md#gitlab)) |
| Local | `scripts/git-hooks/spec-sync.sh`, linked as the Git hooks `post-merge` and `post-commit` ([5. Scenario: local](05-scenario-local.md#keep-the-issues-in-line-with-the-specs)) |
| Custom | your orchestrator runs `python3 scripts/create-issues.py` after it merges a change to `docs/design/` |

With Jira, Linear or Redmine the CI job needs the tracker's credentials, the
same as dispatch. Rows keep their numbers: add new tasks as new rows at the
end; renumbering rows makes every following issue "changed".

Supported trackers: GitHub, GitLab, Jira, Linear, Redmine, and plain Markdown
files in `docs/tasks/` (`"tracker": "local"`). A local issue is one file per
issue, which you can also write or edit by hand:

```text
---
id: 14
title: "Login · 1/2 · backend: Auth endpoint"
state: "open"
milestone: "M1 · Login"
labels: []
parent: null
depends: []
---
## Spec
docs/design/login.md - section: Task breakdown, row 1
...
```

That is `docs/tasks/014-login-1-2-backend-auth-endpoint.md`. The values are
JSON. `state` is `"open"`, `"done"` (completed) or `"dropped"` (not planned):
to close the issue, set it to `"done"`. `labels` gets `"agent:<role>"` when
the task starts, and `"hold"` keeps it waiting; `depends` lists the issue
numbers it waits for; `parent` is the issue it is part of. Check the connection to
any tracker before the first run:

```bash
python3 scripts/tracker.py check     # which tracker, authenticated, readable; writes nothing
python3 scripts/tracker.py list      # open issues: role, milestone, dependencies, started or not
```

Credentials come from environment variables, never from files:
`JIRA_EMAIL` and `JIRA_API_TOKEN` (or `JIRA_PAT`), `LINEAR_API_KEY`,
`REDMINE_API_KEY`; `gh` or `glab` must be logged in for GitHub and GitLab.

## Split

An issue written by hand ("orders: filter by date") often needs several
roles. Splitting turns it into one task issue per role, as sub-issues in the
same milestone:

```text
/agent-team:split-issue 42
```

The agent reads the issue, the spec and the existing sub-issues, and proposes
a plan: a table of tasks with role, dependencies, acceptance criteria and the
folders each one touches. You change it in the conversation until it is right.
Only after your yes, the plan is posted on the issue and a script creates
exactly those issues: the model does not create anything itself. Running it
again creates nothing new.

### Several issues at once

Give several numbers, or a milestone (its open issues that have no sub-issues,
are not "Design:" issues and were not made by `create-issues`):

```text
/agent-team:split-issue 12 15 18
/agent-team:split-issue --milestone M1
```

The agent reads all of them first, with the specs and the existing sub-issues,
so the plans fit: no work twice, and the API contract is planned once. It
shows one overview: a table per issue (role, task, depends on), the
dependencies between issues, then numbered questions with a recommended
answer. You approve per issue, in one line:

```text
ok 12, 15; 18: merge the two frontend tasks
skip 21
```

Only what you asked is revised, and the overview is shown again until each
issue is approved or skipped. Then the issues are created in dependency order,
each one with its own proposal comment and its own `create`.

Behind the table you approve there is a plan in JSON, which the agent writes
and checks with `scripts/split-issue.py`; you do not need to edit it, and it
is posted on the issue with the proposal ("Plan data"), so the decision stays
on record. Each task in it has a short `key` (`api`, `ui`), its name inside
the plan. A task can wait for a task of another issue: `"depends_on": ["12:api"]`
means the task `api` of the plan of issue 12. It is written in "Depends on"
and as the tracker's native "blocked by" relation. If that task does not exist
yet, `create` refuses and creates nothing: split issue 12 first. A task can
also wait for an issue that exists already, with no plan (the skeleton, a task
you wrote by hand): `"depends_on": ["#12"]` (`"PROJ-12"` on Jira and Linear),
written the same way. When the
split runs in CI (the `agent:split` label on GitHub, a pipeline on GitLab),
each issue is still proposed and approved on its own.

In the remote scenario you can also split from the issue itself
([6. Scenario: remote](06-scenario-remote.md#split-from-the-issue)).

## Start

A task can start when every task it depends on is **done**: its issue closed
as completed. On GitHub and GitLab that happens when you merge its merge
request, which ends with `Closes #<issue>`. On Jira, Linear, Redmine and local
files you close the issue yourself after the merge (or your tracker's own Git
integration, or your orchestrator, does it). An issue closed as "not planned"
or "won't do" is not done: what depends on it keeps waiting.

You can start tasks one by one, or let dispatch pick the ready ones:

```text
/agent-team:dispatch        or      python3 scripts/dispatch.py           (the plan)
                                     python3 scripts/dispatch.py --apply   (start it)
```

Dispatch takes the first milestone that has open task issues, counts what is
running, and starts the tasks whose dependencies are all closed as completed:
by default one per role and three in total (`--per-role`, `--max`). It never
starts optimizer or security, "Design:" issues, or issues on hold (the `hold`
label; on Redmine, the status set as `hold_status`). Requests without a spec
and the on-demand roles take no slot: the plan lists them apart, to be closed
once you have read their comment.

A task the agent stopped on without a pull request (no spec, a question,
another role's work, a failed run) takes no slot either. The agent job puts
the issue on `hold` and says so in a comment, keeping its `agent:<role>`
label (`ci/agent-stopped.sh`); the plan lists it as "Stopped by the agent".
Fix the cause, then send `/agent <what changed>` on the issue (on GitLab, run
the pipeline again with the same `TASK_ID`): the same agent resumes it and
`hold` goes away. Close the issue if the task is no longer needed.

A task whose spec is not ready on the main branch yet waits with "spec ...
not merged": the remote's default branch, fetched first, or the current commit
in a repository without a remote. So issues can be created from a design
branch before its merge request is merged, and nothing starts too early. A
task whose row changed since its issue was written is rewritten first
("Would update"), one whose row was removed waits
([When a spec changes](#when-a-spec-changes-after-its-issues-exist)).

"Design:" issues and issues without a role are not tasks yet. Under "Not tasks
yet" the plan lists how many are open in that milestone and the earlier ones,
with the command that turns them into tasks (`design-studio` then
`create-issues`, or `split-issue`). Dispatch never goes past a milestone that
still has "Design:" issues: if M0 has one while M2 has tasks, the plan stops at
M0 and starts nothing, until you design it or close the obsolete "Design:"
issue. `--milestone M2` starts M2 anyway.

A feature or split issue whose sub-issues are all closed is listed under
"Every sub-issue closed"; `--apply` closes it on GitHub (on the other trackers,
close it yourself).

What "start" means depends on the scenario: a label that starts a CI job, a
GitLab pipeline, a command of your orchestrator, or a printed instruction for
a local session. That is the *starter* ([10. Reference](10-reference.md#starters)).
Either way the task is marked as started (the `agent:<role>` label), so
dispatch does not start it twice.

## While a task runs

| You want to | Local | GitHub | GitLab |
|---|---|---|---|
| follow it | watch the session | the plan the agent comments on the issue, then the Actions run | the job log |
| correct it while it works | tell the session | not possible: the run is unattended; let it finish, then iterate on the merge request | same as GitHub |
| iterate on its merge request | the role's agent on the task's branch (`claude --agent <role>`, `opencode --agent <role>`), not the lead session | a comment that starts with `/agent <what to change>` on the pull request, on a line of its diff or on the issue: the agent that opened it changes that branch | run the agent pipeline again on the merge request's branch, with `AI_FLOW_INPUT` saying what to change and the same `TASK_ID` |
| fix a red CI or an outdated branch | as for iterating, or `/agent-team:ci-watch start` ([below](#red-ci-on-the-open-requests)) | `/agent fix the failing checks` or `/agent update the branch from main`, or GitHub's "Update branch" button | as for iterating |
| stop it | interrupt the session (Esc in Claude Code) | cancel the run in the Actions tab | cancel the job |
| retry it | ask again | remove the `agent:<role>` label and add it again | run the pipeline again |
| reject the work | discard the branch | close the pull request without merging; the issue stays open | close the merge request |

The agent that starts a task is the only one that works on it until the merge:
the same role, with its folders, skills and hooks, the same tool and the same
model. Another agent would not have the role's boundaries.
- **The owner** is the issue's `agent:<role>` label and its `runner:<tool>`
  label, which the first run adds (`ci/agent-owner.sh`). Changing
  `AGENT_RUNNERS` later does not move a task that has started; to move it,
  remove the `runner:` label and start the task again.
- **`/agent`** must open the comment. A pull request reaches its owner through
  the issue it closes (`Closes #12`) or, without that line, through the issue
  number that starts its branch name (`frontend/12-...`). A pull request with
  neither, or from a fork, has no owner, and the reply says so. Each `/agent`
  comment is one more run of the owner's job, with its limits.
- **A run that fails** before its pull request or its answer comments the link
  to the run and how to start it again.
- **`@claude`** is for what no agent owns: your pull requests, Dependabot's,
  an issue without an `agent:` label (20 minutes at most). On a task, it only
  answers to use `/agent`.
- Plain review comments and "request changes" start nothing.

In the custom scenario these actions are your orchestrator's.

### Red CI on the open requests

`/agent-team:ci-watch start [minutes]` starts a watch in the background that
fixes the CI of every open pull or merge request, yours and the agents'; it
runs until `/agent-team:ci-watch stop` or a restart of the computer, also
after the session ends. `/agent-team:ci-watch status` shows what it did.

- **While it waits it spends no tokens.** It is a script without a model
  (`scripts/ci-watch.py`): every 10 minutes (`ci_watch.every`) it asks `gh`
  or `glab` for the open requests and their CI.
- **When a CI has failed**, and every job has finished, it checks the branch
  out in a temporary worktree and starts one agent without a session
  (`claude -p`, `codex exec`, `opencode run`), with the end of the failed
  logs. The owner of the task fixes it: the role and the tool of the issue
  the request closes (`agent:<role>`, `runner:<tool>`), otherwise the first
  harness of the profile with no role. The agent commits, it cannot push:
  the script pushes to the same branch, never with `--force`.
- **A fix in the CI files.** Only devops owns `.github/workflows/`,
  `.gitlab/ci/` and `ci/`: another role cannot write there. When the fix is
  there, the role changes nothing and says so, and a second run without a
  role (the lead, which has no folder limits) makes it, with the role's notes
  and the rule never to weaken a check. A fix that touches CI files gets a
  comment that lists them, for the review. On GitHub, pushing a change to
  `.github/workflows/` over HTTPS needs a token with the `workflow` scope
  (`gh auth refresh -s workflow`), or push over SSH: a refused push is
  explained in a comment.
- **Limits.** One fix at a time; a failing commit is tried once; after two
  fixes of its own that still fail (`ci_watch.max_attempts`) it leaves the
  request to a person, with a comment, until someone else pushes. When the
  agent finds nothing to change (a missing secret, a runner problem) it says
  why in a comment. Requests from forks are skipped.
- **Workflow files.** In GitHub Actions an agent cannot push a change to
  `.github/workflows/` and proposes a patch instead (`docs/agents/ci.md`).
  The watch runs on your computer and pushes with your credentials, so its
  agent is told to commit the change; if it still answers with a
  ```` ```diff ```` patch, the script applies it, commits and pushes it.
- **The agent's commands** in Claude Code are the stack's commands of `TOOLS`
  in `agents.yml` (or `--allowedTools` of the GitLab `claude` job), read at
  every run, plus `CLAUDE_TOOLS` in `scripts/ci-watch.py` for what only these
  fixes need; never `git push`, `gh` or `glab`. `ci_watch.command` replaces
  the whole command, for another tool.
- **Again.** A failing commit is tried once. To try it again, for example
  after an upgrade of the watch: `python3 scripts/ci-watch.py retry '#14'`.

### When another agent has to fix it

An agent tells you, in its pull request, that the problem is for another role.
`/agent` always reaches the owner, so asking the owner to "let the frontend do
it" changes nothing. Three ways, from the cleanest:

- **Another task for the other role** (usually right). The problem is a
  consequence on another role's code. The agent flags it with an
  `alignment-needed` label and an entry in `docs/alignment/`
  ([Alignment](#alignment)). After the merge, open an issue for that role and
  start it with its `agent:<role>` label (the steps are in
  [In CI and with an orchestrator](#in-ci-and-with-an-orchestrator)). With no spec, use the **Request to an
  agent** template ([Requests without a spec](#requests-without-a-spec)) and put
  the pull request's link in it. When the agent opened that issue itself, it
  starts once you add the label. Each role keeps its own branch, folders and
  review.
- **Hand the pull request to another role.** The owner is read from the issue
  the pull request closes: on that issue, remove `agent:<old role>` and add
  `agent:<new role>` (two `agent:` labels make `/agent` refuse), remove
  `runner:<tool>` too if the new agent should use another tool, then comment
  `/agent <what to do>` on the pull request. The new role works on the same
  branch, within its own folders and hooks, so it cannot fix what lies in a
  third role's folders.
- **One agent for every role the task touches.** Hand it to `agent:team` the
  same way: one session with the rules of each role, no subagents. For a small
  pull request whose roles are tightly coupled; prefer separate tasks
  otherwise.

On GitLab the owner is read from `TASK_ID`: change the labels of that issue the
same way and run the pipeline again on the merge request's branch with
`AI_FLOW_ROLE` set to the new role if needed.

After a rejected run, the issue is still marked as started: remove
`agent:<role>` before starting it again or letting dispatch pick it up. A run
that stopped without a pull request leaves the issue on `hold`: resume it with
`/agent` on the issue (above).

## Change the plan

- **Pause a task**: add `hold`; dispatch skips it until you remove it.
- **Drop a task**: close its issue as not planned. Tasks that depend on it
  keep waiting, so drop or rework them too.
- **Change what a task does**: change its row in the spec (a design studio
  revision); its issue is rewritten if it has not started
  ([When a spec changes](#when-a-spec-changes-after-its-issues-exist)).
- **Do something first**: dispatch follows issue order and dependencies;
  start the task you want by hand (its label, or by asking the session), or
  add a dependency in the spec.

## Review and merge

Every merge request describes itself in the same sections:

- **Summary**: what changed and why.
- **Evidence**: before and after; screenshots for UI changes.
- **Merge danger**: can it simply be reverted, or does it migrate data or
  break a client; who feels it.
- **Not done**: what the agent decided not to do.
- **Reviewer checks**: what to look at.
- **Alignment impact**: the alignment entry, or "none".
- **Dependencies**: added, removed or upgraded, or "none".

On GitHub, after a task the agent job checks its pull request against these
sections and the `Closes #n` line, and comments the missing ones.

An agent in CI does not wait for the checks of its pull request: a red check
comes back to it with `/agent fix the failing checks`, so a pull request
usually needs one or two requests before it is green. A change the agent
cannot push, under `.github/workflows/`, is in the description as a "Workflow
patch (apply by hand)": apply it on the branch.

The CI checks every merge request the same way, yours or an agent's: build,
type check, tests, UI screenshots per viewport, static analysis (only the
findings the change introduces fail it), licenses, vulnerabilities, secrets.
The UI tests run once the project has a `playwright.config.ts` (the template
ships `playwright.config.ts.example`: rename it when the app has a page to
test). On GitHub, turn on branch protection for `main` with `ci-ok` as the
required check and "Require branches to be up to date before merging". `ci-ok`
sums up `build-test`, `static-analysis`, `sbom-licenses`, `ui` and
`vulnerabilities`: it fails when one of them failed or was cancelled, and passes
when one was skipped on purpose. In a monorepo whose `build-test` is a matrix
(one job per package, `build-test (money)`...) or has one job per package, add
them to the `needs` of `ci-ok` (setup does it): a check named after one package
would block every PR that does not touch it, and the plain `build-test` GitHub
suggests never runs. On GitLab, protect `main` and require the
pipeline to pass. With your own CI ([3. Your own CI](03-set-up-a-project.md#your-own-ci)),
the required check is your CI's, plus `security-ok` when the template's
`security.yml` runs next to it.

Security stays current after the merge too. Every week the CI scans `main`
again (static analysis, SBOM, vulnerabilities, secrets), without the build
and the tests: a vulnerability published after the merge fails it, and the
`security-alert` job opens an issue with the `security-scan` label, or adds
a note to the open one. You turn its findings into tasks for the roles that
own the code and close it when they are merged. On GitHub the schedule is in
`ci.yml`; on GitLab create a weekly pipeline schedule on the default branch
(the setup asks), and the issue needs `GITLAB_ACCESS_TOKEN` (without it,
GitLab's email of the failed pipeline is the alert). Dependabot proposes the
updates of the actions and of the stack's dependencies every week. The
agents follow the current version of their references (OWASP ASVS and Top
10, the CWE Top 25, the framework's security guide), not what they remember,
and name it in the merge request.

You merge. The merge closes the task's issue on GitHub and GitLab (close it
yourself on the other trackers): that frees the role's slot, and the tasks
that depend on it can start. A feature issue (the parent of a spec's tasks)
is closed by dispatch once its last task is closed (on GitHub; on the other
trackers close it yourself).

With "Require branches to be up to date", every merge makes the other open
pull requests update from `main` and run their checks again; with tasks in
parallel, expect a few updates and an occasional conflict per milestone.

## Alignment

An alignment change is a change that another role relies on: the API
contract, the data model, a shared component or design token, a route or a
user flow, an environment variable or a port, the deployment interface. The
agent that makes it never adapts the other roles' code. It records the change
in an **alignment entry** and flags its merge request. The entry then tracks
the follow-up work until every affected role has adapted.

### The entry

One file per change, `docs/alignment/<yyyy-mm-dd>-<task-id>.md`, copied from
`docs/alignment/_template.md`. Each change has its own file, so parallel
branches never conflict on it.

| Part | What it holds | Written by |
|---|---|---|
| `status` | `open` until every follow-up is done, then `resolved` | the author sets `open`; the task that ticks the last box sets `resolved` |
| `breaking` | `yes` if another role's code stops working without changes | the author |
| `affects` | the roles that must adapt, for example `[frontend, devops]` | the author |
| `decision-needed` | `yes` if you must decide (a breaking API change, a visible UX change, a trade-off between roles) | designer |
| What changed, before → after | what the others relied on and what it is now | the author |
| Follow-up actions | one box per action, `- [ ] <role>: <what to do, which files>` | designer (or you, see below) |
| Resolution | one or two lines, when the entry is closed | whoever closes it |

A box under "Follow-up actions" is one of three kinds:

- `- [ ] frontend: regenerate the API types and use firstName/lastName`: work
  for an agent of that role;
- `- [ ] user: rotate the key in the production vault`: yours to do, and yours
  to tick;
- `- [ ] devops: none`: nothing to do for that role; tick it by hand.

The template's placeholder (`- [ ] frontend: ...`) counts as no box at all.
An entry with no real box is never listed anywhere as work and never closes on
its own, so its boxes must be written before the follow-up tasks start.

### Lifecycle

```mermaid
flowchart TD
  A["Task of role A changes something B relies on"] --> E["Entry created, status: open<br/>MR: Alignment impact + alignment-needed label"]
  E --> M["You review and merge the MR:<br/>the entry is on main"]
  M --> D["Designer review: specs updated,<br/>one box per follow-up action"]
  D -->|nothing to adapt| R["status: resolved + Resolution"]
  D -->|decision-needed: yes| U["You decide"]
  U --> T
  D --> T["One task per box: it does the action<br/>and ticks its box in the same MR"]
  T -->|boxes still open| T
  T -->|last box ticked| R
```

| When | Who | What happens to the entry |
|---|---|---|
| A task makes the change | the agent of that task | creates the entry with `status: open`, in the same branch; the MR has an `## Alignment impact` section that links it and, in CI, the `alignment-needed` label (the CI adds it when the section is not "none") |
| The MR is merged | you | the entry is on the default branch: from now on every agent sees it |
| Designer reviews it | designer | checks the change against `docs/design/`, updates the specs if the change is acceptable, writes the boxes and sets `decision-needed`; if nobody has anything to adapt, resolves the entry itself |
| A follow-up is done | the agent of the role | ticks its box (`- [x]`) in the same MR as the work; when the check shows the work is already done, the MR holds only the tick |
| The last box is ticked | the agent that ticks it | sets `status: resolved` and writes the Resolution in the same MR |
| Two MRs tick the last two boxes at once | the CI | neither saw the entry complete; after the merge `ci/alignment-resolve.sh` opens a pull or merge request that resolves it ([Closing](#closing-an-entry)) |

A box is ticked only by the MR that does the action (or checks it), never
ahead of time, and counts as ticked once that MR is merged: dispatch and the
audit read the entries on the default branch. A box for `user` or `none` is
ticked by you, in a small MR or in the MR you are already reviewing.

### In a local session

The main session handles the whole lifecycle in the same session, right
after the delegation that created the entry. In Claude Code the
`alignment-check` hook reminds it of every open entry after each delegation;
in Codex and OpenCode the same rule is in `AGENTS.md`. The main session asks
designer to review the entry, delegates each box to its role, and marks the
entry resolved.

What you do:

1. Answer when the main session stops and asks: it does so only when designer
   set `decision-needed: yes`.
2. Do the `user` boxes yourself and tick them.
3. Review the MRs as usual: the entry, its ticks and its Resolution are part
   of them.

### In CI and with an orchestrator

In CI (GitHub Actions, GitLab CI) and with a custom orchestrator, agents
never start other agents. The entry and the `alignment-needed` label are the
signal; the steps between them are yours to start.

1. **Read the entry before merging.** A pull request with `alignment-needed`
   says in "Alignment impact" which entry it adds. A breaking change of the API
   contract needs your approval in the MR (or plan it as expand-contract,
   below). Merge it: the entry is now on the default branch.
2. **Have designer review it.** Open an issue with the **Request to an agent**
   template for `agent:designer`: "review the alignment entry
   `docs/alignment/<file>`" ([Requests without a spec](#requests-without-a-spec)).
   Designer updates the specs, writes the boxes, sets `decision-needed`, or
   resolves the entry when nothing needs adapting. When the specs must change
   a lot, run a design studio revision instead
   (`/agent-team:design-studio <feature>`): it changes the spec, not the entry,
   so write the boxes in the entry yourself afterwards (one per affected role,
   with the files to touch).
3. **Decide**, when designer set `decision-needed: yes`: say what you choose
   in the entry or in the spec, in the designer's MR or in a revision.
4. **Make sure every box has a task.** Any of these is enough:
   - **a task you write**: an issue for the role, by hand or from the spec
     rows of a revision with `create-issues`. Name the entry in the body
     (`docs/alignment/<file>`): that is how the audit knows the box is covered;
   - **a request created for you**: `/agent-team:dispatch` (or
     `python3 scripts/alignment.py audit --apply [<entry> ...]`) creates one
     `request` issue per box no open issue covers. Its key names the entry and
     the box (`docs/alignment/<file>#<n>`);
   - **a task already planned** for that role that does the same work: the
     agent jobs put the role's open boxes in the prompt
     (`scripts/alignment.py follow-ups <role>`), because the task's issue rarely
     names the entry (it is often written before the entry exists), and the
     agent ticks the box its task does.
5. **Start them.** Dispatch starts the follow-up tasks and requests like any
   task, in the role's slot. Each ends with an MR that does the action and
   ticks the box, even when the action was already done (the MR then holds only
   the tick, and says so), so an action already done costs one short run.
   When the box is already ticked on the default branch, because another task
   did the action in the meantime, the agent opens no MR: it comments where the
   work is, and after the run the CI closes the issue.
6. **Review and merge** each follow-up MR: check that the tick matches the
   work. The MR that ticks the last box also resolves the entry.
7. **Do your own boxes** (`user`) and tick them, with the `none` boxes, in a
   small MR.

The custom orchestrator's worker prompt ([7. Custom orchestrator](07-scenario-custom.md))
does not list the open boxes by itself: add the output of
`python3 scripts/alignment.py follow-ups <role>` to it, as the CI jobs do.

### Closing an entry

An entry is closed (`status: resolved`, one or two lines of Resolution) by:

- **designer**, when its review finds nothing for anyone to adapt;
- **the task that ticks the last box**, in the same MR;
- **the CI**, when two MRs ticked the last two boxes at the same time and
  each saw the other's box unticked. After a push to the default branch that
  touches `docs/alignment/`, `ci/alignment-resolve.sh` resolves every open
  entry whose boxes are all ticked, in a pull or merge request of its own on
  the branch `alignment/resolve` (GitHub: `.github/workflows/alignment-resolve.yml`;
  GitLab: the `alignment-resolve` job of `.gitlab/ci/agents.yml`, which needs
  `GITLAB_ACCESS_TOKEN`). Merge it like any other. With a custom orchestrator
  there is no such job: run `python3 scripts/alignment.py resolve` and merge
  the change;
- **you**, by hand, for an entry whose boxes are all yours or `none`.

An entry that nobody closes stays open for good: the agent jobs keep listing
its boxes in every prompt of the role, and in a local session the hook keeps
reminding the main session of it.

### Checking where the entries stand

| Where | What it shows |
|---|---|
| `python3 scripts/dispatch.py`, `/agent-team:dispatch`, `/agent-team:next` (and the autodispatch summary) | the open entries with every box ticked (to resolve), and how many boxes no open issue covers, with the command that creates their requests |
| `python3 scripts/alignment.py audit` | every unticked box of the open entries: `covered by <issue>`, `no task`, `for the user`, `nothing to do: tick it`; and the entries to resolve |
| `grep -l "^status: open" docs/alignment/*.md` | the open entries, without the tracker |

A box marked `no task` is never done by itself: give it a task (step 4) or
tick it if it is already done.

Breaking contract changes are planned as expand-contract: add the new form,
move the callers, remove the old form last, with `main` green at every step.

## Team tasks

A small, tightly coupled feature can be one task for several roles: one
issue, one branch, one merge request. One agent, `team`, does all of it
alone: it holds the responsibilities of every role the task touches, follows
their rules for each part (contract first, UI tests, TDD, the frontend's
lint) and works in the order of the standard sequence. It starts no
subagents, so no tokens go to coordinating them. Use it when separate merge
requests would only wait on each other; prefer separate tasks otherwise.

It needs the `team-tasks` profile feature. Start it with the `agent:team`
label on GitHub or `AI_FLOW_ROLE=team` on GitLab
([6. Scenario: remote](06-scenario-remote.md#team-tasks)), or locally by
asking the lead for a team task. `create-issues --team` creates one such
issue per ready spec.

## Requests without a spec

Not everything is a task with a spec: "check that this was done as the design
says", "check that this case is tested, and add the test". Open an issue with
the **Request to an agent** template (it adds the `request` label), say what to
check and where, and start it like any task: `agent:team` for a request that
spans roles, or `agent:<role>` to keep it in one role's folders. On GitLab the
template adds `~request` (create the label first) and you start it with
`TASK_ID` as usual.

The agent does not stop for the missing spec. It reads the spec or the code
the request is about and decides (`docs/agents/requests.md`):

- **a check**: it changes nothing and comments on the issue with what it
  looked at and found, with files and lines. You close the issue.
- **a check and a change**: it makes the smallest change, test first, and
  opens a pull request that closes the issue.
- it stops, and says so, when the request would change behavior a spec
  describes otherwise, needs files outside the role's folders, or is large
  enough to need a spec or a split.

`dispatch` never starts requests: the label of the role does. The agent that
starts it owns it, as with any task (`/agent` on its pull request reaches the
same agent). An open request takes no slot of the milestone's tasks: close it
once you have read its comment.

## On-demand roles

Dispatch never starts these: you ask for them.

- **optimizer**: "use optimizer on the orders list" when a measurement shows a
  problem. It works only with green tests, and shows timings before and after.
- **security**: "run a security assessment" once the app runs, typically
  before a release, on your computer ([best
  practices](#security-best-practices)). It attacks only the hosts listed in
  `docs/roles/security-scope.txt` (local or staging, never production; the
  setup writes it from your answer, and you can edit it) and writes a report
  in `docs/security/`, kept out of Git. In a GitHub Actions run the report is
  the `security-report` artifact of the run, and the agent ends with a comment
  on the issue that summarizes the findings by owning role, without a pull
  request. The owning roles fix the findings as separate tasks.
- **writer**: "document the application" or `/document` (all the wanted
  documents, or `/document icd`). It writes the design document, the ICD
  (interfaces), the user manual, the install and operations guide and the API
  guide in `docs/software/`, and keeps the project `README.md` short, pointing
  to them. Nothing else: not the designer's specs in `docs/design/`, not the
  API contract in `docs/api/`, not the code. Each document starts with the
  commit it was written against, so an update changes only what the code
  changed since. `docs/software/README.md` lists the wanted documents.

  The *reference* (every function, class and endpoint) is not written by
  anyone: the CI builds it from the code with the stack's own generators
  (OpenAPI with Redocly, typedoc for TypeScript, pdoc for Python; other
  stacks in `ci/reference.sh`) and keeps it as the artifact `reference-docs`.
  Run `./ci/reference.sh` to build it on your computer, into
  `reports/reference/`. The writer's documents link to it.

Locally, ask the main session as above. In the remote scenario, write an
issue with the request and add `agent:optimizer`, `agent:security` or
`agent:writer`.

## Security: best practices

- **Run the assessment on your computer, not in CI.** Locally the agent has the
  tools the role asks for: semgrep and `pip-audit` if you installed them, the
  web to check the current references, the assessment skills, and an application
  you started and control. The GitHub job of `agent:security` allows neither
  semgrep nor `pip-audit` nor the web, so its result is weaker. Ask the main
  session: "run a security assessment".
- **Use a computer and an instance you control**, with test accounts and test
  data: the agent attacks the running application. The hook that limits it to
  the hosts of `docs/roles/security-scope.txt` reads its commands, it is not a
  sandbox: a tool it starts can reach other hosts. Where that matters, limit the
  network too.
- **Install the skills first** (`./scripts/install-skills.sh`): the role uses
  Sentry's `security-review` and, from Trail of Bits, `sharp-edges`,
  `differential-review`, `variant-analysis`, `supply-chain-risk-auditor` and
  `agentic-actions-auditor`.
- **Review as you write, if you choose it.** Setup and upgrade ask whether to
  turn on Anthropic's `security-guidance` plugin, off otherwise. Claude Code
  runs it on the code of every role: warnings on each edit, a review at the end
  of the turn and at each commit. It sends the changes to the model and its
  reviews cost tokens (on the newest Opus unless you set
  `SECURITY_REVIEW_MODEL`). The choice is `enabledPlugins` in
  `.claude/settings.json`; with `true`, each clone runs
  `./scripts/install-skills.sh` once. `SECURITY_GUIDANCE_DISABLE=1` turns it off
  on one computer. The CI does not install it.
- **Codex and OpenCode** have no such plugin. With every tool, backend and
  frontend run the `security-review` skill on the code that handles requests,
  input, authentication or data before the pull request.
- **It does not replace the rest**: the scanners of the CI, your review of the
  pull request and, for what matters, a test by a person.

## Long sessions

Claude Code and Codex sessions are compacted at 200,000 tokens instead of near the model's limit:
every turn re-reads the whole context, so a long session costs more and
forgets distant instructions. When a session has grown long or changes phase
(design to implementation, one task to the next), the agent suggests a
**handoff** at the end of its reply (only then: not after a short session);
you run it yourself, since only you can start a new session:
`/handoff` in Claude Code and OpenCode, the handoff skill in Codex. It writes
a short note in `.handoff/`; start a new session and it continues from the
note with a small context.

---

<!-- nav -->
[← 3. Set up a project](03-set-up-a-project.md) · [Manual index](README.md) · [5. Scenario: local →](05-scenario-local.md)
<!-- /nav -->
