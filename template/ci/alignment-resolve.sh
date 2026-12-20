#!/bin/bash
# ci/alignment-resolve.sh github|gitlab: after a push to the default branch that
# touches docs/alignment/, resolve the entries whose follow-up boxes are all
# ticked and that are still open, in a pull or merge request of its own.
# Two tasks that tick the last two boxes at the same time each see the other's box
# unticked, so neither resolves the entry (docs/agents/alignment.md). The default
# branch is protected, so the change is a request to merge, not a push.
# GitHub: GH_TOKEN (AGENT_PR_TOKEN or the workflow token, which needs "Allow GitHub
# Actions to create and approve pull requests"). GitLab: GITLAB_ACCESS_TOKEN
# (api, write_repository).
set -euo pipefail
tracker=${1:-}
case $tracker in github|gitlab) ;; *) echo "usage: alignment-resolve.sh github|gitlab" >&2; exit 2 ;; esac

changed=$(python3 scripts/alignment.py resolve)
[ -n "$changed" ] || { echo "No open alignment entry has every box ticked."; exit 0; }
echo "$changed"

branch=alignment/resolve
title="Resolve the alignment entries whose actions are all done"
list=$(while read -r f; do echo "- $f"; done <<<"$changed")
body=$(printf '%s\n\n%s\n\n%s\n' "## Summary" "Every follow-up action of these entries is ticked, but they were still \`status: open\`: the tasks that did the last actions ran at the same time, and each saw the other's box unticked." "$list")

git config user.name "alignment-resolve"
git config user.email "alignment-resolve@users.noreply.github.com"
git checkout -B "$branch"
git add docs/alignment
git commit -q -m "$title"
case $tracker in
  github)
    git push -q --force origin "HEAD:refs/heads/$branch"
    if [ -n "$(gh pr list --head "$branch" --state open --json number --jq '.[0].number // empty')" ]; then
      echo "A pull request for $branch is already open."
    else
      gh pr create --head "$branch" --title "$title" --body "$body"
    fi ;;
  gitlab)
    git push -q --force "https://oauth2:${GITLAB_ACCESS_TOKEN:?}@${CI_SERVER_HOST}/${CI_PROJECT_PATH}.git" "HEAD:refs/heads/$branch"
    if [ -n "$(glab mr list --source-branch "$branch" --output json | jq -r '.[0].iid // empty')" ]; then
      echo "A merge request for $branch is already open."
    else
      glab mr create --source-branch "$branch" --target-branch "$CI_DEFAULT_BRANCH" --title "$title" --description "$body" --yes
    fi ;;
esac
