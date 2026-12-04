# anonymize-queries

Keeps the project out of what an agent sends outside while it debugs: web
searches, fetched URLs, questions to online tools. Two parts:

- **The skill** (`.claude/skills/anonymize-queries/SKILL.md`): how to write a
  query about the technology, never about the project. The agent follows it;
  a skill is loaded when the model judges it fits, so it is a rule, not a
  guarantee.
- **The check** (`scripts/hooks/web-query.sh`, needs `jq` and `git`): runs before
  the query leaves and blocks it when it carries a secret, an absolute path, an
  IP, an internal host, an email, the repository's name or owner, the folder's
  name, the user or host name, or a word you list as private. In Claude Code
  and Codex it also blocks the first query of a session until the skill is
  read.

The folders mirror a project's layout: copy them to the root of the project
(or of your home, for the skill alone: `~/.claude/skills/`).

## Claude Code

Copy `.claude/skills/anonymize-queries/` and `scripts/hooks/web-query.sh`, then
add to `.claude/settings.json`:

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "WebSearch|WebFetch|mcp__web__.*",
        "hooks": [
          { "type": "command", "command": "\"$CLAUDE_PROJECT_DIR\"/scripts/hooks/web-query.sh" }
        ]
      }
    ]
  }
}
```

## Codex

Copy the skill to `.agents/skills/anonymize-queries/` and the script to
`scripts/hooks/`. Codex's own web search runs on OpenAI's side and no hook sees
it: turn it off in `.codex/config.toml` and search through an MCP server named
`web`, whose tools the hook checks.

```toml
# .codex/config.toml
web_search = "disabled"

[mcp_servers.web]          # a maintained search MCP server, at a pinned version
command = "npx"
args = ["-y", "<package>@<version>"]
env_vars = ["<SEARCH_API_KEY>"]
```

```json
// .codex/hooks.json (Codex asks you to trust it first)
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "^mcp__web__",
        "hooks": [
          { "type": "command", "timeout": 30,
            "command": "\"$(git rev-parse --show-toplevel)/scripts/hooks/web-query.sh\"" }
        ]
      }
    ]
  }
}
```

## OpenCode

Copy the skill (`.claude/skills/` or `.agents/skills/`), the script and
`.opencode/plugins/anonymize-queries.js`. The plugin runs the script before
`websearch`, `webfetch` and the `web` MCP server's tools (`web_*`). It cannot
see the session, so the first-query check does not apply there.

## Always on

So that the agent applies the skill in every session, add to `AGENTS.md` or
`CLAUDE.md`:

```markdown
Before a web search or fetch about an error or this project's code, and before
pasting anything into an external service: follow the `anonymize-queries`
skill. When the hook blocks a query, rewrite it; never work around it.
```

## Private words

The repository's name and owner, the folder, the user and the host are blocked
without listing them. For the rest (customers, partners, codenames, internal
services, people), one word per line in `docs/general/private-terms.txt`, or in
the file named by the `PRIVATE_TERMS_FILE` variable. Lines starting with `#`
are comments; `!word` lets through a word blocked by default (an owner named
like a public product). Words shorter than four letters are ignored.

These files are the same as in the agent-team template; a test there keeps
them equal.
