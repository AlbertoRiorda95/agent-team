#!/bin/bash
# ci/agent-stopped.sh: an agent that stops on a task without a pull request
# (no spec, a question, another role's work, a failed run) leaves the issue
# open with its agent:<role> label, and scripts/dispatch.py counts it as running:
# its role's slot stays taken for good. After the agent run on the issue (not on
# its pull request), this puts the issue on `hold` when no open pull or merge
# request closes it, and says so on the issue. The agent label stays, so the same
# agent resumes the task; dispatch does not count an issue on hold as running.
#
#   check  github|gitlab ISSUE [RUN_URL]   after the run
#   resume github|gitlab ISSUE             before a run on the issue: removes `hold`
#
# Skipped: an issue already on hold or closed, the security role (it ends with a
# report), and a request issue (it takes no slot and may end with a comment), unless
# it is the follow-up of an alignment entry or a CI change for the workflow role
# (docs/agents/requests.md), which end with a pull request. A follow-up whose box is
# already ticked on the default branch (or whose entry is resolved) needs none: the
# agent says where the work is, and this closes the issue (agents may not close it).
set -euo pipefail

usage() { echo "usage: agent-stopped.sh check|resume github|gitlab ISSUE [RUN_URL]" >&2; exit 2; }
[ $# -ge 3 ] || usage
action=$1 tracker=$2 issue=$3 run=${4:-}

labels() {
  case $tracker in
    github) gh issue view "$issue" --json labels --jq '.labels[].name' ;;
    gitlab) glab issue view "$issue" --output json | jq -r '.labels[]' ;;
  esac
}
body() {
  case $tracker in
    github) gh issue view "$issue" --json body --jq .body ;;
    gitlab) glab issue view "$issue" --output json | jq -r '.description // ""' ;;
  esac
}
state() {   # open or closed
  case $tracker in
    github) gh issue view "$issue" --json state --jq '.state | ascii_downcase' ;;
    gitlab) glab issue view "$issue" --output json | jq -r 'if .state == "opened" then "open" else "closed" end' ;;
  esac
}
entry() {   # $1: path of a file; its text on the default branch
  case $tracker in
    github) gh api "repos/{owner}/{repo}/contents/$1" -H "Accept: application/vnd.github.raw" 2>/dev/null ;;
    gitlab) glab api "projects/${CI_PROJECT_ID:?}/repository/files/$(jq -rn --arg f "$1" '$f|@uri')/raw?ref=${CI_DEFAULT_BRANCH:-main}" 2>/dev/null ;;
  esac
}
ticked() {   # the issue is the follow-up of an alignment entry, its box ticked on the default branch
  local key file n
  key=$(body | grep -oE '<!-- key: docs/alignment/[^ #]+#[0-9]+ -->' | head -n1) || return 1
  [ -n "$key" ] && [ -f scripts/alignment.py ] || return 1
  key=${key#<!-- key: }; key=${key% -->}; file=${key%#*}; n=${key##*#}
  entry "$file" | python3 scripts/alignment.py ticked "$n"
}
close_done() {
  case $tracker in
    github) gh issue close "$issue" --comment "$1" >/dev/null ;;
    gitlab) glab issue note "$issue" --message "$1" >/dev/null; glab issue close "$issue" >/dev/null ;;
  esac
}
open_request() {   # the number of an open pull or merge request that closes the issue, or nothing
  case $tracker in
    github) gh pr list --state open --limit 200 --json number,closingIssuesReferences \
              --jq "map(select(any(.closingIssuesReferences[]; .number == $issue)))[0].number // empty" ;;
    gitlab) glab api "projects/${CI_PROJECT_ID:?}/issues/$issue/closed_by" \
              | jq -r '[.[] | select(.state == "opened")][0].iid // empty' ;;
  esac
}
set_hold() {   # $1: add or remove
  case $tracker/$1 in
    github/add) gh label create hold --description "Not started by dispatch" --color fbca04 --force >/dev/null 2>&1 || true
                gh issue edit "$issue" --add-label hold >/dev/null ;;
    github/remove) gh issue edit "$issue" --remove-label hold >/dev/null ;;
    gitlab/add) glab issue update "$issue" --label hold >/dev/null ;;
    gitlab/remove) glab issue update "$issue" --unlabel hold >/dev/null ;;
  esac
}
say() {
  case $tracker in
    github) gh issue comment "$issue" --body "$1" >/dev/null ;;
    gitlab) glab issue note "$issue" --message "$1" >/dev/null ;;
  esac
}

case $tracker in github|gitlab) ;; *) usage ;; esac
all=$(labels)
case $action in
  resume)
    if grep -qx hold <<<"$all"; then
      set_hold remove
      echo "#$issue: hold removed, the agent resumes it"
    fi
    ;;
  check)
    grep -qx hold <<<"$all" && exit 0
    [ "$(state)" = open ] || exit 0   # closed by the agent itself: the task was already done
    grep -qx agent:security <<<"$all" && exit 0
    grep -q '^agent:' <<<"$all" || exit 0
    if grep -qx request <<<"$all" && ! body | grep -qE '<!-- (key: docs/alignment/|workflow-patch: #)'; then
      exit 0
    fi
    [ -z "$(open_request)" ] || exit 0
    if ticked; then
      close_done "The box of this follow-up is already ticked on the default branch${run:+ ($run)}: the action is done, so no pull request is needed. The agent's comment says where the work is. Closed."
      echo "#$issue: follow-up already ticked on the default branch, closed"
      exit 0
    fi
    set_hold add
    say "The agent ended without a pull request${run:+ ($run)}: its last comment, or the end of the run log, says why. The issue is now on \`hold\`, so it no longer takes its role's slot in dispatch. Once the cause is fixed (a spec, an answer, the right role), resume it on the issue with \`/agent <what changed>\` (on GitLab: run the pipeline again with the same TASK_ID): \`hold\` goes away when the agent starts. If the task is no longer needed, close the issue."
    echo "#$issue: no pull request closes it, put on hold"
    ;;
  *) usage ;;
esac
