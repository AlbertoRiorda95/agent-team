---
name: ci-watch
description: Start, stop or check a background watch over the open pull or merge requests - every few minutes it reads their CI, and when one has failed it starts an agent that fixes it and pushes the fix to the request's branch. While it waits it spends no tokens.
argument-hint: "start [minutes] | stop | status | retry <request>"
disable-model-invocation: true
---

Start, stop or check the CI watch of this project. Talk to the user in their
language.

The watch is `scripts/ci-watch.py` of the project, a process without a model:
every few minutes it asks GitHub (`gh`) or GitLab (`glab`) for the open requests
and their CI. Only when the CI of one has finished and failed does it start an
agent (`claude -p`, `codex exec` or `opencode run`) in a temporary worktree of
that branch, with the end of the failed logs; the agent fixes and commits, the
script pushes to the same branch, never with `--force`. One fix at a time;
the same failing commit is tried once; after two fixes of its own that still
fail it leaves the request to a person, and says so in a comment.

Keep this session short: each step below is one shell call, and do not re-run
a command to check what it printed.

## The argument

- `start [minutes]` (default 10, or `ci_watch.every` in
  `.agent-team/config.json`): step 1, then step 2.
- `stop`: `python3 scripts/ci-watch.py stop`, then `python3 scripts/ci-watch.py
  status` once, and report the fixes it pushed.
- `status`, or no argument: `python3 scripts/ci-watch.py status` and report it
  in a few lines.
- `retry <request>` (`#14`, `!3`): `python3 scripts/ci-watch.py retry '<request>'`:
  the failing commit it already tried is tried again at the next round.

## 1. Check, then show what it would do

1. If `scripts/ci-watch.py` is missing, the project's template is older or it
   has no GitHub or GitLab CI: say so and point to `/agent-team:upgrade`. Stop.
2. Run `python3 scripts/ci-watch.py check`. It needs `gh` or `glab` logged in;
   if it fails, show the error in one line (for example "run `gh auth login`")
   and stop.
3. Show the user, in a few lines: how many requests are open, which ones have a
   failed CI now and would be fixed at the first round, the harness that fixes
   them (`ci_watch.harness`, otherwise the first of the profile) and that the
   fixes are pushed to the requests' branches with no further question. Ask for
   their yes.

## 2. Start

On the user's yes: `python3 scripts/ci-watch.py start --every <minutes>`.
Report the pid and the log file it printed, and that:
- it runs in the background until `/agent-team:ci-watch stop` or a restart of
  the computer, also after this session ends;
- the agent works with the stack's commands of `agents.yml` (`TOOLS`) and
  `CLAUDE_TOOLS` of `scripts/ci-watch.py`, and cannot push: the script does,
  workflow files included (a patch the agent proposes instead is applied);
- a fix in the CI files, which only devops owns, is made by a run without a
  role after the owner says so, and pointed out in a comment for the review;
  on GitHub over HTTPS it needs `gh auth refresh -s workflow`;
- it fixes the CI of every open request, the ones of the agents in CI and the
  people's too: to leave a request alone, close it or turn the watch off.
