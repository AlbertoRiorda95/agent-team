#!/bin/bash
# ci/agent-started.sh <harness>: at the start of an agent job on GitLab, a note
# saying that the agent is working, with the link to the job: on the merge
# request when the pipeline runs on its branch (iterating on it), else on the
# issue TASK_ID. Its answer comes minutes later, when the job ends: until then
# the note is how you know that the request was taken. Without TASK_ID and
# outside a merge request's branch there is nowhere to say it: it says nothing.
# The job calls it with `|| true`: a note that fails never stops the agent.
set -euo pipefail
H="${1:-agent}"
ROLE="${AI_FLOW_ROLE:-}"
who="The ${ROLE:+$ROLE }agent ($H)"
msg="$who started on this: $CI_JOB_URL. Its result comes when the job ends."
MR=""
if [ "${CI_COMMIT_REF_NAME:-}" != "$CI_DEFAULT_BRANCH" ]; then
  MR=$(glab mr list --source-branch "$CI_COMMIT_REF_NAME" --output json | jq -r '.[0].iid // empty')
fi
if [ -n "$MR" ]; then
  glab mr note "$MR" --message "$msg" >/dev/null
  echo "!$MR: said that the agent started"
elif [ -n "${TASK_ID:-}" ]; then
  glab issue note "$TASK_ID" --message "$msg" >/dev/null
  echo "#$TASK_ID: said that the agent started"
fi
