#!/bin/bash
# Installs the recommended skills into the project.
# CUSTOMIZE: remove the lines that don't fit your stack (React, Postgres, GitHub Actions).
set -euo pipefail
cd "$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
# One copy per harness of this project: Claude Code reads .claude/skills/,
# Codex and OpenCode the shared .agents/skills/.
A=()
[ -d .claude ] && A+=(-a claude-code)
[ -d .codex ] && A+=(-a codex)
[ -d .opencode ] && A+=(-a opencode)
[ ${#A[@]} -gt 0 ] || { echo "no harness folder (.claude, .codex, .opencode)" >&2; exit 1; }
npx skills add anthropics/skills -s frontend-design -s webapp-testing "${A[@]}" -y
npx skills add vercel-labs/agent-skills -s web-design-guidelines -s vercel-react-best-practices "${A[@]}" -y
npx skills add mattpocock/skills -s tdd -s diagnosing-bugs -s retro -s writing-for-agents "${A[@]}" -y
npx skills add supabase/agent-skills -s supabase-postgres-best-practices "${A[@]}" -y
npx skills add getsentry/skills -s security-review -s code-simplifier -s gha-security-review "${A[@]}" -y
npx skills add wshobson/agents -s api-design-principles -s github-actions-templates "${A[@]}" -y
# The security role's assessment skills (Trail of Bits, CC BY-SA 4.0), loaded on demand
if [ -f docs/roles/security.md ]; then
  npx skills add trailofbits/skills -s differential-review -s variant-analysis -s sharp-edges \
    -s agentic-actions-auditor -s supply-chain-risk-auditor "${A[@]}" -y
fi
# Anthropic's security-guidance plugin reviews the code Claude Code writes (backend, frontend
# and every other role) with model calls that cost tokens: only a project that chose it, with
# "enabledPlugins" in .claude/settings.json (setup asks). Each clone installs it once.
plugin=security-guidance@claude-plugins-official
if grep -Eqs "\"$plugin\"[[:space:]]*:[[:space:]]*true" .claude/settings.json; then
  if ! command -v claude >/dev/null; then
    echo "claude not found: run 'claude plugin install $plugin --scope project' here" >&2
  elif ! claude plugin install "$plugin" --scope project; then
    # a computer that never had an interactive session does not know the official marketplace yet
    claude plugin marketplace add anthropics/claude-plugins-official \
      && claude plugin install "$plugin" --scope project \
      || echo "could not install $plugin: run 'claude plugin install $plugin --scope project' here" >&2
  fi
fi
