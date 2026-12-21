#!/bin/bash
# ci/workflow-request.sh PR: after an agent opened or updated pull request PR, if its
# description has a "## Workflow patch (apply by hand)" (a change under
# .github/workflows/ that the run's token could not push, docs/agents/ci.md), open a
# request for the workflow role (docs/roles/workflow.md), whose runs hold
# AGENT_WORKFLOW_TOKEN. With AGENT_DISPATCH_TOKEN set (as for dispatch) the request
# gets the agent:workflow label and starts; without it, the comment says to add it.
# One request per pull request: a later patch on the same pull request is a comment.
#   ci/workflow-request.sh PR | --issue ISSUE    (the open pull request that closes ISSUE)
#   GH_TOKEN: the job token (issues and pull requests: write). DISPATCH_TOKEN: optional.
set -euo pipefail
usage() { echo "usage: workflow-request.sh PR | --issue ISSUE" >&2; exit 2; }
case "${1:-}" in
  --issue)
    [ -n "${2:-}" ] || usage
    pr=$(gh pr list --state open --limit 200 --json number,closingIssuesReferences \
           --jq "map(select(any(.closingIssuesReferences[]; .number == $2)))[0].number // empty")
    [ -n "$pr" ] || { echo "No open pull request closes #$2."; exit 0; } ;;
  ''|-*) usage ;;
  *) pr=$1 ;;
esac
key="<!-- workflow-patch: #$pr -->"
body=$(gh pr view "$pr" --json body --jq .body)
patch=$(awk '/^##[[:space:]]+Workflow patch/{f=1;next} /^## /{f=0} f' <<<"$body")
[ -n "$(tr -d '[:space:]' <<<"$patch")" ] || { echo "#$pr has no workflow patch."; exit 0; }
title=$(gh pr view "$pr" --json title --jq .title)

existing=$(gh issue list --state open --label request --limit 200 --json number,body \
  --jq "map(select(.body | contains(\"$key\")))[0].number // empty")
if [ -n "$existing" ]; then
  gh issue comment "$existing" --body "The workflow patch of #$pr changed: read it again in the pull request description."
  echo "#$pr: request #$existing already open"
  exit 0
fi

text=$(cat <<EOF
## Task
Apply the workflow patch of pull request #$pr ($title): its role could not push it,
because the token of an agent run cannot change \`.github/workflows/\`. Follow
docs/roles/workflow.md: the change on a branch of your own and a pull request with
the \`## CI change\` section. Until it is merged, the checks the patch fixes stay
red on #$pr.

## Workflow patch (from #$pr)
$patch

$key
EOF
)
issue=$(gh issue create --title "workflow: CI change for #$pr" --body "$text" --label request | grep -oE '[0-9]+$')
started="Add the \`agent:workflow\` label to #$issue to start it."
if [ -n "${DISPATCH_TOKEN:-}" ] && GH_TOKEN=$DISPATCH_TOKEN gh issue edit "$issue" --add-label agent:workflow >/dev/null; then
  started="The workflow agent starts on it."
fi
gh pr comment "$pr" --body "The workflow patch of this pull request is the request #$issue, for the workflow role: its pull request needs a human review like this one. $started"
echo "#$pr: request #$issue opened"
