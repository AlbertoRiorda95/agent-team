# Extras

Pieces of agent-team that work on their own, in any project, with or without
the plugin. Copy the folder you need; nothing else is required.

| Folder | What it is | Where to copy it |
|---|---|---|
| `skills/anonymize-queries/` | before a web search, a fetch or an online tool used for debugging, the agent writes the query about the technology, never about the project: no code copied, no paths, hosts, names, business logic, personal data or secrets | `.claude/skills/` (Claude Code), `.agents/skills/` (Codex, OpenCode), or `~/.claude/skills/` for all your projects |

To make it apply in every session, not only when the agent thinks of it, add
one line to the project's `AGENTS.md` or `CLAUDE.md`:

```markdown
Before a web search or fetch about an error or this project's code, and before
pasting anything into an external service: follow the `anonymize-queries` skill.
```

The copy in the template (`template/.claude/skills/anonymize-queries/`) is the
same file: a test keeps them equal.
