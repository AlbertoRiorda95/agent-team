#!/bin/bash
# scripts/hooks/workflow-writes.sh
# The workflow agent writes only the CI pipeline files (.github/workflows/,
# .gitlab-ci.yml, .gitlab/ci/), the alignment entries (to tick its follow-up
# actions, as every role does), its project memory and the drafts under .agent-tmp/.
# Its runs hold a token that can push workflow files: nothing else may change there.
command -v jq >/dev/null || { echo "Blocked: jq is not installed, so this hook cannot check the call. Install jq." >&2; exit 2; }   # never fail open
# shellcheck source=/dev/null  # _note.sh, read at run time
. "$(dirname "$0")/_note.sh"
INPUT=$(cat)
FILE=$(echo "$INPUT" | jq -r '.tool_input.file_path // empty')
ROOT="${CLAUDE_PROJECT_DIR:-$(pwd)}"
REL="${FILE#"${ROOT%/}"/}"
REL="${REL#./}"
case "$REL" in
  .github/workflows/*|.gitlab-ci.yml|.gitlab/ci/*) exit 0 ;;
  docs/alignment/*) exit 0 ;;
  .claude/agent-memory/workflow/*|.agent-tmp/*) exit 0 ;;
esac
note "$FILE: the workflow agent writes only the CI pipeline files and docs/alignment/"
echo "Blocked: the workflow agent writes only .github/workflows/, .gitlab-ci.yml, .gitlab/ci/ and docs/alignment/ (its follow-up boxes). Say in the pull request which role should change the rest." >&2
exit 2
